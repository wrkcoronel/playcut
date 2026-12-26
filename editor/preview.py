from PySide6.QtCore import QTimer, Signal
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QStackedWidget, QWidget

from editor.audio_mixer import AudioMixer
from editor.native_player import NativePlayerFactory
from editor.source_player import SourcePlayer
from editor.stage import Stage
from editor.still_player import StillPlayer
from editor.timeline import Timeline

TICK_MILLISECONDS = 15
LAST_FRAME_SECONDS = 0.04
CONTIGUOUS_SECONDS = 0.001


class Preview(QStackedWidget):
    position_changed = Signal(float)
    playing_changed = Signal(bool)
    failed = Signal(str)

    def __init__(self, timeline: Timeline, empty_page: QWidget) -> None:
        super().__init__()
        self.position = 0.0
        self.is_playing = False
        self._timeline = timeline
        self._index = 0
        self._factory = NativePlayerFactory(self)
        self._players: dict[str, SourcePlayer | StillPlayer] = {}
        self._active: SourcePlayer | StillPlayer | None = None
        self._mixer = AudioMixer(timeline, self._factory, self)
        self._mixer.failed.connect(self._on_error)
        self._empty_page = empty_page
        self.stage = Stage(timeline, self._active_picture)
        self.addWidget(self._empty_page)
        self.addWidget(self.stage)
        self._timer = QTimer(self)
        self._timer.setInterval(TICK_MILLISECONDS)
        self._timer.timeout.connect(self._tick)

    def load_sources(self) -> None:
        self._mixer.load()
        for clip in self._timeline.clips:
            path = clip.media.path
            if path in self._players:
                continue
            if clip.media.is_image:
                player = StillPlayer(path, self)
            else:
                player = SourcePlayer(path, self._factory, self)
            player.failed.connect(self._on_error)
            player.picture_changed.connect(
                lambda changed=player: self._on_picture_changed(changed)
            )
            self._players[path] = player

    def toggle(self) -> None:
        if not self._timeline.clips:
            return
        if self.is_playing:
            self.pause()
            return
        self._set_playing(True)
        is_at_end = self.position >= self._timeline.duration - LAST_FRAME_SECONDS
        self.seek(0.0 if is_at_end else self.position)

    def pause(self) -> None:
        self._set_playing(False)
        if self._active is not None:
            self._active.pause()

    def seek(self, position: float) -> None:
        if not self._timeline.clips:
            self._clear()
            return
        self.position = max(0.0, min(position, self._timeline.duration))
        index, offset = self._timeline.locate(self.position)
        self._show_clip(index, offset)
        self.show_captions()
        self._mixer.sync(self.position, self.is_playing, has_jumped=True)
        self.position_changed.emit(self.position)

    def show_captions(self) -> None:
        last_visible = max(0.0, self._timeline.duration - LAST_FRAME_SECONDS)
        self.stage.show_position(min(self.position, last_visible))

    def update_volume(self) -> None:
        if self._timeline.clips and self._active is not None:
            index, offset = self._timeline.locate(self.position)
            self._active.set_volume(self._timeline.clips[index].gain_at(offset))
            self._mixer.sync(self.position, self.is_playing, has_jumped=False)

    def _show_clip(self, index: int, offset: float) -> None:
        clip = self._timeline.clips[index]
        player = self._players[clip.media.path]
        if self._active is not None and self._active is not player:
            self._active.pause()
        self._index = index
        self._active = player
        self.setCurrentWidget(self.stage)
        self.stage.update()
        self.update_volume()
        last_visible = max(clip.start, clip.end - LAST_FRAME_SECONDS)
        target = min(clip.start + offset, last_visible)
        player.go_to(target, self.is_playing)

    def _tick(self) -> None:
        if self._active is None or not self._active.is_ready:
            return
        clip = self._timeline.clips[self._index]
        media_position = self._active.position
        if media_position >= clip.end or self._active.has_ended:
            self._go_to_next_clip()
            return
        offset = max(0.0, media_position - clip.start)
        self.position = self._timeline.start_of(self._index) + offset
        self.update_volume()
        self.show_captions()
        self.position_changed.emit(self.position)

    def _go_to_next_clip(self) -> None:
        next_index = self._index + 1
        if next_index >= len(self._timeline.clips):
            self._set_playing(False)
            self.seek(self._timeline.duration)
            return
        self.position = self._timeline.start_of(next_index)
        if self._continues_in(next_index):
            self._index = next_index
        else:
            self._show_clip(next_index, 0.0)

    def _continues_in(self, next_index: int) -> bool:
        current = self._timeline.clips[self._index]
        following = self._timeline.clips[next_index]
        if current.media.path != following.media.path or self._active.has_ended:
            return False
        return abs(following.start - current.end) < CONTIGUOUS_SECONDS

    def _active_picture(self) -> QImage | None:
        return self._active.picture() if self._active is not None else None

    def _on_picture_changed(self, player: SourcePlayer | StillPlayer) -> None:
        if player is self._active:
            self.stage.update()

    def _on_error(self, message: str) -> None:
        self.pause()
        self.failed.emit(message)

    def _set_playing(self, is_playing: bool) -> None:
        self.is_playing = is_playing
        if is_playing:
            self._timer.start()
        else:
            self._timer.stop()
            self._mixer.sync(self.position, is_playing, has_jumped=False)
        self.playing_changed.emit(is_playing)

    def _clear(self) -> None:
        self.pause()
        self._active = None
        self.setCurrentWidget(self._empty_page)
        self.position = 0.0
        self.position_changed.emit(0.0)
