from dataclasses import dataclass, replace

from editor.clip import Clip


@dataclass(frozen=True)
class AudioItem:
    """Áudio que toca junto com o vídeo a partir de um ponto da linha do tempo."""

    clip: Clip
    start: float

    @property
    def duration(self) -> float:
        return self.clip.duration

    @property
    def end(self) -> float:
        return self.start + self.duration

    def heard_until(self, limit: float) -> "AudioItem":
        """O áudio para no fim do vídeo, e o fim suave vale para esse ponto."""
        if self.end <= limit:
            return self
        clip = self.clip
        return replace(self, clip=replace(clip, end=clip.start + limit - self.start))
