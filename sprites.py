"""Original Aquaria pixel art with palettes and small expression overlays."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap

PALETTES = {
    "Lagoon": {"X": "#174865", "A": "#37c9ce", "L": "#82ebea", "D": "#219bb7", "F": "#5099dd", "C": "#cbfff4"},
    "Lavender": {"X": "#3e365e", "A": "#a08bdc", "L": "#d9c9ff", "D": "#7864b0", "F": "#d68ebe", "C": "#f3e7ff"},
    "Sunset": {"X": "#70424b", "A": "#f2ab76", "L": "#ffdab0", "D": "#d57a61", "F": "#e58ca1", "C": "#fff0d1"},
}


def draw_dragon(painter, theme="Lagoon", state="idle", x=10, y=22, size=5):
    palette = {**PALETTES[theme], "E": "#10334f", "W": "#f5fffd", "R": "#fc9eb7"}
    closed = state in ("sleeping", "sleeping_out", "happy")
    for row, pixels in enumerate(DRAGON):
        for column, pixel in enumerate(pixels):
            if pixel == ".":
                continue
            colour = "A" if closed and pixel in "EW" else pixel
            painter.fillRect(x + column * size, y + row * size, size, size, QColor(palette[colour]))
    def pixel(col, row, width=1):
        painter.fillRect(x + col * size, y + row * size, width * size, size, QColor(palette["E"]))
    if closed:
        for col in (6, 10):
            pixel(col, 8, 2)
            if state == "happy":
                pixel(col + 1, 7)
    elif state == "concerned":
        pixel(6, 6)
        pixel(11, 6)
    elif state in ("curious", "thinking"):
        pixel(10, 5, 2)
    elif state == "waking":
        pixel(6, 8, 2)
        pixel(10, 8, 2)


def companion_icon(theme="Lagoon", unread=False):
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    draw_dragon(painter, theme, x=4, y=8, size=2)
    if unread:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#f49b83"))
        painter.drawEllipse(46, 2, 16, 16)
    painter.end()
    return QIcon(pixmap)

DRAGON = ('........X...................', '.......XFX..................', '......XFFX..................', '.....XFFFXX.................', '....XXLLLLLXXX..............', '...XLLLAALLLLX..............', '..XLLAAAALLLLAX.............', '..XLAAWEAAWELAAX....XX......', '.XLLAAEEAAEEALAAX..XLLX.....', '.XLAAAEEAAEEALAAX.XLAAX.....', 'XLLARAAAAARRAAAX..XAAX......', 'XLLAAAXAAAAAAAX...XAX.......', '.XXLXXAAAXXAAX....XAX.......', '...XXXLLAALAAX....XAX..XX...', '....XLLLAALAAX....XAX.XLFX..', '...XLFLAAALAAX....XAXXLFFX..', '...XFFLCAALAAAX...XLLAFFX...', '....XXLCCCLAADAXXXLLAAXX....', '.....XLLCCLAAADDALAAXX......', '.....XAAALLLAAAAAAXX........', '......XALLLAAAXXXX..........', '.......XXXXLAX..............', '...........XX...............')
