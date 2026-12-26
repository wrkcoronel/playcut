from collections import Counter

from PySide6.QtCore import QElapsedTimer, QObject, Signal

from editor.native_player import NativePlayerFactory
from editor.source_player import SourcePlayer
from editor.timeline import Timeline

MAXIMUM_DRIFT_SECONDS = 0.2
CORRECTION_INTERVAL_MILLISECONDS = 1000

PlayerKey = tuple[str, int]


class AudioMixer(QObject):
    """Toca na prévia todos os áudios que caem na posição atual."""

    failed = Signal(str)

    def __init__(
        self, timeline: Timeline, factory: NativePlayerFactory, parent: QObject
    ) -> None:
        super().__init__(parent)
        self._timeline = timeline
        self._factory = factory
        self._players: dict[PlayerKey, SourcePlayer] = {}
        self._running: dict[PlayerKey, QElapsedTimer] = {}

    def load(self) -> None:
        for key in self._keys():
            if key not in self._players:
                player = SourcePlayer(key[0], self._factory, self)
                player.failed.connect(self.failed)
                self._players[key] = player

    def sync(self, position: float, is_playing: bool, has_jumped: bool) -> None:
        heard = set()
        for key, whole_item in zip(self._keys(), self._timeline.audios):
            item = whole_item.heard_until(self._timeline.duration)
            if not is_playing or not item.start <= position < item.end:
                continue
            heard.add(key)
            offset = position - item.start
            target = item.clip.start + offset
            self._players[key].set_volume(item.clip.gain_at(offset))
            if has_jumped or self._needs_start(key, target):
                self._players[key].go_to(target, True)
                self._running[key] = QElapsedTimer()
                self._running[key].start()
        for key in set(self._running) - heard:
            self._players[key].pause()
            del self._running[key]

    def _needs_start(self, key: PlayerKey, target: float) -> bool:
        if key not in self._running:
            return True
        if self._running[key].elapsed() < CORRECTION_INTERVAL_MILLISECONDS:
            return False
        player = self._players[key]
        drift = abs(player.position - target)
        return player.is_ready and drift > MAXIMUM_DRIFT_SECONDS

    def _keys(self) -> list[PlayerKey]:
        """O mesmo arquivo pode tocar mais de uma vez, então conta as repetições."""
        seen: Counter[str] = Counter()
        keys = []
        for item in self._timeline.audios:
            path = item.clip.media.path
            keys.append((path, seen[path]))
            seen[path] += 1
        return keys
