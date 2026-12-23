from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget

from editor.native_player import NativePlayerFactory

READY_STATUSES = (
    QMediaPlayer.MediaStatus.LoadedMedia,
    QMediaPlayer.MediaStatus.BufferedMedia,
)


class SourcePlayer(QObject):
    failed = Signal(str)

    def __init__(
        self, path: str, factory: NativePlayerFactory, parent: QObject
    ) -> None:
        super().__init__(parent)
        self.video = QVideoWidget()
        self.is_ready = False
        self._should_play = False
        self._target_milliseconds = 0
        self._player, self._audio = factory.create()
        self._player.setVideoOutput(self.video)
        self._player.mediaStatusChanged.connect(self._on_status_changed)
        self._player.errorOccurred.connect(self._on_error)
        self._player.setSource(QUrl.fromLocalFile(path))

    @property
    def position(self) -> float:
        return self._player.position() / 1000

    @property
    def has_ended(self) -> bool:
        return self._player.mediaStatus() == QMediaPlayer.MediaStatus.EndOfMedia

    def go_to(self, position: float, should_play: bool) -> None:
        self._target_milliseconds = round(position * 1000)
        self._should_play = should_play
        if self.is_ready:
            self._apply_target()

    def pause(self) -> None:
        self._should_play = False
        if self.is_ready:
            self._player.pause()

    def set_volume(self, volume: float) -> None:
        self._audio.setVolume(min(1.0, volume))

    def _apply_target(self) -> None:
        if self._should_play:
            self._player.play()
        else:
            self._player.pause()
        self._player.setPosition(self._target_milliseconds)

    def _on_status_changed(self, status: QMediaPlayer.MediaStatus) -> None:
        if not self.is_ready and status in READY_STATUSES:
            self.is_ready = True
            self._apply_target()

    def _on_error(self, _error: QMediaPlayer.Error, message: str) -> None:
        self.failed.emit(message)
