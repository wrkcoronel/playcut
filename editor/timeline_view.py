import math
import os
from dataclasses import dataclass
from itertools import cycle

from PySide6.QtCore import QLineF, QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import QWidget

from editor.audio_item import AudioItem
from editor.caption import Caption
from editor.clip import Clip
from editor.language import format_decimal, localize_number, translate
from editor.media_art import THUMBNAIL_HEIGHT, THUMBNAIL_WIDTH, MediaArt
from editor.theme import active_theme
from editor.timeline import MINIMUM_CAPTION_SECONDS, Timeline

RULER_HEIGHT = 24
NAME_HEIGHT = 18
SOUND_HEIGHT = 48
CLIP_HEIGHT = NAME_HEIGHT + THUMBNAIL_HEIGHT + SOUND_HEIGHT
CAPTION_HEIGHT = 22
AUDIO_WAVE_HEIGHT = 24
AUDIO_HEIGHT = NAME_HEIGHT + AUDIO_WAVE_HEIGHT + 2
BAR_EDGE_PIXELS = 6
MINIMUM_BAR_PIXELS = 8
CAPTION = "texto"
AUDIO = "áudio"
RULER_STEPS = (0.1, 0.25, 0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 1800, 3600)
MINIMUM_TICK_PIXELS = 90
SMALL_TICKS = 5
WAVE_STEP_PIXELS = 1
PLAYHEAD_MARGIN = 9


@dataclass(frozen=True)
class Bar:
    kind: str
    index: int
    area: QRectF


@dataclass(frozen=True)
class BarDrag:
    kind: str
    index: int
    edge: str
    grabbed_x: float
    start: float
    duration: float


