"""Local first-run setup and preferences; no account required."""

from dataclasses import replace
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QFormLayout, QLabel, QLineEdit, QPushButton, QSpinBox, QTabWidget, QVBoxLayout, QWidget)

from config import PERSONALITIES, THEMES, DEFAULT_MODEL
from ollama_client import OllamaClient
from sprites import companion_icon

STYLE = """
QDialog { background: #101e2b; color: #e9f4f4; }
QLabel, QCheckBox { color: #e9f4f4; }
QLabel#muted { color: #b3c8d2; }
QLineEdit, QPlainTextEdit, QComboBox, QSpinBox {
    background: #1a3040; color: #f0f8f8; border: 1px solid #3b5667;
    border-radius: 6px; padding: 7px; selection-background-color: #276b72;
}
QPushButton { background: #244958; color: #efffff; padding: 8px 12px;
    border: 1px solid #416b78; border-radius: 6px; }
QPushButton:hover { background: #316170; }
QPushButton:disabled { background: #24343d; color: #8b9ca6; }
QPushButton#primary { background: #78dbcc; color: #102b30; font-weight: bold; }
QTabWidget::pane { border: 1px solid #3b5667; }
QTabBar::tab { background: #1a3040; color: #dcebec; padding: 10px; }
QTabBar::tab:selected { background: #315866; }
"""


def note(text):
    label = QLabel(text)
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setObjectName("muted")
    return label


