"""Asynchronous communication with Aquaria's local Ollama model."""

import json
from collections import deque

from PySide6.QtCore import QObject, QTimer, Qt, QUrl, Signal
from PySide6.QtNetwork import (
    QNetworkAccessManager,
    QNetworkProxy,
    QNetworkReply,
    QNetworkRequest,
)


ENDPOINT = "http://127.0.0.1:11434/api/chat"
MODEL = "qwen2.5:0.5b"
TIMEOUT_MS = 60_000
MAX_MESSAGE_LENGTH = 500
RECENT_TURNS = 2
SYSTEM_MESSAGE = (
    "You are Aquaria, a sweet, supportive water dragon. Give brief, helpful "
    "replies, and say when you are unsure."
)


class OllamaClient(QObject):
    reply_received = Signal(str)
    request_failed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._network = QNetworkAccessManager(self)
        self._network.setProxy(QNetworkProxy(QNetworkProxy.ProxyType.NoProxy))
        self._timeout = QTimer(self)
        self._timeout.setSingleShot(True)
        self._timeout.setTimerType(Qt.TimerType.PreciseTimer)
        self._timeout.timeout.connect(self._on_timeout)
        self._turns = deque(maxlen=RECENT_TURNS)
        self._reply = None
        self._pending_message = ""

    @property
    def busy(self):
        return self._reply is not None

    def send(self, message):
        if self.busy:
            return

        messages = [{"role": "system", "content": SYSTEM_MESSAGE}]
        for user_text, assistant_text in self._turns:
            messages.extend((
                {"role": "user", "content": user_text},
                {"role": "assistant", "content": assistant_text},
            ))
        messages.append({"role": "user", "content": message})
        payload = {
            "model": MODEL,
            "messages": messages,
            "stream": False,
            "options": {"num_ctx": 2048, "num_predict": 120},
        }

        request = QNetworkRequest(QUrl(ENDPOINT))
        request.setHeader(QNetworkRequest.KnownHeaders.ContentTypeHeader, "application/json")
        request.setAttribute(
            QNetworkRequest.Attribute.RedirectPolicyAttribute,
            QNetworkRequest.RedirectPolicy.ManualRedirectPolicy,
        )
        self._pending_message = message
        self._reply = self._network.post(request, json.dumps(payload).encode("utf-8"))
        self._reply.finished.connect(self._on_finished)
        self._timeout.start(TIMEOUT_MS)

    def cancel(self):
        if self._reply is None:
            return
        reply = self._reply
        self._reply = None
        self._pending_message = ""
        self._timeout.stop()
        reply.finished.disconnect(self._on_finished)
        reply.abort()
        reply.deleteLater()

    def _on_timeout(self):
        self.cancel()
        self.request_failed.emit("Ollama did not reply within 60 seconds. Try again.")

    def _on_finished(self):
        reply = self._reply
        message = self._pending_message
        self._reply = None
        self._pending_message = ""
        self._timeout.stop()
        reply.deleteLater()

        status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
        if status == 404:
            self.request_failed.emit(f"Install the model with ollama pull {MODEL}.")
            return
        if status is not None and status != 200:
            self.request_failed.emit(f"Ollama returned HTTP {status}. Check the Ollama server.")
            return
        if reply.error() != QNetworkReply.NetworkError.NoError:
            self.request_failed.emit("Could not reach Ollama. Check that it is running on port 11434.")
            return

        try:
            response = json.loads(bytes(reply.readAll()))
        except ValueError:
            response = None
        assistant = response.get("message") if isinstance(response, dict) else None
        if (
            isinstance(assistant, dict)
            and response.get("done") is True
            and assistant.get("role") == "assistant"
            and isinstance(assistant.get("content"), str)
            and (text := assistant["content"].strip())
        ):
            self._turns.append((message, text))
            self.reply_received.emit(text)
        else:
            self.request_failed.emit("Ollama returned an invalid or empty reply. Try again.")
