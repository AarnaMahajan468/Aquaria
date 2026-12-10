"""Asynchronous loopback-only Ollama API. No chat persistence or telemetry."""

from collections import deque
import json
import re
import time

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkProxy, QNetworkReply, QNetworkRequest

from behavior import system_prompt
from config import Preferences

MAX_MESSAGE_LENGTH = 2000
MAX_HISTORY_CHARS = 10000
TIMEOUT_MS = 120000
RECENT_TURNS = 6
MAX_RESPONSE_BYTES = 512000
MODEL_NAME = re.compile(r"(?:[a-z0-9_][a-z0-9_.-]*(?::[0-9]+)?/)?"
                        r"(?:[a-z0-9_][a-z0-9_.-]*/)?"
                        r"[a-z0-9_][a-z0-9_.-]*(?::[a-z0-9_][a-z0-9_.-]*)?", re.ASCII | re.I)
MODEL_HELP = "Open Settings → Chat → Check installed models, then choose a model or use preset replies."


def local_model_metadata(entry):
    details = entry.get("details")
    return (all(entry.get(key, "") == "" for key in ("remote_host", "remote_model"))
            and isinstance(details, dict) and details.get("format") in ("gguf", "safetensors"))


def local_model_names(response):
    """Screen advertised models. The server controls the metadata it returns."""
    if not isinstance(response, dict) or not isinstance(response.get("models"), list):
        raise ValueError("Ollama returned an invalid model list.")
    names, rejected = set(), set()
    for entry in response["models"]:
        if not isinstance(entry, dict):
            continue
        aliases = [entry[key] for key in ("name", "model") if key in entry]
        valid = {name for name in aliases if isinstance(name, str) and MODEL_NAME.fullmatch(name)}
        if not valid:
            continue
        name = next(iter(valid))
        leaf = name.rsplit("/", 1)[-1].lower().removesuffix(":latest")
        capabilities = entry.get("capabilities")
        if (any(alias != name for alias in aliases)
                or leaf.endswith((":cloud", "-cloud", ":local"))
                or not local_model_metadata(entry)
                or ("capabilities" in entry
                    and (not isinstance(capabilities, list) or "completion" not in capabilities))):
            rejected.update(valid)
        else:
            names.add(name)
    return sorted(names - rejected)


