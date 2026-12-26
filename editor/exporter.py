import os
import shutil
import tempfile

import imageio_ffmpeg
from PySide6.QtCore import QObject, QProcess, Signal
from PySide6.QtGui import QImage

from editor.audio_item import AudioItem
from editor.caption import Caption
from editor.clip import Clip
from editor.drawing import read_image, render_caption, render_picture
from editor.export_command import build_arguments, build_filters
from editor.language import translate
from editor.output_format import output_format


class Exporter(QObject):
    progressed = Signal(int)
    finished = Signal(str)
    failed = Signal(str)
    cancelled = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._process: QProcess | None = None
        self._was_cancelled = False
        self._duration = 0.0
        self._output_path = ""
        self._partial_path = ""
        self._folder = ""

    @property
    def is_running(self) -> bool:
        return self._process is not None

    def start(
        self,
        clips: tuple[Clip, ...],
        output_path: str,
        captions: tuple[Caption, ...] = (),
        audios: tuple[AudioItem, ...] = (),
    ) -> None:
        self._was_cancelled = False
        self._duration = sum(clip.duration for clip in clips)
        self._output_path = output_path
        self._partial_path = output_path + ".parcial"
        self._folder = tempfile.mkdtemp(prefix="playcut_")
        try:
            arguments = self._prepare(clips, captions, audios)
        except OSError as error:
            self._remove_temporary_files()
            self.failed.emit(str(error))
            return
        self._process = QProcess(self)
        self._process.readyReadStandardOutput.connect(self._read_progress)
        self._process.finished.connect(self._on_finished)
        self._process.errorOccurred.connect(self._on_process_error)
        self._process.start(imageio_ffmpeg.get_ffmpeg_exe(), arguments)

    def cancel(self) -> None:
        if self._process is not None:
            self._was_cancelled = True
            self._process.kill()
            self._process.waitForFinished(3000)

    def _prepare(
        self,
        clips: tuple[Clip, ...],
        captions: tuple[Caption, ...],
        audios: tuple[AudioItem, ...],
    ) -> list[str]:
        output = output_format(clips)
        image_paths = {}
        for clip in clips:
            path = clip.media.path
            if not clip.media.is_image or path in image_paths:
                continue
            picture = read_image(path)
            if picture.isNull():
                message = translate("Não consegui abrir a imagem:")
                raise OSError(f"{message} {path}")
            name = f"imagem{len(image_paths)}.png"
            image_paths[path] = self._save(render_picture(picture, output), name)
        shown = tuple(caption for caption in captions if caption.text.strip())
        caption_paths = [
            self._save(render_caption(caption, output), f"texto{number}.png")
            for number, caption in enumerate(shown)
        ]
        heard = tuple(item.heard_until(self._duration) for item in audios)
        filters_path = os.path.join(self._folder, "filtros.txt")
        with open(filters_path, "w", encoding="utf-8") as file:
            file.write(build_filters(clips, shown, heard))
        return build_arguments(
            clips,
            filters_path,
            self._partial_path,
            image_paths,
            caption_paths,
            heard,
        )

    def _save(self, image: QImage, name: str) -> str:
        path = os.path.join(self._folder, name)
        if not image.save(path):
            raise OSError(translate("Não consegui gravar os arquivos temporários."))
        return path

    def _read_progress(self) -> None:
        report = bytes(self._process.readAllStandardOutput()).decode()
        for line in report.splitlines():
            name, _, value = line.partition("=")
            if name == "out_time_us" and value.isdigit():
                seconds_done = int(value) / 1_000_000
                percent = int(100 * seconds_done / self._duration)
                self.progressed.emit(min(99, percent))

    def _on_process_error(self, error: QProcess.ProcessError) -> None:
        if error == QProcess.ProcessError.FailedToStart:
            self._clean_up()
            self.failed.emit(translate("O ffmpeg não abriu."))

    def _on_finished(self, exit_code: int) -> None:
        error_text = bytes(self._process.readAllStandardError()).decode(
            "utf-8", "replace"
        )
        if self._was_cancelled:
            self._clean_up()
            self.cancelled.emit()
            return
        if exit_code != 0:
            self._clean_up()
            self.failed.emit(error_text[-1500:])
            return
        try:
            os.replace(self._partial_path, self._output_path)
        except OSError as error:
            self._clean_up()
            message = translate("Não consegui salvar o arquivo:")
            self.failed.emit(f"{message} {error}")
            return
        self._clean_up()
        self.finished.emit(self._output_path)

    def _clean_up(self) -> None:
        self._process.deleteLater()
        self._process = None
        self._remove_temporary_files()

    def _remove_temporary_files(self) -> None:
        shutil.rmtree(self._folder, ignore_errors=True)
        if os.path.exists(self._partial_path):
            os.remove(self._partial_path)
