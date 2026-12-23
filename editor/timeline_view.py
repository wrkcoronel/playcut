import math
import os
from itertools import cycle

from PySide6.QtCore import QLineF, QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import QWidget

from editor.clip import Clip
from editor.media_art import THUMBNAIL_HEIGHT, THUMBNAIL_WIDTH, MediaArt
from editor.style import BLACK, BLOCK, DISABLED, MUTED, PLAYHEAD, WAVE, WHITE
from editor.timeline import Timeline

CLIP_COLORS = ("#006a6a", "#6a6a00", "#6a006a", "#00408a", "#8a2a00")
RULER_HEIGHT = 24
NAME_HEIGHT = 18
SOUND_HEIGHT = 48
CLIP_HEIGHT = NAME_HEIGHT + THUMBNAIL_HEIGHT + SOUND_HEIGHT
VIEW_HEIGHT = RULER_HEIGHT + CLIP_HEIGHT
RULER_STEPS = (0.1, 0.25, 0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 1800, 3600)
MINIMUM_TICK_PIXELS = 90
SMALL_TICKS = 5
WAVE_STEP_PIXELS = 1
PLAYHEAD_MARGIN = 9


class TimelineView(QWidget):
    seek_requested = Signal(float)

    def __init__(self, timeline: Timeline, art: MediaArt) -> None:
        super().__init__()
        self.setObjectName("timeline")
        self._timeline = timeline
        self._art = art
        self._position = 0.0
        self._selected = 0
        self.setMinimumHeight(VIEW_HEIGHT)
        art.changed.connect(self.update)

    @property
    def playhead_x(self) -> int:
        return round(self._to_x(self._position))

    def show_position(self, position: float) -> None:
        self._update_playhead_area()
        self._position = position
        self._update_playhead_area()

    def show_state(self, position: float, selected: int) -> None:
        self._position = position
        self._selected = selected
        self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        self._request_seek(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        self._request_seek(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        if not self._timeline.clips:
            self._draw_empty_track(painter)
            return
        visible = event.rect()
        self._draw_ruler(painter, visible)
        paths = dict.fromkeys(clip.media.path for clip in self._timeline.clips)
        colors = dict(zip(paths, cycle(CLIP_COLORS)))
        for index, clip in enumerate(self._timeline.clips):
            area = self._clip_area(index)
            if area.right() >= visible.left() and area.left() <= visible.right():
                color = QColor(colors[clip.media.path])
                self._draw_clip(painter, index, clip, area, color, visible)
        self._draw_playhead(painter)

    def _clip_area(self, index: int) -> QRectF:
        left = self._to_x(self._timeline.start_of(index))
        right = self._to_x(self._timeline.start_of(index + 1))
        width = max(1, round(right) - round(left) - 1)
        return QRectF(round(left), RULER_HEIGHT, width, CLIP_HEIGHT)

    def _draw_empty_track(self, painter: QPainter) -> None:
        area = QRectF(0, RULER_HEIGHT, self.width(), CLIP_HEIGHT)
        painter.fillRect(area, QColor("#0d0d0d"))
        painter.setPen(QColor(MUTED))
        message = "Linha do tempo vazia"
        painter.drawText(area, Qt.AlignmentFlag.AlignCenter, message)

    def _draw_ruler(self, painter: QPainter, visible: QRect) -> None:
        pixels_per_second = self.width() / self._timeline.duration
        step = _ruler_step(pixels_per_second)
        first = max(0, math.floor((visible.left() - 60) / pixels_per_second / step))
        last = math.ceil(visible.right() / pixels_per_second / step)
        for number in range(first, last + 1):
            seconds = number * step
            x = seconds * pixels_per_second
            painter.setPen(QColor(DISABLED))
            painter.drawLine(QLineF(x, 8, x, RULER_HEIGHT - 3))
            for tick in range(1, SMALL_TICKS):
                tick_x = x + tick * step * pixels_per_second / SMALL_TICKS
                painter.drawLine(QLineF(tick_x, 17, tick_x, RULER_HEIGHT - 3))
            painter.setPen(QColor(MUTED))
            painter.drawText(QPointF(x + 4, 15), _ruler_text(seconds, step))

    def _draw_clip(
        self,
        painter: QPainter,
        index: int,
        clip: Clip,
        area: QRectF,
        color: QColor,
        visible: QRect,
    ) -> None:
        painter.save()
        painter.setClipRect(area, Qt.ClipOperation.IntersectClip)
        painter.fillRect(area, QColor(BLOCK))
        self._draw_thumbnails(painter, clip, area, visible)
        self._draw_sound(painter, clip, area, visible)
        self._draw_name(painter, index, clip, area, color)
        painter.restore()

    def _draw_thumbnails(
        self, painter: QPainter, clip: Clip, area: QRectF, visible: QRect
    ) -> None:
        hidden_pixels = max(0.0, visible.left() - area.left())
        column = int(hidden_pixels // THUMBNAIL_WIDTH)
        limit = min(area.right(), visible.right() + 1)
        while area.left() + column * THUMBNAIL_WIDTH < limit:
            left = area.left() + column * THUMBNAIL_WIDTH
            middle = min(left + THUMBNAIL_WIDTH / 2, area.right())
            offset = (middle - area.left()) / area.width() * clip.duration
            image = self._art.thumbnail_at(clip.media, clip.start + offset)
            if image is not None:
                painter.drawImage(QPointF(left, area.top() + NAME_HEIGHT), image)
            column += 1

    def _draw_sound(
        self, painter: QPainter, clip: Clip, area: QRectF, visible: QRect
    ) -> None:
        top = area.top() + NAME_HEIGHT + THUMBNAIL_HEIGHT
        painter.fillRect(
            QRectF(area.left(), top, area.width(), SOUND_HEIGHT), QColor("#0d0d0d")
        )
        if not clip.media.has_audio:
            return
        center = top + SOUND_HEIGHT / 2
        first = max(int(area.left()), visible.left())
        last = min(int(area.right()), visible.right() + 1)
        lines = []
        for x in range(first, last, WAVE_STEP_PIXELS):
            offset = (x - area.left()) / area.width() * clip.duration
            level = self._art.level_at(clip.media, clip.start + offset)
            loudness = min(1.0, math.sqrt(level) * clip.gain_at(offset))
            half_height = round(loudness * (SOUND_HEIGHT / 2 - 3))
            lines.append(QLineF(x, center - half_height, x, center + half_height))
        painter.setPen(QColor(WAVE))
        painter.drawLines(lines)

    def _draw_name(
        self, painter: QPainter, index: int, clip: Clip, area: QRectF, color: QColor
    ) -> None:
        is_selected = index == self._selected
        strip = QRectF(area.left(), area.top(), area.width(), NAME_HEIGHT)
        painter.fillRect(strip, QColor(WHITE) if is_selected else color)
        name = os.path.splitext(os.path.basename(clip.media.path))[0]
        text = f"{index + 1} {name}  {clip.duration:.1f} s{sound_note(clip)}"
        text_area = strip.adjusted(5, 0, -3, 0)
        text = painter.fontMetrics().elidedText(
            text, Qt.TextElideMode.ElideRight, max(0, int(text_area.width()))
        )
        painter.setPen(QColor(BLACK if is_selected else WHITE))
        painter.drawText(text_area, Qt.AlignmentFlag.AlignVCenter, text)

    def _draw_playhead(self, painter: QPainter) -> None:
        x = min(max(self.playhead_x, 1), self.width() - 1)
        painter.fillRect(QRect(x - 1, 0, 2, self.height()), QColor(PLAYHEAD))
        painter.fillRect(QRect(x - 5, 0, 10, 7), QColor(PLAYHEAD))

    def _update_playhead_area(self) -> None:
        left = self.playhead_x - PLAYHEAD_MARGIN
        self.update(QRect(left, 0, 2 * PLAYHEAD_MARGIN, self.height()))

    def _to_x(self, position: float) -> float:
        if self._timeline.duration <= 0:
            return 0.0
        return position / self._timeline.duration * self.width()

    def _request_seek(self, event: QMouseEvent) -> None:
        is_left_button = event.buttons() & Qt.MouseButton.LeftButton
        if self._timeline.clips and is_left_button:
            fraction = event.position().x() / self.width()
            self.seek_requested.emit(fraction * self._timeline.duration)


def sound_note(clip: Clip) -> str:
    if not clip.media.has_audio:
        return "  sem áudio"
    if clip.muted:
        return "  mudo"
    percent = round(clip.volume * 100)
    return "" if percent == 100 else f"  som {percent}%"


def _ruler_step(pixels_per_second: float) -> float:
    for step in RULER_STEPS:
        if step * pixels_per_second >= MINIMUM_TICK_PIXELS:
            return step
    return RULER_STEPS[-1]


def _ruler_text(seconds: float, step: float) -> str:
    minutes, rest = divmod(seconds, 60)
    if step >= 1:
        return f"{int(minutes)}:{int(rest):02d}"
    return f"{int(minutes)}:{rest:05.2f}"
