from PySide6.QtCore import QObject
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtQml import QQmlComponent, QQmlEngine

NATIVE_PLAYER = b"""
import QtMultimedia
MediaPlayer { audioOutput: AudioOutput {} }
"""


class NativePlayerFactory(QObject):
    def __init__(self, parent: QObject) -> None:
        super().__init__(parent)
        self._engine = QQmlEngine(self)
        self._component = QQmlComponent(self._engine, self)
        self._component.setData(NATIVE_PLAYER, "")

    def create(self) -> tuple[QMediaPlayer, QAudioOutput]:
        player = self._component.create()
        if player is None:
            raise RuntimeError(self._component.errorString())
        player.setParent(self)
        return player, player.audioOutput()
