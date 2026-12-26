from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QObject,
    QRect,
    Qt,
    QTimer,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import QColor, QIcon, QPainter, QPaintEvent
from PySide6.QtWidgets import QWidget

from editor.theme import active_theme

ICON_SIZE = 256
HOLD_MILLISECONDS = 700
FADE_MILLISECONDS = 900


class Opening(QWidget):
    finished = Signal()

    def __init__(self, window: QWidget, icon: QIcon) -> None:
        super().__init__(window)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._icon = icon
        self._opacity = 1.0
        self._fade = QVariantAnimation(self)
        self._fade.setDuration(FADE_MILLISECONDS)
        self._fade.setStartValue(1.0)
        self._fade.setEndValue(0.0)
        self._fade.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self._fade.valueChanged.connect(self._set_opacity)
        self._fade.finished.connect(self._finish)
        window.installEventFilter(self)
        self.setGeometry(window.rect())
        self.raise_()

    def play(self) -> None:
        QTimer.singleShot(HOLD_MILLISECONDS, self._fade.start)

    def eventFilter(self, window: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.Resize:
            self.setGeometry(self.parentWidget().rect())
        return super().eventFilter(window, event)

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setOpacity(self._opacity)
        painter.fillRect(self.rect(), QColor(active_theme().background))
        icon_area = QRect(0, 0, ICON_SIZE, ICON_SIZE)
        icon_area.moveCenter(self.rect().center())
        self._icon.paint(painter, icon_area)

    def _set_opacity(self, opacity: float) -> None:
        self._opacity = opacity
        self.update()

    def _finish(self) -> None:
        self.parentWidget().removeEventFilter(self)
        self.hide()
        self.finished.emit()
        self.deleteLater()
