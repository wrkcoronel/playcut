from collections.abc import Callable

from PySide6.QtCore import QPointF, QRectF, QSizeF, Qt, Signal
from PySide6.QtGui import QColor, QImage, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QWidget

from editor.caption import Caption
from editor.drawing import caption_bounds, draw_caption, draw_picture, fit_inside
from editor.output_format import OutputFormat, output_format
from editor.theme import active_theme
from editor.timeline import Timeline

CENTER_SNAP = 0.012


class Stage(QWidget):
    caption_pressed = Signal(object)
    caption_moved = Signal(int, float, float)
    drag_ended = Signal()

    def __init__(
        self, timeline: Timeline, get_picture: Callable[[], QImage | None]
    ) -> None:
        super().__init__()
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self._timeline = timeline
        self._get_picture = get_picture
        self._visible: tuple[tuple[int, Caption], ...] = ()
        self._selected: int | None = None
        self._dragged: int | None = None
        self._grab = QPointF()

    def show_position(self, position: float) -> None:
        captions = enumerate(self._timeline.captions)
        visible = tuple(item for item in captions if item[1].is_visible_at(position))
        if visible != self._visible:
            self._visible = visible
            self.update()

    def select(self, index: int | None) -> None:
        self._selected = index
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(active_theme().background))
        if not self._timeline.clips:
            return
        output = output_format(self._timeline.clips)
        area = self._output_area(output)
        painter.fillRect(area, QColor("#000000"))
        picture = self._get_picture()
        if picture is not None:
            draw_picture(painter, picture, area)
        painter.setClipRect(area)
        painter.translate(area.topLeft())
        scale = area.width() / output.width
        painter.scale(scale, scale)
        for index, caption in self._visible:
            draw_caption(painter, caption, output)
            if index == self._selected:
                pen = QPen(QColor(active_theme().playhead), 1, Qt.PenStyle.DashLine)
                pen.setCosmetic(True)
                painter.setPen(pen)
                painter.drawRect(caption_bounds(caption, output))

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton or not self._timeline.clips:
            return
        output = output_format(self._timeline.clips)
        point = self._to_output(event.position(), output)
        self._dragged = None
        for index, caption in reversed(self._visible):
            if caption_bounds(caption, output).contains(point):
                center = QPointF(caption.x * output.width, caption.y * output.height)
                self._dragged = index
                self._grab = center - point
                break
        self.caption_pressed.emit(self._dragged)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._dragged is None:
            return
        output = output_format(self._timeline.clips)
        center = self._to_output(event.position(), output) + self._grab
        x = _snap(center.x() / output.width)
        y = _snap(center.y() / output.height)
        self.caption_moved.emit(self._dragged, x, y)

    def mouseReleaseEvent(self, _event: QMouseEvent) -> None:
        if self._dragged is not None:
            self._dragged = None
            self.drag_ended.emit()

    def _output_area(self, output: OutputFormat) -> QRectF:
        return fit_inside(QSizeF(output.width, output.height), QRectF(self.rect()))

    def _to_output(self, point: QPointF, output: OutputFormat) -> QPointF:
        area = self._output_area(output)
        return (point - area.topLeft()) * (output.width / area.width())


def _snap(value: float) -> float:
    if abs(value - 0.5) < CENTER_SNAP:
        return 0.5
    return max(0.0, min(1.0, value))
