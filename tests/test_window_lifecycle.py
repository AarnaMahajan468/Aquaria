import os
import unittest
from unittest.mock import patch

from PySide6.QtCore import QTimer, Qt
from PySide6.QtNetwork import QHostAddress, QTcpServer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

import main
import ollama_client


class WindowLifecycleTest(unittest.TestCase):
    def test_greeting_dismissal_and_explicit_quit(self):
        create_companion = main.Aquaria
        errors = []
        quit_requested = []

        def run_checked(check):
            try:
                check()
            except Exception as error:
                errors.append(error)
                QApplication.instance().exit(1)

        def create_test_companion():
            dragon = create_companion()

            def check_greeting():
                self.assertEqual(dragon.windowType(), Qt.WindowType.Tool)
                self.assertFalse(QApplication.instance().quitOnLastWindowClosed())
                self.assertTrue(dragon.hello_action.isEnabled())
                dragon.sleep_action.trigger()
                self.assertFalse(dragon.hello_action.isEnabled())
                with patch.object(QMessageBox, "information") as greeting:
                    dragon.hello_action.trigger()
                    dragon.say_hello()
                    greeting.assert_not_called()
                dragon.sleep_action.trigger()
                self.assertTrue(dragon.hello_action.isEnabled())

                def dismiss_with(method):
                    box = QApplication.activeModalWidget()
                    self.assertIsInstance(box, QMessageBox)
                    self.assertIs(box.parentWidget(), dragon)
                    method(box)

                for dismiss in (
                    lambda box: box.close(),
                    lambda box: box.button(QMessageBox.StandardButton.Ok).click(),
                    lambda box: QTest.keyClick(box, Qt.Key.Key_Escape),
                ):
                    QTimer.singleShot(0, lambda: run_checked(lambda: dismiss_with(dismiss)))
                    dragon.hello_action.trigger()
                    self.assertTrue(dragon.isVisible())
                    self.assertTrue(dragon.animation_timer.isActive())

                # Let the outer event loop process any auto-quit event from the dialog.
                QTimer.singleShot(20, lambda: run_checked(check_quit))

            def check_quit():
                self.assertFalse(dragon.close())
                self.assertTrue(dragon.isVisible())
                dragon.open_chat()
                self.assertTrue(dragon.chat.isVisible())
                dragon.chat.close()
                self.assertFalse(dragon.chat.isVisible())
                self.assertTrue(dragon.isVisible())
                dragon.open_chat()
                server = QTcpServer()
                self.assertTrue(server.listen(QHostAddress.SpecialAddress.LocalHost))
                try:
                    endpoint = f"http://127.0.0.1:{server.serverPort()}/api/chat"
                    with patch.object(ollama_client, "ENDPOINT", endpoint):
                        dragon.chat.message_input.setText("Pending during quit")
                        dragon.chat.send_button.click()
                    self.assertTrue(dragon.chat.ollama.busy)
                    quit_requested.append(True)
                    dragon.menu.actions()[-1].trigger()
                    self.assertFalse(dragon.chat.ollama.busy)
                    self.assertFalse(dragon.animation_timer.isActive())
                    self.assertFalse(dragon.chat.isVisible())
                    self.assertFalse(dragon.isVisible())
                finally:
                    server.close()

            app = QApplication.instance()
            watchdog = QTimer(dragon)
            watchdog.setSingleShot(True)
            watchdog.timeout.connect(lambda: app.exit(2))
            app.aboutToQuit.connect(watchdog.stop)
            watchdog.start(5000)
            QTimer.singleShot(0, lambda: run_checked(check_greeting))
            return dragon

        with patch.dict(os.environ, QT_QPA_PLATFORM="offscreen"):
            with patch.object(main, "Aquaria", create_test_companion):
                exit_code = main.main()

        if errors:
            raise errors[0]
        self.assertEqual(exit_code, 0)
        self.assertEqual(quit_requested, [True], "A dialog dismissal exited the application")
