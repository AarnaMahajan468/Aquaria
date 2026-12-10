"""Asynchronous loopback-only Ollama API. No chat persistence or telemetry."""

from collections import deque
import json
import time

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkProxy, QNetworkReply, QNetworkRequest

from behavior import system_prompt
from config import Preferences, DEFAULT_MODEL

MODEL = DEFAULT_MODEL
MAX_MESSAGE_LENGTH = 2000
MAX_HISTORY_CHARS = 10000
TIMEOUT_MS = 120000
RECENT_TURNS = 6
MAX_RESPONSE_BYTES = 512000


def local_model_names(response):
    """Reject known cloud aliases and require a local GGUF model record.

    This is a defensive check, not an attestation of an independently run server.
    Users should also disable Ollama cloud features; see PRIVACY.md.
    """
    if not isinstance(response, dict) or not isinstance(response.get("models"), list):
        raise ValueError("Ollama returned an invalid model list.")
    names = []
    for entry in response["models"]:
        if not isinstance(entry, dict):
            continue
        name = entry.get("name", "")
        details = entry.get("details", {})
        if (isinstance(name, str) and name and "cloud" not in name.lower()
                and not entry.get("remote_host") and not entry.get("remote_model")
                and isinstance(details, dict) and details.get("format") == "gguf"):
            names.append(name)
    return sorted(set(names))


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
        return {"model": self.preferences.model, "messages": messages, "stream": False,
                "options": {"num_ctx": 4096, "num_predict": 512}}

    def _on_finished(self):
        reply = self._reply
        if reply is None:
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
            failure = f"Ollama returned HTTP {status}. Check the model and server, then retry."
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
                        "Selected local model is not installed or is unsupported. "
                        "Open Settings → Check installed models. Cloud aliases are not supported.")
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
