from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap, QPolygon

from editor.theme import active_theme

ICON_SIZE = 16
TRIANGLES = {
    "play": ((4, 2), (13, 8), (4, 14)),
    "back": ((12, 2), (5, 8), (12, 14)),
    "forward": ((4, 2), (11, 8), (4, 14)),
}
BARS = {
    "pause": ((3, 2, 4, 13), (9, 2, 4, 13)),
    "back": ((3, 2, 2, 13),),
    "forward": ((11, 2, 2, 13),),
}


def icon(name: str) -> QIcon:
    theme = active_theme()
    result = QIcon(_draw(name, theme.text))
    result.addPixmap(_draw(name, theme.disabled), QIcon.Mode.Disabled)
    return result


def _draw(name: str, color: str) -> QPixmap:
    image = QPixmap(ICON_SIZE, ICON_SIZE)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setPen(QColor(color))
    painter.setBrush(QColor(color))
    if name in TRIANGLES:
        painter.drawPolygon(QPolygon([QPoint(x, y) for x, y in TRIANGLES[name]]))
    for bar in BARS.get(name, ()):
        painter.fillRect(QRect(*bar), QColor(color))
    painter.end()
    return image
