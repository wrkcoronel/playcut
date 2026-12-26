from dataclasses import dataclass, replace

FADE_SECONDS = 1.0


@dataclass(frozen=True)
class Media:
    path: str
    duration: float
    width: int
    height: int
    frame_rate: float
    has_audio: bool
    is_image: bool = False
    is_audio: bool = False


@dataclass(frozen=True)
class Clip:
    media: Media
    start: float
    end: float
    volume: float = 1.0
    muted: bool = False
    fade_in: bool = False
    fade_out: bool = False

    @property
    def duration(self) -> float:
        return self.end - self.start

    @property
    def fade_duration(self) -> float:
        return min(FADE_SECONDS, self.duration / 2)

    def split(self, offset: float) -> tuple["Clip", "Clip"]:
        cut_point = self.start + offset
        left = replace(self, end=cut_point, fade_out=False)
        right = replace(self, start=cut_point, fade_in=False)
        return left, right

    def gain_at(self, offset: float) -> float:
        if self.muted:
            return 0.0
        gain = self.volume
        if self.fade_in:
            gain *= _fade_progress(offset, self.fade_duration)
        if self.fade_out:
            gain *= _fade_progress(self.duration - offset, self.fade_duration)
        return gain


def _fade_progress(elapsed: float, fade_duration: float) -> float:
    if fade_duration <= 0:
        return 1.0
    return max(0.0, min(1.0, elapsed / fade_duration))
