from datetime import datetime
import time

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest

from behavior import greeting, reaction_for
from config import Preferences
from main import Aquaria
from settings_dialog import SettingsDialog


def make_companion(app, store):
    prefs = Preferences(local_ai=False, setup_complete=True)
    store.save(prefs)
    widget = Aquaria(store=store, startup=False, quit_app=False)
    widget.move(50, 50)
    widget.show()
    app.processEvents()
    return widget


def dispose(widget):
    widget.request_quit()
    widget.quit_timer.stop()
    widget.finish_quit()
    widget.deleteLater()


def test_preferences_roundtrip_and_validation(store):
    prefs = Preferences(user_name="Aarna", theme="Lavender", reminders=True, reminder_minutes=30)
    store.save(prefs)
    assert store.load() == prefs
    store.settings.setValue("reminder_minutes", "broken")
    store.settings.setValue("theme", "unknown")
    store.settings.setValue("quiet", "false")
    assert store.load().reminder_minutes == 45
    assert store.load().theme == "Lagoon"
    assert store.load().quiet is False


def test_greeting_and_reactions():
    assert "morning, Aarna" in greeting(Preferences(user_name="Aarna"), datetime(2026, 12, 10, 8))
    assert "evening" in greeting(Preferences(), datetime(2026, 12, 10, 22))
    assert reaction_for("I am sad") == "concerned"
    assert reaction_for("I finished my task") == "happy"
    assert reaction_for("How does this work?") == "curious"


def test_click_opens_chat_but_drag_does_not(app, store):
    widget = make_companion(app, store)
    try:
        QTest.mouseClick(widget, Qt.MouseButton.LeftButton, pos=QPoint(40, 60))
        assert widget.chat.isVisible()
        widget.chat.hide()
        original = widget.pos()
        start = widget.mapToGlobal(QPoint(40, 60))
        press = QMouseEvent(QMouseEvent.Type.MouseButtonPress, QPointF(40, 60), QPointF(start),
                            Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        app.sendEvent(widget, press)
        end = start + QPoint(70, 30)
        move = QMouseEvent(QMouseEvent.Type.MouseMove, QPointF(110, 90), QPointF(end),
                           Qt.MouseButton.NoButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        app.sendEvent(widget, move)
        release = QMouseEvent(QMouseEvent.Type.MouseButtonRelease, QPointF(40, 60), QPointF(end),
                              Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
        app.sendEvent(widget, release)
        assert widget.pos() != original
        assert not widget.chat.isVisible()
    finally:
        dispose(widget)


def test_sleep_wake_and_quit(app, store):
    widget = make_companion(app, store)
    try:
        widget.express("happy")
        widget.sleep()
        widget.return_to_idle()
        assert widget.state == "sleeping"
        widget.open_chat()
        assert widget.state == "waking"
        widget.return_to_idle()
        assert widget.state == "idle"
        widget.request_quit()
        widget.wake()
        assert widget.state == "sleeping_out"
        assert not widget.chat.isVisible()
    finally:
        dispose(widget)


def test_reminders_opt_in_and_no_catchup(app, store):
    widget = make_companion(app, store)
    try:
        now = time.monotonic() + 5000
        widget.check_reminder(now)
        assert widget.unread == 0  # Off by default
        widget.preferences.reminders = True
        widget.next_reminder = now
        widget.last_interaction = now - 1000
        widget.check_reminder(now)
        assert widget.unread == 1
        widget.check_reminder(now + 1)
        assert widget.unread == 1  # no burst
        for condition in ("quiet", "sleeping", "visible", "dialog"):
            widget.preferences.quiet = condition == "quiet"
            widget.state = "sleeping" if condition == "sleeping" else "idle"
            widget._dialog_open = condition == "dialog"
            widget.chat.setVisible(condition == "visible")
            widget.next_reminder = now
            before = widget.chat.history.toPlainText()
            widget.check_reminder(now)
            assert widget.chat.history.toPlainText() == before
    finally:
        dispose(widget)


def test_clear_and_unread_privacy(app, store):
    widget = make_companion(app, store)
    try:
        secret = "private message example 87351"
        widget.chat.ollama._turns.append((secret, "answer"))
        widget.chat.add_companion_message(secret)
        assert widget.unread == 1
        widget.open_chat()
        assert widget.unread == 0
        widget.chat.clear_conversation()
        assert not widget.chat.ollama._turns
        assert not widget.chat.history.toPlainText()
        store.settings.sync()
        from pathlib import Path
        assert secret not in Path(store.settings.fileName()).read_text()
    finally:
        dispose(widget)


def test_settings_and_preset_chat(app, store):
    widget = make_companion(app, store)
    try:
        dialog = SettingsDialog(widget.preferences, widget)
        dialog.companion_name.setText("Ripple")
        dialog.theme.setCurrentText("Sunset")
        dialog.personality.setCurrentText("Playful")
        dialog.accept()
        prefs = dialog.result_preferences
        assert prefs.companion_name == "Ripple"
        assert prefs.theme == "Sunset"
        widget.chat.configure(prefs)
        widget.chat.message_input.setText("hello")
        widget.chat.send_message()
        assert "Ripple" in widget.chat.history.toPlainText()
        assert not widget.chat.ollama.busy
        dialog.deleteLater()
    finally:
        dispose(widget)

