"""Only preferences are persisted. Chat messages never pass through this module."""

from dataclasses import asdict, dataclass
from PySide6.QtCore import QSettings

PERSONALITIES = {
    "Gentle": "Be warm, calm and encouraging, without being patronizing.",
    "Playful": "Be lighthearted and imaginative. Use occasional gentle humor, never at the user's expense.",
    "Straightforward": "Be friendly, clear and practical. Avoid unnecessary small talk.",
}
THEMES = ("Lagoon", "Lavender", "Sunset")
DEFAULT_MODEL = "qwen2.5:0.5b"


@dataclass
class Preferences:
    user_name: str = ""
    companion_name: str = "Aquaria"
    personality: str = "Gentle"
    theme: str = "Lagoon"
    model: str = DEFAULT_MODEL
    local_ai: bool = True
    reminders: bool = False
    reminder_minutes: int = 45
    quiet: bool = False
    desktop_notifications: bool = False
    setup_complete: bool = False


class PreferenceStore:
    def __init__(self, settings=None):
        self.settings = settings if settings is not None else QSettings("Aquaria", "Aquaria")

    def load(self):
        p = Preferences()
        for key, default in asdict(p).items():
            value = self.settings.value(key, default)
            if isinstance(default, bool):
                value = str(value).lower() in ("true", "1")
            elif isinstance(default, int):
                try:
                    value = int(value)
                except (TypeError, ValueError):
                    value = default
            else:
                value = str(value).strip()
            setattr(p, key, value)
        p.user_name = p.user_name[:40]
        p.companion_name = p.companion_name[:30] or "Aquaria"
        p.personality = p.personality if p.personality in PERSONALITIES else "Gentle"
        p.theme = p.theme if p.theme in THEMES else "Lagoon"
        p.model = p.model[:100] or DEFAULT_MODEL
        p.reminder_minutes = max(15, min(180, p.reminder_minutes))
        return p

    def save(self, preferences):
        for key, value in asdict(preferences).items():
            self.settings.setValue(key, value)
        self.settings.sync()
        if self.settings.status() != QSettings.Status.NoError:
            raise OSError("Preferences could not be saved. Check your user-folder permissions.")

