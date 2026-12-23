import os
import tempfile

import imageio_ffmpeg
from PySide6.QtCore import QObject, QProcess, Signal

from editor.clip import Clip
from editor.export_command import build_arguments, build_filters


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
        self._filters_path = ""

    @property
    def is_running(self) -> bool:
        return self._process is not None

    def start(self, clips: tuple[Clip, ...], output_path: str) -> None:
        self._was_cancelled = False
        self._duration = sum(clip.duration for clip in clips)
        self._output_path = output_path
        self._partial_path = output_path + ".parcial"
        self._filters_path = _write_temporary_file(build_filters(clips))
        self._process = QProcess(self)
        self._process.readyReadStandardOutput.connect(self._read_progress)
        self._process.finished.connect(self._on_finished)
        self._process.errorOccurred.connect(self._on_process_error)
        arguments = build_arguments(clips, self._filters_path, self._partial_path)
        self._process.start(imageio_ffmpeg.get_ffmpeg_exe(), arguments)

    def cancel(self) -> None:
        if self._process is not None:
            self._was_cancelled = True
            self._process.kill()
            self._process.waitForFinished(3000)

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
            self.failed.emit("O ffmpeg não abriu.")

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
            self.failed.emit(f"Não consegui salvar o arquivo: {error}")
            return
        self._clean_up()
        self.finished.emit(self._output_path)

    def _clean_up(self) -> None:
        self._process.deleteLater()
        self._process = None
        for path in (self._partial_path, self._filters_path):
            if os.path.exists(path):
                os.remove(path)


def _write_temporary_file(text: str) -> str:
    descriptor, path = tempfile.mkstemp(suffix=".txt", prefix="editor_filtros_")
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        file.write(text)
    return path