class OllamaClient(QObject):
    reply_received = Signal(str)
    request_failed = Signal(str)
    models_received = Signal(list)
    metrics_received = Signal(dict)

    def __init__(self, parent=None, preferences=None, base_url="http://127.0.0.1:11434"):
        super().__init__(parent)
        url = QUrl(base_url)
        if (url.scheme() != "http" or url.host() != "127.0.0.1" or url.userInfo()
                or url.path() not in ("", "/") or url.hasQuery() or url.hasFragment()):
            raise ValueError("Aquaria only connects to an HTTP server on 127.0.0.1.")
        self.base_url = base_url.rstrip("/")
        self.preferences = preferences or Preferences()
        self._network = QNetworkAccessManager(self)
        self._network.setProxy(QNetworkProxy(QNetworkProxy.ProxyType.NoProxy))
        self._timeout = QTimer(self)
        self._timeout.setSingleShot(True)
        self._timeout.timeout.connect(self._on_timeout)
        self._turns = deque(maxlen=RECENT_TURNS)
        self._reply = None
        self._phase = ""
        self._pending_message = ""
        self._started = 0.0

    @property
    def busy(self):
        return self._reply is not None

    def configure(self, preferences):
        self.clear()
        self.preferences = preferences

    def clear(self):
        self.cancel()
        self._turns.clear()

    def cancel(self):
        reply = self._reply
        self._reply = None
        self._pending_message = ""
        self._timeout.stop()
        if reply is not None:
            reply.finished.disconnect(self._on_finished)
            reply.readyRead.disconnect(self._guard_size)
            reply.abort()
            reply.deleteLater()

    def check_models(self):
        if not self.busy:
            self._request("/api/tags", "list")

    def send(self, message):
        if self.busy:
            return
        message = message.strip()
        if not message or len(message) > MAX_MESSAGE_LENGTH:
            self.request_failed.emit(f"Use between 1 and {MAX_MESSAGE_LENGTH} characters.")
            return
        self._pending_message = message
        self._started = time.monotonic()
        # Recheck before every generation so removed/changed models fail clearly.
        self._request("/api/tags", "preflight")

    def _request(self, path, phase, payload=None):
        request = QNetworkRequest(QUrl(self.base_url + path))
        request.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute,
                             QNetworkRequest.RedirectPolicy.ManualRedirectPolicy)
        self._phase = phase
        if payload is None:
            self._reply = self._network.get(request)
        else:
            request.setHeader(QNetworkRequest.KnownHeaders.ContentTypeHeader, "application/json")
            self._reply = self._network.post(request, json.dumps(payload).encode("utf-8"))
        self._reply.finished.connect(self._on_finished)
        self._reply.readyRead.connect(self._guard_size)
        self._timeout.start(TIMEOUT_MS if phase == "chat" else 5000)

    def _guard_size(self):
        if self._reply is not None and self._reply.bytesAvailable() > MAX_RESPONSE_BYTES:
            self.cancel()
            self.request_failed.emit("The model response was too large. Try a shorter question.")

    def _on_timeout(self):
        phase = self._phase
        self.cancel()
        self.request_failed.emit("The model took too long. Try a smaller model or retry."
                                 if phase == "chat" else "Ollama did not respond. Start Ollama and retry.")

    def _payload(self):
        messages = [{"role": "system", "content": system_prompt(self.preferences)}]
        for user, assistant in self._turns:
            messages.extend([{"role": "user", "content": user},
                             {"role": "assistant", "content": assistant}])
        messages.append({"role": "user", "content": self._pending_message})
        return {"model": self._local_reference(), "messages": messages, "stream": False}

    def _local_reference(self):
        # Modern Ollama treats the final :local as an explicit source selector.
        return f"{self.preferences.model}:local"

    def _on_finished(self):
        reply = self._reply
        if reply is None or self.sender() is not reply:
            return
        self._reply = None
        self._timeout.stop()
        phase = self._phase
        status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
        error = reply.error()
        raw = bytes(reply.readAll())
        reply.deleteLater()
        failure = None
        if status is not None and status != 200:
            if phase == "show" and status in (400, 404):
                failure = "Ollama could not inspect the selected model in local mode. Check the model and update Ollama if needed. " + MODEL_HELP
            else:
                stage = {"list": "listing models", "preflight": "listing models",
                         "show": "checking the selected model", "chat": "generating a reply"}[phase]
                failure = f"Ollama returned HTTP {status} while {stage}. {MODEL_HELP}"
        elif error != QNetworkReply.NetworkError.NoError:
            failure = "Cannot reach Ollama. Start it, then use Settings → Check installed models."
        elif len(raw) > MAX_RESPONSE_BYTES:
            failure = "Ollama returned an oversized response."
        if failure:
            self._pending_message = ""
            self.request_failed.emit(failure)
            return
        try:
            response = json.loads(raw)
            if phase in ("list", "preflight"):
                models = local_model_names(response)
                if phase == "list":
                    self.models_received.emit(models)
                elif self.preferences.model not in models:
                    self._pending_message = ""
                    self.request_failed.emit(
                        "The selected model is missing or lacks supported local chat metadata. " + MODEL_HELP)
                else:
                    self._request("/api/show", "show", {"model": self._local_reference()})
                return
            if phase == "show":
                capabilities = response.get("capabilities") if isinstance(response, dict) else None
                if (not isinstance(capabilities, list) or "completion" not in capabilities
                        or not local_model_metadata(response)):
                    self._pending_message = ""
                    self.request_failed.emit("Ollama could not confirm local text generation for this model. " + MODEL_HELP)
                else:
                    self._request("/api/chat", "chat", self._payload())
                return
            assistant = response.get("message") if isinstance(response, dict) else None
            if (not isinstance(assistant, dict) or response.get("done") is not True
                    or assistant.get("role") != "assistant"
                    or not isinstance(assistant.get("content"), str)
                    or not assistant["content"].strip()):
                raise ValueError("Ollama returned an invalid or empty reply. Please retry.")
            answer = assistant["content"].strip()[:12000]
            self._turns.append((self._pending_message, answer))
            self._pending_message = ""
            while self._turns and sum(len(a) + len(b) for a, b in self._turns) > MAX_HISTORY_CHARS:
                self._turns.popleft()
            self.metrics_received.emit({"model": self.preferences.model,
                                        "seconds": round(time.monotonic() - self._started, 2)})
            self.reply_received.emit(answer)
        except (ValueError, TypeError):
            self._pending_message = ""
            # Don't include raw response contents in errors (they can contain chat text).
            self.request_failed.emit("Ollama returned invalid model data or an empty/invalid reply. Please retry.")
