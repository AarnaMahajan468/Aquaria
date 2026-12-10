"""Chat UI with in-memory history, cancellation and unread-message signals."""

from datetime import datetime
from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtWidgets import (QApplication, QDialog, QHBoxLayout, QLabel, QLineEdit,
    QPlainTextEdit, QPushButton, QVBoxLayout)

from ollama_client import MAX_MESSAGE_LENGTH, OllamaClient
from replies import generate_reply
from settings_dialog import STYLE, note


class ChatDialog(QDialog):
    message_received = Signal()
    viewed = Signal()
    user_sent = Signal(str)
    waiting_changed = Signal(bool)
    settings_requested = Signal()

    def __init__(self, preferences, parent=None):
        super().__init__(parent, Qt.WindowType.Tool)
        self.preferences = preferences
        self.setWindowTitle(f"Chat with {preferences.companion_name}")
        self.resize(450, 490)
        self.setStyleSheet(STYLE)
        self.ollama = OllamaClient(self, preferences)
        self.ollama.reply_received.connect(self.show_reply)
        self.ollama.request_failed.connect(self.show_error)
        self.ollama.metrics_received.connect(self.show_metrics)
        layout = QVBoxLayout(self)
        title = QLabel("A LITTLE COMPANY")
        title.setStyleSheet("color: #8ce1d4; font-size: 12px; font-weight: bold; letter-spacing: 2px;")
        layout.addWidget(title)
        self.mode_label = note("")
        layout.addWidget(self.mode_label)
        self.history = QPlainTextEdit()
        self.history.setReadOnly(True)
        self.history.setMaximumBlockCount(400)
        self.history.setAccessibleName("Conversation history")
        self.history.setPlaceholderText("Say hello, ask a question, or think through a small next step.")
        layout.addWidget(self.history, 1)
        self.status = note("")
        self.status.setAccessibleName("Chat status")
        layout.addWidget(self.status)
        row = QHBoxLayout()
        self.message_input = QLineEdit()
        self.message_input.setMaxLength(MAX_MESSAGE_LENGTH)
        self.message_input.setPlaceholderText("What's on your mind?")
        self.message_input.setAccessibleName("Message")
        self.message_input.returnPressed.connect(self.send_message)
        self.send_button = QPushButton("Send")
        self.send_button.setObjectName("primary")
        self.send_button.setAutoDefault(False)
        self.send_button.clicked.connect(self.send_message)
        row.addWidget(self.message_input, 1)
        row.addWidget(self.send_button)
        layout.addLayout(row)
        controls = QHBoxLayout()
        self.stop_button = QPushButton("Stop reply")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop_reply)
        clear = QPushButton("Clear conversation")
        clear.clicked.connect(self.clear_conversation)
        settings = QPushButton("Settings")
        settings.clicked.connect(self.settings_requested.emit)
        for button in (self.stop_button, clear, settings):
            button.setAutoDefault(False)
            controls.addWidget(button)
        layout.addLayout(controls)
        layout.addWidget(note("Chat is not saved by Aquaria. AI can make mistakes."))
        self.update_mode_label()

    def update_mode_label(self):
        mode = f"Local AI · {self.preferences.model}" if self.preferences.local_ai else "Preset replies · no AI"
        self.mode_label.setText(mode)

    def configure(self, preferences):
        context_fields = ("model", "local_ai", "user_name", "companion_name", "personality")
        reset_context = any(getattr(self.preferences, field) != getattr(preferences, field)
                            for field in context_fields)
        self.preferences = preferences
        if reset_context:
            self.ollama.configure(preferences)
            self.set_waiting(False)
            self.status.setText("Model context reset. Use Clear conversation to remove the transcript.")
        else:
            self.ollama.preferences = preferences
        self.setWindowTitle(f"Chat with {preferences.companion_name}")
        self.update_mode_label()

    def append_history(self, speaker, text):
        stamp = datetime.now().strftime("%H:%M")
        self.history.appendPlainText(f"{speaker} · {stamp}\n{text}\n")
        bar = self.history.verticalScrollBar()
        bar.setValue(bar.maximum())

    def add_companion_message(self, text):
        self.append_history(self.preferences.companion_name, text)
        self.message_received.emit()

    def send_message(self):
        text = self.message_input.text().strip()
        if not text or self.ollama.busy:
            return
        self.append_history("You", text)
        self.message_input.setText("")
        self.user_sent.emit(text)
        if self.preferences.local_ai:
            # Set UI state first: validation can emit a synchronous error.
            self.set_waiting(True)
            self.ollama.send(text)
        else:
            self.status.setText("Preset response — no language model was used.")
            self.add_companion_message(generate_reply(text))

    def set_waiting(self, waiting):
        changed = self.stop_button.isEnabled() != waiting
        self.send_button.setEnabled(not waiting)
        self.stop_button.setEnabled(waiting)
        if waiting:
            self.status.setText("Thinking… first replies can take longer while the model loads.")
        if changed:
            self.waiting_changed.emit(waiting)

    def show_reply(self, text):
        self.set_waiting(False)
        self.add_companion_message(text)

    def show_metrics(self, metrics):
        self.status.setText(f"Reply received in {metrics['seconds']:.1f}s · recent context only")

    def show_error(self, reason):
        self.set_waiting(False)
        self.status.setText(reason + " You can use preset replies in Settings.")

    def stop_reply(self):
        if not self.ollama.busy:
            return
        self.ollama.cancel()
        self.set_waiting(False)
        self.status.setText("Reply stopped. You can send another message.")

    def clear_conversation(self):
        self.ollama.clear()
        self.history.clear()
        self.message_input.setText("")
        self.set_waiting(False)
        self.status.setText("Conversation and model context cleared.")
        self.viewed.emit()

    def event(self, event):
        result = super().event(event)
        if event.type() == QEvent.Type.WindowActivate and self.isVisible() and not self.isMinimized():
            self.viewed.emit()
        return result

    def show_near(self, companion):
        anchor = companion.frameGeometry()
        screen = QApplication.screenAt(anchor.center()) or companion.screen()
        bounds = screen.availableGeometry()
        self.show()
        if self.isMinimized():
            self.showNormal()
        frame = self.frameGeometry()
        self.resize(self.width() - max(0, frame.width() - bounds.width()),
                    self.height() - max(0, frame.height() - bounds.height()))
        frame = self.frameGeometry()
        x = anchor.right() + 9
        if x + frame.width() > bounds.right() + 1:
            x = anchor.left() - frame.width() - 8
        x = max(bounds.left(), min(x, bounds.right() + 1 - frame.width()))
        y = max(bounds.top(), min(anchor.top(), bounds.bottom() + 1 - frame.height()))
        self.move(x, y)
        self.raise_()
        self.activateWindow()
        self.message_input.setFocus()
        if self.isActiveWindow() and not self.isMinimized():
            self.viewed.emit()