class TimelineView(QWidget):
    seek_requested = Signal(float)
    clip_pressed = Signal()
    caption_pressed = Signal(int)
    caption_timed = Signal(int, float, float)
    audio_pressed = Signal(int)
    audio_timed = Signal(int, str, float, float)
    drag_ended = Signal()

    def __init__(self, timeline: Timeline, art: MediaArt) -> None:
        super().__init__()
        self.setObjectName("timeline")
        self._timeline = timeline
        self._art = art
        self._position = 0.0
        self._selected = 0
        self._selected_caption: int | None = None
        self._selected_audio: int | None = None
        self._drag: BarDrag | None = None
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        art.changed.connect(self.update)

    @property
    def playhead_x(self) -> int:
        return round(self._to_x(self._position))

    @property
    def content_height(self) -> int:
        return self._audios_top + AUDIO_HEIGHT * _lane_count(self._timeline.audios)

    @property
    def _clips_top(self) -> int:
        return RULER_HEIGHT + CAPTION_HEIGHT * _lane_count(self._timeline.captions)

    @property
    def _audios_top(self) -> int:
        return self._clips_top + CLIP_HEIGHT + 2

    def show_position(self, position: float) -> None:
        self._update_playhead_area()
        self._position = position
        self._update_playhead_area()

    def show_state(
        self,
        position: float,
        selected: int,
        selected_caption: int | None,
        selected_audio: int | None,
    ) -> None:
        self._selected_caption = selected_caption
        self._selected_audio = selected_audio
        self._position = position
        self._selected = selected
        self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        bar = self._bar_at(event.position())
        if bar is not None:
            self._start_drag(bar, event.position().x())
            pressed = self.audio_pressed if bar.kind == AUDIO else self.caption_pressed
            pressed.emit(bar.index)
            return
        if event.position().y() >= RULER_HEIGHT:
            self.clip_pressed.emit()
        self._request_seek(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag is not None:
            self._move_bar(event.position().x())
        elif event.buttons():
            self._request_seek(event)
        else:
            self._show_cursor(event.position())

    def mouseReleaseEvent(self, _event: QMouseEvent) -> None:
        if self._drag is not None:
            self._drag = None
            self.drag_ended.emit()

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        if not self._timeline.clips:
            self._draw_empty_track(painter)
            return
        visible = event.rect()
        self._draw_ruler(painter, visible)
        paths = dict.fromkeys(clip.media.path for clip in self._timeline.clips)
        colors = dict(zip(paths, cycle(active_theme().clip_colors)))
        for index, clip in enumerate(self._timeline.clips):
            area = self._clip_area(index)
            if area.right() >= visible.left() and area.left() <= visible.right():
                color = QColor(colors[clip.media.path])
                self._draw_clip(painter, index, clip, area, color, visible)
        for bar in self._bars():
            if bar.kind == CAPTION:
                self._draw_caption(painter, bar.index, bar.area)
            else:
                self._draw_audio(painter, bar.index, bar.area, visible)
        self._draw_playhead(painter)

    def _bars(self) -> list[Bar]:
        captions, audios = self._timeline.captions, self._timeline.audios
        return self._place_bars(
            CAPTION, captions, RULER_HEIGHT, CAPTION_HEIGHT
        ) + self._place_bars(AUDIO, audios, self._audios_top, AUDIO_HEIGHT)

    def _place_bars(
        self,
        kind: str,
        items: tuple[Caption | AudioItem, ...],
        top: int,
        height: int,
    ) -> list[Bar]:
        bars = []
        for index, (item, lane) in enumerate(zip(items, _lanes(items))):
            left = self._to_x(item.start)
            right = self._to_x(min(item.end, self._timeline.duration))
            width = max(MINIMUM_BAR_PIXELS, right - left - 1)
            area = QRectF(left, top + lane * height, width, height - 2)
            bars.append(Bar(kind, index, area))
        return bars

    def _bar_at(self, point: QPointF) -> Bar | None:
        bars = reversed(self._bars())
        return next((bar for bar in bars if bar.area.contains(point)), None)

    def _start_drag(self, bar: Bar, x: float) -> None:
        is_audio = bar.kind == AUDIO
        items = self._timeline.audios if is_audio else self._timeline.captions
        item = items[bar.index]
        edge = _edge_at(bar.area, x)
        duration = item.duration
        if edge == "right":
            duration = min(duration, self._timeline.duration - item.start)
        self._drag = BarDrag(bar.kind, bar.index, edge, x, item.start, duration)

    def _move_bar(self, x: float) -> None:
        drag = self._drag
        total = self._timeline.duration
        change = (x - drag.grabbed_x) / self.width() * total
        if drag.kind == AUDIO:
            duration = min(drag.duration + change, total - drag.start)
            start = drag.start + change
            self.audio_timed.emit(drag.index, drag.edge, start, duration)
            return
        start, duration = drag.start, drag.duration
        end = start + duration
        if drag.edge == "left":
            start = max(0.0, min(start + change, end - MINIMUM_CAPTION_SECONDS))
            duration = end - start
        elif drag.edge == "right":
            longest = max(MINIMUM_CAPTION_SECONDS, total - start)
            duration = max(MINIMUM_CAPTION_SECONDS, min(duration + change, longest))
        else:
            start = max(0.0, min(start + change, max(0.0, total - duration)))
        self.caption_timed.emit(drag.index, start, duration)

    def _show_cursor(self, point: QPointF) -> None:
        bar = self._bar_at(point)
        is_on_edge = bar is not None and _edge_at(bar.area, point.x())
        shape = Qt.CursorShape
        self.setCursor(shape.SizeHorCursor if is_on_edge else shape.ArrowCursor)

    def _draw_audio(
        self, painter: QPainter, index: int, area: QRectF, visible: QRect
    ) -> None:
        theme = active_theme()
        item = self._timeline.audios[index]
        is_selected = index == self._selected_audio
        strip = QRectF(area.left(), area.top(), area.width(), NAME_HEIGHT)
        color = theme.selected if is_selected else theme.hover
        painter.fillRect(strip, QColor(color))
        name = os.path.splitext(os.path.basename(item.clip.media.path))[0]
        duration = format_decimal(item.duration)
        text = f"{name}  {duration} s{sound_note(item.clip)}"
        text_color = theme.selected_text if is_selected else theme.text
        self._draw_bar_text(painter, strip, text, text_color)
        wave = QRectF(area.left(), strip.bottom(), area.width(), AUDIO_WAVE_HEIGHT)
        heard = item.heard_until(self._timeline.duration)
        self._draw_wave(painter, heard.clip, wave, visible)

    def _draw_bar_text(
        self, painter: QPainter, area: QRectF, text: str, color: str
    ) -> None:
        text_area = area.adjusted(5, 0, -3, 0)
        text = painter.fontMetrics().elidedText(
            text, Qt.TextElideMode.ElideRight, max(0, int(text_area.width()))
        )
        painter.setPen(QColor(color))
        painter.drawText(text_area, Qt.AlignmentFlag.AlignVCenter, text)

    def _draw_caption(self, painter: QPainter, index: int, area: QRectF) -> None:
        theme = active_theme()
        is_selected = index == self._selected_caption
        painter.fillRect(area, QColor(theme.selected if is_selected else theme.hover))
        caption = self._timeline.captions[index]
        words = " ".join(caption.text.split())
        text = f"T  {words}  {format_decimal(caption.duration)} s"
        text_color = theme.selected_text if is_selected else theme.text
        self._draw_bar_text(painter, area, text, text_color)

    def _clip_area(self, index: int) -> QRectF:
        left = self._to_x(self._timeline.start_of(index))
        right = self._to_x(self._timeline.start_of(index + 1))
        width = max(1, round(right) - round(left) - 1)
        return QRectF(round(left), self._clips_top, width, CLIP_HEIGHT)

    def _draw_empty_track(self, painter: QPainter) -> None:
        area = QRectF(0, RULER_HEIGHT, self.width(), CLIP_HEIGHT)
        painter.fillRect(area, QColor(active_theme().track))
        painter.setPen(QColor(active_theme().muted))
        message = translate("Linha do tempo vazia")
        painter.drawText(area, Qt.AlignmentFlag.AlignCenter, message)

    def _draw_ruler(self, painter: QPainter, visible: QRect) -> None:
        pixels_per_second = self.width() / self._timeline.duration
        step = _ruler_step(pixels_per_second)
        first = max(0, math.floor((visible.left() - 60) / pixels_per_second / step))
        last = math.ceil(visible.right() / pixels_per_second / step)
        for number in range(first, last + 1):
            seconds = number * step
            x = seconds * pixels_per_second
            painter.setPen(QColor(active_theme().disabled))
            painter.drawLine(QLineF(x, 8, x, RULER_HEIGHT - 3))
            for tick in range(1, SMALL_TICKS):
                tick_x = x + tick * step * pixels_per_second / SMALL_TICKS
                painter.drawLine(QLineF(tick_x, 17, tick_x, RULER_HEIGHT - 3))
            painter.setPen(QColor(active_theme().muted))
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
        painter.fillRect(area, QColor(active_theme().block))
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
        track = QRectF(area.left(), top, area.width(), SOUND_HEIGHT)
        self._draw_wave(painter, clip, track, visible)

    def _draw_wave(
        self, painter: QPainter, clip: Clip, track: QRectF, visible: QRect
    ) -> None:
        painter.fillRect(track, QColor(active_theme().track))
        if not clip.media.has_audio:
            return
        center = track.center().y()
        first = max(int(track.left()), visible.left())
        last = min(int(track.right()), visible.right() + 1)
        lines = []
        for x in range(first, last, WAVE_STEP_PIXELS):
            offset = (x - track.left()) / track.width() * clip.duration
            level = self._art.level_at(clip.media, clip.start + offset)
            loudness = min(1.0, math.sqrt(level) * clip.gain_at(offset))
            half_height = round(loudness * (track.height() / 2 - 3))
            lines.append(QLineF(x, center - half_height, x, center + half_height))
        painter.setPen(QColor(active_theme().wave))
        painter.drawLines(lines)

    def _draw_name(
        self, painter: QPainter, index: int, clip: Clip, area: QRectF, color: QColor
    ) -> None:
        theme = active_theme()
        is_selected = index == self._selected
        strip = QRectF(area.left(), area.top(), area.width(), NAME_HEIGHT)
        painter.fillRect(strip, QColor(theme.selected) if is_selected else color)
        name = os.path.splitext(os.path.basename(clip.media.path))[0]
        duration = format_decimal(clip.duration)
        text = f"{index + 1} {name}  {duration} s{sound_note(clip)}"
        text_color = theme.selected_text if is_selected else theme.clip_text
        self._draw_bar_text(painter, strip, text, text_color)

    def _draw_playhead(self, painter: QPainter) -> None:
        x = min(max(self.playhead_x, 1), self.width() - 1)
        color = QColor(active_theme().playhead)
        painter.fillRect(QRect(x - 1, 0, 2, self.height()), color)
        painter.fillRect(QRect(x - 5, 0, 10, 7), color)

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


def _lanes(items: tuple[Caption | AudioItem, ...]) -> list[int]:
    """Dá uma linha a cada item, para os que aparecem juntos não se cobrirem."""
    lanes = [0] * len(items)
    lane_ends: list[float] = []
    for index in sorted(range(len(items)), key=lambda one: items[one].start):
        item = items[index]
        free = (n for n, end in enumerate(lane_ends) if end <= item.start)
        lane = next(free, len(lane_ends))
        if lane == len(lane_ends):
            lane_ends.append(0.0)
        lane_ends[lane] = item.end
        lanes[index] = lane
    return lanes


def _lane_count(items: tuple[Caption | AudioItem, ...]) -> int:
    return max(_lanes(items), default=-1) + 1


def _edge_at(area: QRectF, x: float) -> str:
    if area.width() < 4 * BAR_EDGE_PIXELS:
        return ""
    if x < area.left() + BAR_EDGE_PIXELS:
        return "left"
    return "right" if x > area.right() - BAR_EDGE_PIXELS else ""


def sound_note(clip: Clip) -> str:
    if clip.media.is_image:
        return f"  {translate('imagem')}"
    if not clip.media.has_audio:
        return f"  {translate('sem áudio')}"
    if clip.muted:
        return f"  {translate('mudo')}"
    percent = round(clip.volume * 100)
    return "" if percent == 100 else f"  {translate('som')} {percent}%"


def _ruler_step(pixels_per_second: float) -> float:
    for step in RULER_STEPS:
        if step * pixels_per_second >= MINIMUM_TICK_PIXELS:
            return step
    return RULER_STEPS[-1]


def _ruler_text(seconds: float, step: float) -> str:
    minutes, rest = divmod(seconds, 60)
    if step >= 1:
        return f"{int(minutes)}:{int(rest):02d}"
    return localize_number(f"{int(minutes)}:{rest:05.2f}")
