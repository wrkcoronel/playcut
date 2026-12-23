from bisect import bisect_right
from dataclasses import replace
from itertools import accumulate

from editor.clip import Clip

MINIMUM_CLIP_SECONDS = 0.05


class Timeline:
    def __init__(self) -> None:
        self.clips: tuple[Clip, ...] = ()
        self._starts: list[float] = [0.0]
        self._history: list[tuple[Clip, ...]] = []

    @property
    def duration(self) -> float:
        return self._starts[-1]

    @property
    def can_undo(self) -> bool:
        return bool(self._history)

    def start_of(self, index: int) -> float:
        return self._starts[index]

    def locate(self, position: float) -> tuple[int, float]:
        last_index = len(self.clips) - 1
        if position >= self.duration:
            return last_index, self.clips[last_index].duration
        index = max(0, bisect_right(self._starts, position) - 1)
        return index, max(0.0, position - self._starts[index])

    def add(self, new_clips: list[Clip]) -> None:
        self._change(self.clips + tuple(new_clips))

    def split_at(self, position: float) -> bool:
        if not self.clips:
            return False
        index, offset = self.locate(position)
        clip = self.clips[index]
        remaining = clip.duration - offset
        if offset < MINIMUM_CLIP_SECONDS or remaining < MINIMUM_CLIP_SECONDS:
            return False
        self._change(self.clips[:index] + clip.split(offset) + self.clips[index + 1 :])
        return True

    def remove(self, index: int) -> None:
        self._change(self.clips[:index] + self.clips[index + 1 :])

    def move(self, index: int, new_index: int) -> bool:
        if not 0 <= new_index < len(self.clips):
            return False
        clips = list(self.clips)
        clips.insert(new_index, clips.pop(index))
        self._change(tuple(clips))
        return True

    def change_sound(self, index: int, remember: bool = True, **sound) -> None:
        clips = list(self.clips)
        clips[index] = replace(clips[index], **sound)
        self._change(tuple(clips), remember)

    def copy_sound_to_all(self, index: int) -> None:
        source = self.clips[index]
        self._change(
            tuple(
                replace(
                    clip,
                    volume=source.volume,
                    muted=source.muted,
                    fade_in=source.fade_in,
                    fade_out=source.fade_out,
                )
                for clip in self.clips
            )
        )

    def undo(self) -> None:
        if self._history:
            self._set_clips(self._history.pop())

    def _change(self, clips: tuple[Clip, ...], remember: bool = True) -> None:
        if remember:
            self._history.append(self.clips)
        self._set_clips(clips)

    def _set_clips(self, clips: tuple[Clip, ...]) -> None:
        self.clips = clips
        durations = (clip.duration for clip in clips)
        self._starts = list(accumulate(durations, initial=0.0))
