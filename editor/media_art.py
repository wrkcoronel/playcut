from array import array
from collections.abc import Callable

import imageio_ffmpeg
from PySide6.QtCore import QObject, QProcess, QRectF, QSizeF, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter

from editor.clip import Media
from editor.drawing import read_image

THUMBNAIL_WIDTH = 112
THUMBNAIL_HEIGHT = 64
MAXIMUM_THUMBNAILS = 80
LONG_VIDEO_SECONDS = 60
LEVELS_PER_SECOND = 50
FULL_LEVEL = 20860


class MediaArt(QObject):
    changed = Signal()

    def __init__(self, parent: QObject) -> None:
        super().__init__(parent)
        self._thumbnails: dict[str, list[QImage]] = {}
        self._levels: dict[str, array] = {}
        self._known_paths: set[str] = set()
        self._jobs: list[tuple[list[str], Callable[[bytes], None]]] = []
        self._process: QProcess | None = None

    def load(self, media: Media) -> None:
        if media.path in self._known_paths:
            return
        self._known_paths.add(media.path)
        if media.is_image:
            self._thumbnails[media.path] = [_image_thumbnail(media.path)]
            self.changed.emit()
            return
        if not media.is_audio:
            self._jobs.append(
                (
                    _thumbnail_arguments(media),
                    lambda data: self._store_thumbnails(media.path, data),
                )
            )
        if media.has_audio:
            self._jobs.append(
                (
                    _level_arguments(media),
                    lambda data: self._store_levels(media.path, data),
                )
            )
        self._start_next()

    def stop(self) -> None:
        self._jobs.clear()
        if self._process is not None:
            self._process.kill()
            self._process.waitForFinished(2000)

    def thumbnail_at(self, media: Media, position: float) -> QImage | None:
        thumbnails = self._thumbnails.get(media.path)
        if not thumbnails:
            return None
        index = int(position / media.duration * _thumbnail_count(media))
        return thumbnails[max(0, min(index, len(thumbnails) - 1))]

    def level_at(self, media: Media, position: float) -> float:
        levels = self._levels.get(media.path)
        index = int(position * LEVELS_PER_SECOND)
        if not levels or not 0 <= index < len(levels):
            return 0.0
        return min(1.0, max(0.0, levels[index] / FULL_LEVEL))

    def _start_next(self) -> None:
        if self._process is not None or not self._jobs:
            return
        arguments, store = self._jobs.pop(0)
        process = QProcess(self)
        self._process = process
        process.finished.connect(lambda *_result: self._finish(process, store))
        process.errorOccurred.connect(self._on_error)
        process.setStandardErrorFile(QProcess.nullDevice())
        process.start(imageio_ffmpeg.get_ffmpeg_exe(), arguments)

    def _finish(self, process: QProcess, store: Callable[[bytes], None]) -> None:
        store(bytes(process.readAllStandardOutput()))
        self._release_process()
        self.changed.emit()
        self._start_next()

    def _on_error(self, error: QProcess.ProcessError) -> None:
        if error == QProcess.ProcessError.FailedToStart:
            self._release_process()
            self._start_next()

    def _release_process(self) -> None:
        self._process.deleteLater()
        self._process = None

    def _store_thumbnails(self, path: str, data: bytes) -> None:
        stride = THUMBNAIL_WIDTH * 3
        frame_size = stride * THUMBNAIL_HEIGHT
        self._thumbnails[path] = [
            QImage(
                data[start : start + frame_size],
                THUMBNAIL_WIDTH,
                THUMBNAIL_HEIGHT,
                stride,
                QImage.Format.Format_RGB888,
            ).copy()
            for start in range(0, len(data) - frame_size + 1, frame_size)
        ]

    def _store_levels(self, path: str, data: bytes) -> None:
        levels = array("h")
        levels.frombytes(data[: len(data) // 2 * 2])
        self._levels[path] = levels


def _image_thumbnail(path: str) -> QImage:
    image = read_image(path)
    thumbnail = QImage(
        THUMBNAIL_WIDTH, THUMBNAIL_HEIGHT, QImage.Format.Format_RGB888
    )
    thumbnail.fill(QColor("#000000"))
    if image.isNull():
        return thumbnail
    fill = Qt.AspectRatioMode.KeepAspectRatioByExpanding
    size = QSizeF(image.size()).scaled(QSizeF(thumbnail.size()), fill)
    area = QRectF(0, 0, size.width(), size.height())
    area.moveCenter(QRectF(thumbnail.rect()).center())
    painter = QPainter(thumbnail)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    painter.drawImage(area, image)
    painter.end()
    return thumbnail


def _thumbnail_count(media: Media) -> int:
    return max(4, min(MAXIMUM_THUMBNAILS, round(media.duration)))


def _thumbnail_arguments(media: Media) -> list[str]:
    count = _thumbnail_count(media)
    size = f"{THUMBNAIL_WIDTH}:{THUMBNAIL_HEIGHT}"
    filters = (
        f"fps={count / media.duration:.6f},"
        f"scale={size}:force_original_aspect_ratio=increase,crop={size}"
    )
    arguments = ["-v", "error", "-threads", "2"]
    if media.duration > LONG_VIDEO_SECONDS:
        arguments += ["-skip_frame", "nokey"]
    arguments += ["-i", media.path, "-map", "0:v:0", "-vf", filters]
    arguments += ["-frames:v", str(count), "-pix_fmt", "rgb24"]
    return arguments + ["-f", "rawvideo", "pipe:1"]


def _level_arguments(media: Media) -> list[str]:
    filters = (
        "aformat=sample_fmts=flt:channel_layouts=mono,"
        f"aeval=abs(val(0)),aresample={LEVELS_PER_SECOND}"
    )
    arguments = ["-v", "error", "-i", media.path, "-map", "0:a:0", "-af", filters]
    return arguments + ["-f", "s16le", "pipe:1"]
