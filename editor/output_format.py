from dataclasses import dataclass

from editor.clip import Clip

LONGEST_IMAGE_SIDE = 1920


@dataclass(frozen=True)
class OutputFormat:
    width: int
    height: int
    frame_rate: float


def output_format(clips: tuple[Clip, ...]) -> OutputFormat:
    media = next((clip.media for clip in clips if not clip.media.is_image), None)
    if media is not None:
        return OutputFormat(_even(media.width), _even(media.height), media.frame_rate)
    image = clips[0].media
    scale = min(1.0, LONGEST_IMAGE_SIDE / max(image.width, image.height))
    width, height = _even(image.width * scale), _even(image.height * scale)
    return OutputFormat(width, height, image.frame_rate)


def _even(size: float) -> int:
    return max(2, int(size) // 2 * 2)
