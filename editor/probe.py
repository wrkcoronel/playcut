import os
import re
import subprocess

import imageio_ffmpeg

from editor.clip import Media
from editor.drawing import read_image
from editor.language import translate
from editor.settings import DEFAULT_IMAGE_SECONDS

DEFAULT_FRAME_RATE = 30.0
AUDIO_SUFFIXES = (
    ".mp3", ".wav", ".m4a", ".aac", ".ogg", ".oga", ".opus", ".flac", ".wma",
)
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".jfif", ".webp", ".bmp", ".tif", ".tiff")


class ProbeError(Exception):
    pass


def probe(path: str) -> Media:
    suffix = os.path.splitext(path)[1].lower()
    if suffix in IMAGE_SUFFIXES:
        return _probe_image(path)
    command = [imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-i", path]
    result = subprocess.run(
        command,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    report = result.stderr.decode("utf-8", "replace")
    if suffix in AUDIO_SUFFIXES:
        return _parse_audio(path, report)
    return parse_media(path, report)


def parse_media(path: str, report: str) -> Media:
    duration = _read_duration(report)
    video_line = _find_video_line(report)
    size_match = re.search(r"\b(\d{2,5})x(\d{2,5})\b", video_line)
    if size_match is None:
        message = "Não consegui ler o tamanho da imagem deste arquivo."
        raise ProbeError(translate(message))
    width, height = int(size_match[1]), int(size_match[2])
    if _is_sideways(report):
        width, height = height, width
    return Media(
        path=path,
        duration=duration,
        width=width,
        height=height,
        frame_rate=_read_frame_rate(video_line),
        has_audio=_has_audio(report),
    )


def _parse_audio(path: str, report: str) -> Media:
    if not _has_audio(report):
        raise ProbeError(translate("Este arquivo não tem áudio."))
    return Media(
        path=path,
        duration=_read_duration(report),
        width=0,
        height=0,
        frame_rate=DEFAULT_FRAME_RATE,
        has_audio=True,
        is_audio=True,
    )


def _has_audio(report: str) -> bool:
    return re.search(r"Stream #.*: Audio:", report) is not None


def _read_duration(report: str) -> float:
    match = re.search(r"Duration: (\d+):(\d+):(\d+\.?\d*)", report)
    if match is None:
        raise ProbeError(translate("Não consegui ler a duração deste arquivo."))
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def _probe_image(path: str) -> Media:
    image = read_image(path)
    if image.isNull():
        raise ProbeError(translate("Não consegui abrir esta imagem."))
    return Media(
        path=path,
        duration=float(DEFAULT_IMAGE_SECONDS),
        width=image.width(),
        height=image.height(),
        frame_rate=DEFAULT_FRAME_RATE,
        has_audio=False,
        is_image=True,
    )


def _find_video_line(report: str) -> str:
    for line in report.splitlines():
        if re.search(r"Stream #.*: Video:", line) and "attached pic" not in line:
            return line
    raise ProbeError(translate("Este arquivo não tem imagem de vídeo."))


def _is_sideways(report: str) -> bool:
    rotation_match = re.search(r"rotation of (-?\d+)", report)
    if rotation_match is None:
        return False
    return abs(int(rotation_match[1])) % 180 == 90


def _read_frame_rate(video_line: str) -> float:
    rate_match = re.search(r"([\d.]+) fps", video_line)
    if rate_match is None or float(rate_match[1]) <= 0:
        return DEFAULT_FRAME_RATE
    return min(60.0, float(rate_match[1]))
