from PySide6.QtCore import QElapsedTimer, QObject, Signal
from PySide6.QtGui import QImage

from editor.drawing import read_image


class StillPlayer(QObject):
    """Toca uma imagem parada com a mesma interface do SourcePlayer."""

    failed = Signal(str)
    picture_changed = Signal()

    def __init__(self, path: str, parent: QObject) -> None:
        super().__init__(parent)
        self.is_ready = True
        self.has_ended = False
        self._picture = read_image(path)
        self._start = 0.0
        self._clock = QElapsedTimer()

    @property
    def position(self) -> float:
        if not self._clock.isValid():
            return self._start
        return self._start + self._clock.elapsed() / 1000

    def picture(self) -> QImage | None:
        return None if self._picture.isNull() else self._picture

    def go_to(self, position: float, should_play: bool) -> None:
        self._start = position
        if should_play:
            self._clock.start()
        else:
            self._clock.invalidate()
        self.picture_changed.emit()

    def pause(self) -> None:
        self._start = self.position
        self._clock.invalidate()

    def set_volume(self, _volume: float) -> None:
        pass
