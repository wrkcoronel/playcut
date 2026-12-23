import re
import subprocess

import imageio_ffmpeg

from editor.clip import Media

DEFAULT_FRAME_RATE = 30.0


class ProbeError(Exception):
    pass


def probe(path: str) -> Media:
    command = [imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-i", path]
    result = subprocess.run(
        command,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    return parse_media(path, result.stderr.decode("utf-8", "replace"))


def parse_media(path: str, report: str) -> Media:
    duration_match = re.search(r"Duration: (\d+):(\d+):(\d+\.?\d*)", report)
    if duration_match is None:
        raise ProbeError("Não consegui ler a duração deste arquivo.")
    video_line = _find_video_line(report)
    size_match = re.search(r"\b(\d{2,5})x(\d{2,5})\b", video_line)
    if size_match is None:
        raise ProbeError("Não consegui ler o tamanho da imagem deste arquivo.")
    hours, minutes, seconds = duration_match.groups()
    width, height = int(size_match[1]), int(size_match[2])
    if _is_sideways(report):
        width, height = height, width
    return Media(
        path=path,
        duration=int(hours) * 3600 + int(minutes) * 60 + float(seconds),
        width=width,
        height=height,
        frame_rate=_read_frame_rate(video_line),
        has_audio=re.search(r"Stream #.*: Audio:", report) is not None,
    )


def _find_video_line(report: str) -> str:
    for line in report.splitlines():
        if re.search(r"Stream #.*: Video:", line) and "attached pic" not in line:
            return line
    raise ProbeError("Este arquivo não tem imagem de vídeo.")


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
