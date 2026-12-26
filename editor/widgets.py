from collections.abc import Callable

from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import QCheckBox, QDoubleSpinBox, QLabel, QPushButton

from editor.icons import icon
from editor.theme import active_theme

BOX_SIZE = 15


def create_button(
    action: Callable[[], None],
    text: str = "",
    icon_name: str = "",
    tooltip: str = "",
) -> QPushButton:
    button = QPushButton(text)
    button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    button.setToolTip(tooltip)
    button.setAccessibleName(text or tooltip)
    if icon_name:
        button.setProperty("kind", "transport")
        button.setIcon(icon(icon_name))
    button.clicked.connect(lambda: action())
    return button


def create_label(text: str, name: str = "") -> QLabel:
    label = QLabel(text)
    label.setObjectName(name)
    return label


def create_seconds_box(name: str, minimum: float, maximum: float) -> QDoubleSpinBox:
    box = QDoubleSpinBox()
    box.setRange(minimum, maximum)
    box.setDecimals(1)
    box.setSingleStep(0.5)
    box.setSuffix(" s")
    box.setAccessibleName(name)
    box.setKeyboardTracking(False)
    box.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
    box.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
    box.lineEdit().returnPressed.connect(box.clearFocus)
    return box


class CheckBox(QCheckBox):
    def __init__(self, text: str) -> None:
        super().__init__(text)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def sizeHint(self) -> QSize:
        return QSize(180, 26)

    def hitButton(self, position: QPoint) -> bool:
        return self.rect().contains(position)

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        theme = active_theme()
        is_enabled = self.isEnabled()
        color = QColor(theme.text if is_enabled else theme.disabled)
        mark_color = QColor(theme.accent if is_enabled else theme.disabled)
        box = QRect(0, (self.height() - BOX_SIZE) // 2, BOX_SIZE, BOX_SIZE)
        painter.fillRect(box, QColor(theme.block))
        if self.isChecked():
            painter.fillRect(box.adjusted(4, 4, -4, -4), mark_color)
        painter.setPen(color)
        text_area = self.rect().adjusted(BOX_SIZE + 9, 0, 0, 0)
        painter.drawText(text_area, Qt.AlignmentFlag.AlignVCenter, self.text())
