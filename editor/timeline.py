from bisect import bisect_right
from dataclasses import replace
from itertools import accumulate

from editor.audio_item import AudioItem
from editor.caption import Caption
from editor.clip import Clip

MINIMUM_CLIP_SECONDS = 0.05
MINIMUM_CAPTION_SECONDS = 0.1
MINIMUM_AUDIO_SECONDS = 0.1
NEW_CAPTION_SECONDS = 3.0

State = tuple[tuple[Clip, ...], tuple[Caption, ...], tuple[AudioItem, ...]]


class Timeline:
    def __init__(self) -> None:
        self.clips: tuple[Clip, ...] = ()
        self.captions: tuple[Caption, ...] = ()
        self.audios: tuple[AudioItem, ...] = ()
        self._starts: list[float] = [0.0]
        self._history: list[State] = []
        self._last_group = ""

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
        kept = [number for number in range(len(self.clips)) if number != index]
        self._rearrange(tuple(self.clips[number] for number in kept), kept)

    def move(self, index: int, new_index: int) -> bool:
        if not 0 <= new_index < len(self.clips):
            return False
        order = list(range(len(self.clips)))
        order.insert(new_index, order.pop(index))
        self._rearrange(tuple(self.clips[number] for number in order), order)
        return True

    def change_image_duration(self, index: int, seconds: float) -> None:
        self._change_image_durations({index}, seconds)

    def copy_image_duration_to_all(self, index: int) -> None:
        images = {
            number for number, clip in enumerate(self.clips) if clip.media.is_image
        }
        self._change_image_durations(images, self.clips[index].duration)

    def add_caption(self, text: str, position: float) -> int:
        duration = min(NEW_CAPTION_SECONDS, self.duration)
        start = max(0.0, min(position, self.duration - duration))
        self._remember()
        self.captions += (Caption(text, start, duration),)
        return len(self.captions) - 1

    def change_caption(self, index: int, group: str = "", **fields) -> None:
        """Mudanças seguidas com o mesmo grupo viram um passo só no desfazer."""
        full_group = f"{index} {group}" if group else ""
        self._remember(full_group)
        captions = list(self.captions)
        captions[index] = self._limited(replace(captions[index], **fields))
        self.captions = tuple(captions)

    def end_group(self) -> None:
        self._last_group = ""

    def remove_caption(self, index: int) -> None:
        self._remember()
        self.captions = self.captions[:index] + self.captions[index + 1 :]

    def change_sound(self, index: int, remember: bool = True, **sound) -> None:
        clips = list(self.clips)
        clips[index] = replace(clips[index], **sound)
        self._change(tuple(clips), remember)

    def add_audio(self, clip: Clip, position: float) -> int:
        self._remember()
        self.audios += (AudioItem(clip, self._limited_start(position)),)
        return len(self.audios) - 1

    def move_audio(self, index: int, start: float, group: str = "") -> None:
        item = self.audios[index]
        moved = replace(item, start=self._limited_start(start))
        self._replace_audio(index, moved, group)

    def trim_audio_start(self, index: int, start: float, group: str = "") -> None:
        """Corta o começo do áudio sem tirar o resto do lugar."""
        item = self.audios[index]
        clip = item.clip
        earliest = max(0.0, item.start - clip.start)
        new_start = max(earliest, min(start, item.end - MINIMUM_AUDIO_SECONDS))
        cut = clip.start + new_start - item.start
        trimmed = AudioItem(replace(clip, start=max(0.0, cut)), new_start)
        self._replace_audio(index, trimmed, group)

    def change_audio_duration(
        self, index: int, seconds: float, group: str = ""
    ) -> None:
        item = self.audios[index]
        clip = item.clip
        end = clip.start + max(MINIMUM_AUDIO_SECONDS, seconds)
        trimmed = replace(clip, end=min(end, clip.media.duration))
        self._replace_audio(index, replace(item, clip=trimmed), group)

    def change_audio_sound(self, index: int, group: str = "", **sound) -> None:
        item = self.audios[index]
        changed = replace(item, clip=replace(item.clip, **sound))
        self._replace_audio(index, changed, group)

    def remove_audio(self, index: int) -> None:
        self._remember()
        self.audios = self.audios[:index] + self.audios[index + 1 :]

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
            clips, self.captions, self.audios = self._history.pop()
            self._set_clips(clips)
            self._last_group = ""

    def _change_image_durations(self, indexes: set[int], seconds: float) -> None:
        duration = max(MINIMUM_CLIP_SECONDS, seconds)
        clips = tuple(
            replace(clip, start=0.0, end=duration) if index in indexes else clip
            for index, clip in enumerate(self.clips)
        )
        self._rearrange(clips, list(range(len(clips))))

    def _rearrange(self, clips: tuple[Clip, ...], sources: list[int]) -> None:
        """Troca os trechos levando cada texto junto do trecho em que ele começa."""
        places = [self.locate(caption.start) for caption in self.captions]
        self._change(clips)
        if not clips:
            self.captions = ()
            self.audios = ()
            return
        moved = []
        for caption, (old_index, offset) in zip(self.captions, places):
            if old_index in sources:
                index = sources.index(old_index)
                start = self._starts[index] + min(offset, clips[index].duration)
            else:
                start = self._starts[old_index]
            moved.append(self._limited(replace(caption, start=start)))
        self.captions = tuple(moved)
        self.audios = tuple(
            replace(item, start=self._limited_start(item.start))
            for item in self.audios
        )

    def _replace_audio(self, index: int, item: AudioItem, group: str) -> None:
        self._remember(f"áudio {index} {group}" if group else "")
        self.audios = self.audios[:index] + (item,) + self.audios[index + 1 :]

    def _limited_start(self, start: float) -> float:
        return max(0.0, min(start, self.duration - MINIMUM_AUDIO_SECONDS))

    def _limited(self, caption: Caption) -> Caption:
        duration = max(MINIMUM_CAPTION_SECONDS, caption.duration)
        start = max(0.0, caption.start)
        if start > self.duration - MINIMUM_CAPTION_SECONDS:
            start = max(0.0, self.duration - duration)
        return replace(caption, start=start, duration=duration)

    def _remember(self, group: str = "") -> None:
        if not group or group != self._last_group:
            self._history.append((self.clips, self.captions, self.audios))
        self._last_group = group

    def _change(self, clips: tuple[Clip, ...], remember: bool = True) -> None:
        if remember:
            self._remember()
        self._set_clips(clips)

    def _set_clips(self, clips: tuple[Clip, ...]) -> None:
        self.clips = clips
        durations = (clip.duration for clip in clips)
        self._starts = list(accumulate(durations, initial=0.0))
