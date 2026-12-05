"""Aquaria, a small pixel-art desktop companion."""

import sys

from PySide6.QtCore import QPoint, QTimer, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QWidget


PIXEL_SIZE = 5
PADDING = 2 * PIXEL_SIZE
# Each character is one square. Dots leave the window transparent.
DRAGON = (
    "........X...................",
    ".......XFX..................",
    "......XFFX..................",
    ".....XFFFXX.................",
    "....XXLLLLLXXX..............",
    "...XLLLAALLLLX..............",
    "..XLLAAAALLLLAX.............",
    "..XLAAWEAAWELAAX....XX......",
    ".XLLAAEEAAEEALAAX..XLLX.....",
    ".XLAAAEEAAEEALAAX.XLAAX.....",
    "XLLARAAAAARRAAAX..XAAX......",
    "XLLAAAXAAAAAAAX...XAX.......",
    ".XXLXXAAAXXAAX....XAX.......",
    "...XXXLLAALAAX....XAX..XX...",
    "....XLLLAALAAX....XAX.XLFX..",
    "...XLFLAAALAAX....XAXXLFFX..",
    "...XFFLCAALAAAX...XLLAFFX...",
    "....XXLCCCLAADAXXXLLAAXX....",
    ".....XLLCCLAAADDALAAXX......",
    ".....XAAALLLAAAAAAXX........",
    "......XALLLAAAXXXX..........",
    ".......XXXXLAX..............",
    "...........XX...............",
)
PALETTE = {
    "X": QColor("#174865"),  # Outline
    "A": QColor("#37c9ce"),  # Scales
    "L": QColor("#82ebea"),  # Highlights
    "D": QColor("#219bb7"),  # Shaded scales
    "F": QColor("#5099dd"),  # Fins
    "C": QColor("#cbfff4"),  # Belly
    "E": QColor("#10334f"),  # Eyes
    "W": QColor("#f5fffd"),  # Eye sparkle
    "R": QColor("#fc9eb7"),  # Blush
}
BOB_OFFSETS = (0, 1, 3, 5, 6, 5, 3, 1)


class Aquaria(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Aquaria")
        self.setWindowFlags(
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(
            len(DRAGON[0]) * PIXEL_SIZE + 2 * PADDING,
            len(DRAGON) * PIXEL_SIZE + 2 * PADDING + max(BOB_OFFSETS),
        )

        self.drag_offset = None
        self.idle_frame = 0
        self.idle_timer = QTimer(self)
        self.idle_timer.timeout.connect(self.advance_idle)
        self.idle_timer.start(110)

        self.menu = QMenu(self)
        self.menu.addAction("Say hello", self.say_hello)
        self.menu.addAction("Quit", self.close)

    def advance_idle(self):
        self.idle_frame = (self.idle_frame + 1) % len(BOB_OFFSETS)
        self.update()

    def paintEvent(self, event):
        with QPainter(self) as painter:
            top = PADDING + BOB_OFFSETS[self.idle_frame]
            for row, pixels in enumerate(DRAGON):
                for column, pixel in enumerate(pixels):
                    if pixel != ".":
                        painter.fillRect(
                            PADDING + column * PIXEL_SIZE,
                            top + row * PIXEL_SIZE,
                            PIXEL_SIZE,
                            PIXEL_SIZE,
                            PALETTE[pixel],
                        )

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_offset = event.globalPosition().toPoint() - self.pos()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_offset)
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_offset = None
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event):
        self.menu.popup(event.globalPos())
        event.accept()

    def say_hello(self):
        QMessageBox.information(self, "Aquaria", "Hello, friend! You made my day.")

    def closeEvent(self, event):
        self.idle_timer.stop()
        super().closeEvent(event)
        # Tool windows need an explicit request to stop the application.
        QTimer.singleShot(0, QApplication.instance().quit)


def main():
    app = QApplication(sys.argv)
    dragon = Aquaria()
    desktop = app.primaryScreen().availableGeometry()
    dragon.move(
        max(desktop.left(), desktop.right() - dragon.width() - 32),
        max(desktop.top(), desktop.bottom() - dragon.height() - 32),
    )
    dragon.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
