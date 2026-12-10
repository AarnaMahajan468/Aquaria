"""Aquaria desktop beta. Run with Python, or package with build_windows.bat."""

import argparse
import sys
import time

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import (QApplication, QDialog, QInputDialog, QLineEdit, QMenu,
    QMessageBox, QSystemTrayIcon, QWidget)

from behavior import greeting, reaction_for
from chat_dialog import ChatDialog
from config import PreferenceStore
from settings_dialog import SettingsDialog
from sprites import companion_icon, draw_dragon

BOB_OFFSETS = (0, 1, 3, 5, 6, 5, 3, 1)


class Aquaria(QWidget):
    def __init__(self, store=None, startup=True, quit_app=True):
        super().__init__()
        self.store = store or PreferenceStore()
        self.preferences = self.store.load()
        self.quit_app = quit_app
        self.setWindowTitle("Aquaria")
        self.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                            | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(164, 170)
        self.setAccessibleName("Aquaria desktop companion")
        self.setToolTip("Click to chat · drag to move · right-click for controls")
        self.state = "idle"
        self.idle_frame = 0
        self.unread = 0
        self._press_pos = None
        self._drag_origin = None
        self._dragged = False
        self._closing = False
        self._allow_close = False
        self._dialog_open = False
        self._last_reaction = "idle"
        self._reminder_index = 0
        self.last_interaction = time.monotonic()
        self.next_reminder = self.last_interaction + self.preferences.reminder_minutes * 60

        self.idle_timer = QTimer(self)
        self.idle_timer.timeout.connect(self.advance_idle)
        self.idle_timer.start(110)
        self.state_timer = QTimer(self)
        self.state_timer.setSingleShot(True)
        self.state_timer.timeout.connect(self.return_to_idle)
        self.reminder_timer = QTimer(self)
        self.reminder_timer.timeout.connect(self.check_reminder)
        self.reminder_timer.start(15000)
        self.quit_timer = QTimer(self)
        self.quit_timer.setSingleShot(True)
        self.quit_timer.timeout.connect(self.finish_quit)

        self.chat = ChatDialog(self.preferences, self)
        self.chat.message_received.connect(self.on_message)
        self.chat.viewed.connect(self.clear_unread)
        self.chat.user_sent.connect(self.react_to_message)
        self.chat.waiting_changed.connect(self.on_waiting)
        self.chat.settings_requested.connect(self.open_settings)
        self.menu = QMenu(self)
        self.menu.addAction("Open chat", self.open_chat)
        self.menu.addAction("Say hello", self.say_hello)
        self.menu.addSeparator()
        self.menu.addAction("Wake up", self.wake)
        self.menu.addAction("Sleep", self.sleep)
        self.menu.addAction("Smile", lambda: self.express("happy"))
        self.menu.addAction("Look curious", lambda: self.express("curious"))
        self.menu.addAction("Look concerned", lambda: self.express("concerned"))
        self.menu.addSeparator()
        self.menu.addAction("Celebrate a completed goal", self.celebrate_goal)
        self.quiet_action = self.menu.addAction("Quiet mode")
        self.quiet_action.setCheckable(True)
        self.quiet_action.setChecked(self.preferences.quiet)
        self.quiet_action.toggled.connect(self.set_quiet)
        self.menu.addAction("Settings and privacy", self.open_settings)
        self.menu.addAction("Clear conversation", self.chat.clear_conversation)
        self.menu.addSeparator()
        self.menu.addAction("Quit", self.request_quit)
        self.tray = QSystemTrayIcon(companion_icon(self.preferences.theme), self)
        self.tray.setContextMenu(self.menu)
        self.tray.setToolTip(self.preferences.companion_name)
        self.tray.activated.connect(self.tray_activated)
        self.tray.messageClicked.connect(self.open_chat)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
        self.refresh_icon()
        self.startup_timer = QTimer(self)
        self.startup_timer.setSingleShot(True)
        self.startup_timer.timeout.connect(self.startup)
        if startup:
            self.startup_timer.start(150)

    def startup(self):
        if self._closing:
            return
        if not self.preferences.setup_complete:
            self.open_settings()
        if not self._closing and self.state != "sleeping":
            self.wake()
            if not self.preferences.quiet:
                self.say_hello()

    def advance_idle(self):
        self.idle_frame = (self.idle_frame + 1) % len(BOB_OFFSETS)
        self.update()

    def set_state(self, state, duration=0):
        if self._closing and state != "sleeping_out":
            return
        self.state_timer.stop()
        self.state = state
        if duration:
            self.state_timer.start(duration)
        self.update()

    def return_to_idle(self):
        if self.state not in ("sleeping", "sleeping_out"):
            self.set_state("thinking" if self.chat.ollama.busy else "idle")

    def express(self, state):
        if not self._closing and self.state != "sleeping":
            self.set_state(state, 5000)

    def wake(self):
        if self._closing:
            return
        if not self.idle_timer.isActive():
            self.idle_timer.start()
        self.set_state("waking", 900)
        self.reset_reminder()

    def sleep(self):
        if self._closing:
            return
        self.set_state("sleeping")
        self.idle_timer.stop()
        self.chat.stop_reply()
        self.chat.hide()
        self.reset_reminder()

    def react_to_message(self, text):
        self.last_interaction = time.monotonic()
        self._last_reaction = reaction_for(text)
        self.express(self._last_reaction)

    def on_waiting(self, waiting):
        if self.state not in ("sleeping", "sleeping_out") and not self._closing:
            if waiting:
                self.set_state("thinking")
            else:
                self.express(self._last_reaction)

    def paintEvent(self, event):
        painter = QPainter(self)
        offset = 6 if self.state in ("sleeping", "sleeping_out") else BOB_OFFSETS[self.idle_frame]
        draw_dragon(painter, self.preferences.theme, self.state, x=10, y=23 + offset)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        if self.state in ("sleeping", "sleeping_out"):
            painter.setPen(QColor("#d3edf4"))
            painter.drawText(96, 21, "z z z")
        elif self.state == "thinking":
            painter.setPen(QColor("#b7fff2"))
            painter.drawText(96, 21, "." * (1 + self.idle_frame % 3))
        elif self.state == "curious":
            painter.setPen(QColor("#b7fff2"))
            painter.drawText(106, 21, "?")
        label = "Sleeping…" if self.state == "sleeping_out" else self.preferences.companion_name
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#142d3b"))
        painter.drawRoundedRect(4, 146, 156, 22, 8, 8)
        painter.setPen(QColor("#e5f8f5"))
        shown = painter.fontMetrics().elidedText(label, Qt.TextElideMode.ElideRight, 144)
        painter.drawText(8, 146, 148, 22, Qt.AlignmentFlag.AlignCenter, shown)
        if self.unread:
            painter.setBrush(QColor("#f5a18d"))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(132, 4, 28, 28)
            painter.setPen(QColor("#2a2530"))
            painter.drawText(132, 4, 28, 28, Qt.AlignmentFlag.AlignCenter, str(min(self.unread, 99)))
        painter.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and not self._closing:
            self._press_pos = event.globalPosition().toPoint()
            self._drag_origin = self.pos()
            self._dragged = False
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._press_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            delta = event.globalPosition().toPoint() - self._press_pos
            if delta.manhattanLength() >= QApplication.startDragDistance():
                self._dragged = True
            if self._dragged:
                self.move(self._drag_origin + delta)
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._press_pos is not None:
            dragged = self._dragged
            self._press_pos = None
            self._drag_origin = None
            if dragged:
                self.clamp_to_screen()
            else:
                self.open_chat()
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def clamp_to_screen(self):
        screen = QApplication.screenAt(self.frameGeometry().center()) or self.screen()
        bounds = screen.availableGeometry()
        self.move(max(bounds.left(), min(self.x(), bounds.right() + 1 - self.width())),
                  max(bounds.top(), min(self.y(), bounds.bottom() + 1 - self.height())))

    def contextMenuEvent(self, event):
        if not self._closing:
            self.menu.popup(event.globalPos())
        event.accept()

    def tray_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.open_chat()

    def open_chat(self):
        if self._closing or self._dialog_open:
            return
        if self.state == "sleeping":
            self.wake()
        self.last_interaction = time.monotonic()
        self.chat.show_near(self)

    def say_hello(self):
        if not self._closing:
            self.chat.add_companion_message(greeting(self.preferences))

    def on_message(self):
        if self.chat.isVisible() and self.chat.isActiveWindow() and not self.chat.isMinimized():
            self.clear_unread()
            return
        self.unread = min(99, self.unread + 1)
        self.refresh_icon()
        if (self.preferences.desktop_notifications and not self.preferences.quiet
                and self.state not in ("sleeping", "sleeping_out") and self.tray.isVisible()):
            self.tray.showMessage("Aquaria", "You have a new message. Click your companion to read it.")

    def clear_unread(self):
        self.unread = 0
        if hasattr(self, "tray"):
            self.refresh_icon()

    def refresh_icon(self):
        icon = companion_icon(self.preferences.theme, bool(self.unread))
        self.setWindowIcon(icon)
        self.chat.setWindowIcon(icon)
        self.tray.setIcon(icon)
        self.tray.setToolTip(self.preferences.companion_name + (f" · {self.unread} unread" if self.unread else ""))
        self.update()

    def reset_reminder(self):
        self.next_reminder = time.monotonic() + self.preferences.reminder_minutes * 60

    def check_reminder(self, now=None):
        now = time.monotonic() if now is None else now
        if now < self.next_reminder:
            return
        # No catch-up bursts after suspension or quiet mode.
        self.next_reminder = now + self.preferences.reminder_minutes * 60
        if (not self.preferences.reminders or self.preferences.quiet or self._closing or self._dialog_open
                or self.state in ("sleeping", "sleeping_out") or self.chat.ollama.busy
                or self.chat.isVisible() or now - self.last_interaction < 120):
            return
        messages = ["A gentle break reminder: would you like a moment to stretch or get some water?",
                    "A little check-in: how is your day going? No need to reply if you're busy.",
                    "Curious about your next small goal. You can tell me whenever you like."]
        self.express("curious")
        self.chat.add_companion_message(messages[self._reminder_index % len(messages)])
        self._reminder_index += 1

    def set_quiet(self, enabled):
        self.preferences.quiet = enabled
        self.save_preferences()
        self.reset_reminder()

    def save_preferences(self):
        try:
            self.store.save(self.preferences)
        except OSError as exc:
            QMessageBox.warning(self, "Settings", str(exc))

    def open_settings(self):
        if self._closing or self._dialog_open:
            return
        self._dialog_open = True
        dialog = SettingsDialog(self.preferences, self, self.store.settings.fileName())
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.preferences = dialog.result_preferences
            self.chat.configure(self.preferences)
            self.quiet_action.blockSignals(True)
            self.quiet_action.setChecked(self.preferences.quiet)
            self.quiet_action.blockSignals(False)
            self.reset_reminder()
            self.refresh_icon()
            self.save_preferences()
        dialog.deleteLater()
        self._dialog_open = False

    def celebrate_goal(self):
        if self._closing or self._dialog_open:
            return
        self._dialog_open = True
        title, accepted = QInputDialog.getText(self, "A small win", "What did you complete? (optional)", QLineEdit.EchoMode.Normal)
        self._dialog_open = False
        if accepted and not self._closing:
            detail = title.strip()[:200]
            self.express("happy")
            self.chat.add_companion_message("A little celebration for you! " +
                (f"You completed: {detail}. " if detail else "") + "Give yourself credit for that step.")

    def request_quit(self):
        if self._closing:
            return
        self._closing = True
        self.menu.hide()
        self.chat.hide()
        self.chat.clear_conversation()
        self.startup_timer.stop()
        self.reminder_timer.stop()
        self.idle_timer.stop()
        self.set_state("sleeping_out")
        self.quit_timer.start(900)

    def finish_quit(self):
        self._allow_close = True
        self.chat.close()
        self.tray.hide()
        self.idle_timer.stop()
        self.state_timer.stop()
        self.close()
        if self.quit_app:
            QApplication.instance().quit()

    def closeEvent(self, event):
        if self._allow_close:
            event.accept()
        else:
            event.ignore()
            self.request_quit()


def main():
    parser = argparse.ArgumentParser(description="Aquaria desktop companion")
    parser.add_argument("--smoke-test", action="store_true", help="Launch briefly with temporary settings and no network")
    args = parser.parse_args()
    app = QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)
    app.setFont(QFont("Segoe UI", 10))
    temporary = None
    store = None
    if args.smoke_test:
        import tempfile
        from PySide6.QtCore import QSettings
        temporary = tempfile.TemporaryDirectory()
        store = PreferenceStore(QSettings(temporary.name + "/smoke.ini", QSettings.Format.IniFormat))
    dragon = Aquaria(store=store, startup=not args.smoke_test)
    desktop = app.primaryScreen().availableGeometry()
    dragon.move(desktop.right() - dragon.width() - 32, desktop.bottom() - dragon.height() - 32)
    dragon.clamp_to_screen()
    dragon.show()
    if args.smoke_test:
        QTimer.singleShot(250, dragon.request_quit)
    result = app.exec()
    if temporary:
        temporary.cleanup()
    return result


if __name__ == "__main__":
    sys.exit(main())