class SettingsDialog(QDialog):
    def __init__(self, preferences, parent=None, settings_path=""):
        super().__init__(parent)
        self.original = preferences
        self.result_preferences = None
        self.setWindowTitle("Make Aquaria yours" if not preferences.setup_complete else "Aquaria settings")
        self.resize(520, 560)
        self.setStyleSheet(STYLE)
        layout = QVBoxLayout(self)
        layout.addWidget(note("A little companion, on your terms. No account needed."))
        tabs = QTabWidget()
        layout.addWidget(tabs)

        character = QWidget()
        form = QFormLayout(character)
        self.user_name = QLineEdit(preferences.user_name)
        self.user_name.setMaxLength(40)
        self.user_name.setPlaceholderText("Optional")
        self.companion_name = QLineEdit(preferences.companion_name)
        self.companion_name.setMaxLength(30)
        self.personality = QComboBox()
        self.personality.addItems(list(PERSONALITIES))
        self.personality.setCurrentText(preferences.personality)
        self.theme = QComboBox()
        self.theme.addItems(THEMES)
        self.theme.setCurrentText(preferences.theme)
        form.addRow("Your name", self.user_name)
        form.addRow("Companion name", self.companion_name)
        form.addRow("Personality", self.personality)
        form.addRow("Colours", self.theme)
        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumHeight(150)
        self.preview.setPixmap(companion_icon(preferences.theme).pixmap(128, 128))
        self.theme.currentTextChanged.connect(lambda theme: self.preview.setPixmap(companion_icon(theme).pixmap(128, 128)))
        form.addRow(self.preview)
        form.addRow(note("Expressions are playful animations. Aquaria does not have feelings or know your mental state."))
        tabs.addTab(character, "Character")

        ai = QWidget()
        ai_layout = QVBoxLayout(ai)
        self.local_ai = QCheckBox("Use local AI for conversations")
        self.local_ai.setChecked(preferences.local_ai)
        ai_layout.addWidget(self.local_ai)
        ai_layout.addWidget(note("Turn this off to use limited preset replies without Ollama."))
        self.model = QComboBox()
        self.model.setEditable(False)
        self.model.setPlaceholderText("Choose an installed model")
        self.model.addItem(preferences.model)
        ai_layout.addWidget(QLabel("Local model"))
        ai_layout.addWidget(self.model)
        self.check = QPushButton("Check installed models")
        self.check.clicked.connect(self.check_models)
        ai_layout.addWidget(self.check)
        self.model_status = note("Check your installed models before choosing a different one.")
        ai_layout.addWidget(self.model_status)
        ai_layout.addWidget(note(
            "Install and start Ollama in local-only mode as described in PRIVACY.md. "
            f"If you need a starting model, run ollama pull {DEFAULT_MODEL} yourself. "
            "Then check installed models, choose one and save. Aquaria never downloads models."))
        ai_layout.addStretch()
        tabs.addTab(ai, "Chat")

        notifications = QWidget()
        notify_layout = QVBoxLayout(notifications)
        self.reminders = QCheckBox("Occasional check-ins and break reminders")
        self.reminders.setChecked(preferences.reminders)
        notify_layout.addWidget(self.reminders)
        self.minutes = QSpinBox()
        self.minutes.setRange(15, 180)
        self.minutes.setSuffix(" minutes")
        self.minutes.setValue(preferences.reminder_minutes)
        notify_layout.addWidget(self.minutes)
        self.quiet = QCheckBox("Quiet mode — pause all proactive messages")
        self.quiet.setChecked(preferences.quiet)
        self.desktop_notifications = QCheckBox("Also show generic desktop notifications")
        self.desktop_notifications.setChecked(preferences.desktop_notifications)
        notify_layout.addWidget(self.quiet)
        notify_layout.addWidget(self.desktop_notifications)
        notify_layout.addWidget(note("Reminders pause while sleeping, chatting or in quiet mode. "
                                     "Desktop alerts contain no chat text. Missed messages stay in this session's chat."))
        notify_layout.addStretch()
        tabs.addTab(notifications, "Reminders")

        privacy = QWidget()
        privacy_layout = QVBoxLayout(privacy)
        privacy_layout.addWidget(note(
            "• Chat and recent conversation context stay in memory; Aquaria does not write them to disk.\n"
            "• Clear conversation clears the draft, visible chat and future model context. "
            "Cancellation does not erase data already sent to Ollama.\n"
            "• Names, colours, model choice and reminder preferences are saved on this device.\n"
            "• AI requests go only to 127.0.0.1. Model metadata cannot prove where the server runs inference.\n"
            "• Disable Ollama cloud features (OLLAMA_NO_CLOUD=1) and restart Ollama for a stronger local-only setup.\n"
            "• There is no browser/screen monitoring, analytics, account or telemetry in this app.\n"
            "• Ollama, your OS and other software have their own data handling. Local does not mean encrypted or guaranteed secure.\n"
            "• Aquaria is a fictional companion, not a therapist. AI replies may be wrong."
        ))
        privacy_layout.addWidget(note("Preference location:\n" + settings_path))
        privacy_layout.addStretch()
        tabs.addTab(privacy, "Privacy")
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.probe = OllamaClient(self)
        self.probe.models_received.connect(self.models_ready)
        self.probe.request_failed.connect(self.model_error)

    def check_models(self):
        self.check.setEnabled(False)
        self.model_status.setText("Checking Ollama on this computer…")
        self.probe.check_models()

    def models_ready(self, names):
        self.check.setEnabled(True)
        selected = self.model.currentText() or self.original.model
        self.model.clear()
        self.model.addItems(names)
        self.model.setCurrentIndex(self.model.findText(selected, Qt.MatchFlag.MatchFixedString | Qt.MatchFlag.MatchCaseSensitive))
        if selected in names:
            self.model_status.setText(f"Found {len(names)} candidate model(s). Aquaria checks text generation before sending chat.")
        elif names:
            self.model_status.setText(f"{selected} is unavailable. Choose an installed model or turn off local AI.")
        else:
            self.model_status.setText("No candidate models found. Install a local model or turn off local AI.")

    def model_error(self, reason):
        self.check.setEnabled(True)
        self.model_status.setText(reason)

    def accept(self):
        self.result_preferences = replace(self.original,
            user_name=self.user_name.text().strip(), companion_name=self.companion_name.text().strip() or "Aquaria",
            theme=self.theme.currentText(), personality=self.personality.currentText(),
            model=self.model.currentText() or self.original.model, local_ai=self.local_ai.isChecked(),
            reminders=self.reminders.isChecked(), reminder_minutes=self.minutes.value(),
            quiet=self.quiet.isChecked(), desktop_notifications=self.desktop_notifications.isChecked(),
            setup_complete=True)
        super().accept()

    def done(self, result):
        self.probe.cancel()
        super().done(result)
