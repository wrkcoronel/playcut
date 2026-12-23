import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent, QDragEnterEvent, QDropEvent, QKeySequence
from PySide6.QtGui import QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from editor.clip import Clip
from editor.empty_page import EmptyPage
from editor.exporter import Exporter
from editor.icons import icon
from editor.media_art import MediaArt
from editor.menus import fill_menu_bar
from editor.preview import Preview
from editor.probe import ProbeError, probe
from editor.sound_panel import SoundPanel
from editor.style import STYLE_SHEET, create_font
from editor.timeline import Timeline
from editor.timeline_view import VIEW_HEIGHT, TimelineView
from editor.widgets import create_button, create_label

VIDEO_FILTER = (
    "Vídeos (*.mp4 *.mov *.mkv *.avi *.webm *.m4v *.wmv *.flv *.ts *.mpg *.3gp)"
    ";;Todos os arquivos (*)"
)
MAXIMUM_ZOOM = 30
SCROLL_BAR_HEIGHT = 14


class EditorWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Editor de Vídeo")
        self.resize(1240, 820)
        self.setMinimumSize(900, 640)
        QApplication.setFont(create_font())
        self.setStyleSheet(STYLE_SHEET)
        self.setAcceptDrops(True)
        self.timeline = Timeline()
        self.has_unsaved_work = False
        self._selected = 0
        self._art = MediaArt(self)
        self._view = TimelineView(self.timeline, self._art)
        self._sound = SoundPanel()
        self._time_label = create_label("")
        self._time_label.setFont(create_font(20, "Lucida Console"))
        self._total_label = create_label("", "muted")
        self._progress = QProgressBar()
        self._progress.setTextVisible(False)
        self._progress.setFixedWidth(200)
        self._progress_label = create_label("", "muted")
        self._empty_page = EmptyPage()
        self.preview = Preview(self.timeline, self._empty_page)
        self.preview.setObjectName("preview")
        self.exporter = Exporter(self)
        self._create_buttons()
        self._build_layout()
        self._connect_signals()
        self._create_shortcuts()
        self._create_menus()
        self._refresh()

    def add_files(self, paths: list[str]) -> None:
        new_clips = []
        for path in paths:
            try:
                media = probe(path)
            except (ProbeError, OSError) as error:
                QMessageBox.warning(self, "Não deu para abrir", f"{path}\n\n{error}")
                continue
            new_clips.append(Clip(media, 0.0, media.duration))
            self._art.load(media)
        if not new_clips:
            return
        first_new_position = self.timeline.duration
        self.timeline.add(new_clips)
        self._after_edit(first_new_position)

    def split(self) -> None:
        position = self.preview.position
        if self.timeline.split_at(position):
            self._after_edit(position)

    def remove_selected(self) -> None:
        if self.timeline.clips:
            position = self.timeline.start_of(self._selected)
            self.timeline.remove(self._selected)
            self._after_edit(position)

    def move_selected(self, step: int) -> None:
        new_index = self._selected + step
        if self.timeline.clips and self.timeline.move(self._selected, new_index):
            self._after_edit(self.timeline.start_of(new_index))

    def undo(self) -> None:
        if self.timeline.can_undo:
            self.timeline.undo()
            self._after_edit(self.preview.position)

    def export_to(self, output_path: str) -> None:
        sources = {_normalized(clip.media.path) for clip in self.timeline.clips}
        if _normalized(output_path) in sources:
            message = "Escolha outro nome, para não apagar o vídeo original."
            QMessageBox.warning(self, "Exportar", message)
            return
        self.preview.pause()
        self._show_progress(0)
        self.exporter.start(self.timeline.clips, output_path)
        self._refresh()

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        urls = event.mimeData().urls()
        self.add_files([url.toLocalFile() for url in urls if url.isLocalFile()])

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.has_unsaved_work or self.exporter.is_running:
            question = "Fechar agora? O que não foi exportado será perdido."
            answer = QMessageBox.question(self, "Fechar", question)
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
        self.exporter.cancel()
        self._art.stop()
        self.preview.pause()
        event.accept()

    def _create_buttons(self) -> None:
        self._open_button = create_button(self._choose_files, "Abrir...")
        self._export_button = create_button(self._choose_export, "Exportar...")
        self._cancel_button = create_button(self.exporter.cancel, "Cancelar")
        self._undo_button = create_button(self.undo, "Desfazer")
        self._split_button = create_button(self.split, "Dividir aqui")
        self._remove_button = create_button(self.remove_selected, "Apagar trecho")
        self._left_button = create_button(lambda: self.move_selected(-1), "< Mover")
        self._right_button = create_button(lambda: self.move_selected(1), "Mover >")
        self._back_button = create_button(
            lambda: self._step_frames(-1), "", "back", "Quadro anterior"
        )
        self._play_button = create_button(
            self.preview.toggle, "", "play", "Tocar ou pausar"
        )
        self._forward_button = create_button(
            lambda: self._step_frames(1), "", "forward", "Próximo quadro"
        )
        self._zoom = QSlider(Qt.Orientation.Horizontal)
        self._zoom.setRange(1, MAXIMUM_ZOOM)
        self._zoom.setFixedWidth(140)
        self._zoom.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._zoom.setAccessibleName("Zoom da linha do tempo")
        self._zoom.valueChanged.connect(self._apply_zoom)

    def _build_layout(self) -> None:
        stage = QVBoxLayout()
        stage.setSpacing(6)
        stage.addWidget(self.preview, 1)
        stage.addLayout(self._create_transport())
        workspace = QHBoxLayout()
        workspace.setSpacing(8)
        workspace.addLayout(stage, 1)
        workspace.addWidget(self._sound)
        page = QWidget()
        page.setObjectName("page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 4, 8, 8)
        layout.setSpacing(8)
        layout.addLayout(workspace, 1)
        layout.addLayout(self._create_tools())
        layout.addWidget(self._create_timeline_area())
        self.setCentralWidget(page)

    def _create_transport(self) -> QHBoxLayout:
        layout = QHBoxLayout()
        layout.setSpacing(2)
        layout.addWidget(self._back_button)
        layout.addWidget(self._play_button)
        layout.addWidget(self._forward_button)
        layout.addSpacing(10)
        layout.addWidget(self._time_label)
        layout.addSpacing(6)
        layout.addWidget(self._total_label)
        layout.addStretch()
        layout.addWidget(self._progress_label)
        layout.addSpacing(6)
        layout.addWidget(self._progress)
        layout.addSpacing(6)
        layout.addWidget(self._cancel_button)
        return layout

    def _create_tools(self) -> QHBoxLayout:
        layout = QHBoxLayout()
        layout.setSpacing(2)
        layout.addWidget(self._open_button)
        layout.addWidget(self._export_button)
        layout.addSpacing(12)
        for button in (
            self._split_button,
            self._remove_button,
            self._left_button,
            self._right_button,
            self._undo_button,
        ):
            layout.addWidget(button)
        layout.addStretch()
        layout.addWidget(create_label("Zoom", "muted"))
        layout.addSpacing(6)
        layout.addWidget(self._zoom)
        return layout

    def _create_timeline_area(self) -> QScrollArea:
        self._scroll = QScrollArea()
        self._scroll.setWidget(self._view)
        self._scroll.setWidgetResizable(True)
        self._scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self._scroll.setFixedHeight(VIEW_HEIGHT + SCROLL_BAR_HEIGHT)
        return self._scroll

    def _create_menus(self) -> None:
        menus = {
            "Arquivo": (
                ("Abrir...", "Ctrl+O", self._choose_files),
                ("Exportar...", "Ctrl+E", self._choose_export),
                None,
                ("Sair", "Alt+F4", self.close),
            ),
            "Editar": (
                ("Desfazer", "Ctrl+Z", self.undo),
                None,
                ("Dividir aqui", "S", self.split),
                ("Apagar trecho", "Delete", self.remove_selected),
                ("Mover para antes", "", lambda: self.move_selected(-1)),
                ("Mover para depois", "", lambda: self.move_selected(1)),
            ),
            "Reproduzir": (
                ("Tocar ou pausar", "Espaço", self.preview.toggle),
                ("Quadro anterior", "Seta esquerda", lambda: self._step_frames(-1)),
                ("Próximo quadro", "Seta direita", lambda: self._step_frames(1)),
            ),
        }
        fill_menu_bar(self.menuBar(), menus)

    def _connect_signals(self) -> None:
        self._empty_page.add_requested.connect(self._choose_files)
        self._view.seek_requested.connect(self.preview.seek)
        self.preview.position_changed.connect(self._on_position_changed)
        self.preview.playing_changed.connect(self._on_playing_changed)
        self.preview.failed.connect(self._on_preview_failed)
        self._sound.volume_changed.connect(self._change_volume)
        self._sound.option_changed.connect(self._change_sound_option)
        self._sound.apply_to_all_requested.connect(self._copy_sound_to_all)
        self.exporter.progressed.connect(self._show_progress)
        self.exporter.finished.connect(self._on_export_finished)
        self.exporter.failed.connect(self._on_export_failed)
        self.exporter.cancelled.connect(self._end_export)

    def _create_shortcuts(self) -> None:
        shortcuts = {
            "Space": self.preview.toggle,
            "S": self.split,
            "Delete": self.remove_selected,
            "Ctrl+Z": self.undo,
            "Ctrl+O": self._choose_files,
            "Ctrl+E": self._choose_export,
            "Left": lambda: self._step_frames(-1),
            "Right": lambda: self._step_frames(1),
            "Shift+Left": lambda: self.preview.seek(self.preview.position - 1),
            "Shift+Right": lambda: self.preview.seek(self.preview.position + 1),
        }
        for keys, action in shortcuts.items():
            QShortcut(QKeySequence(keys), self).activated.connect(action)

    def _choose_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Adicionar vídeos", "", VIDEO_FILTER
        )
        self.add_files(paths)

    def _choose_export(self) -> None:
        if not self.timeline.clips or self.exporter.is_running:
            return
        first_path = self.timeline.clips[0].media.path
        suggestion = os.path.splitext(first_path)[0] + " - editado.mp4"
        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar", suggestion, "Vídeo MP4 (*.mp4)"
        )
        if path:
            self.export_to(path)

    def _step_frames(self, frames: int) -> None:
        if self.timeline.clips:
            frame_rate = self.timeline.clips[self._selected].media.frame_rate
            self.preview.seek(self.preview.position + frames / frame_rate)

    def _change_volume(self, volume: float, remember: bool) -> None:
        self.timeline.change_sound(self._selected, remember, volume=volume)
        self._after_sound_change()

    def _change_sound_option(self, name: str, is_checked: bool) -> None:
        self.timeline.change_sound(self._selected, **{name: is_checked})
        self._after_sound_change()

    def _copy_sound_to_all(self) -> None:
        self.timeline.copy_sound_to_all(self._selected)
        self._after_sound_change()

    def _after_sound_change(self) -> None:
        self.has_unsaved_work = True
        self.preview.update_volume()
        self._refresh()

    def _after_edit(self, position: float) -> None:
        self.has_unsaved_work = bool(self.timeline.clips)
        self.preview.load_sources()
        self.preview.seek(position)
        self._refresh()

    def _on_position_changed(self, position: float) -> None:
        selected = self.timeline.locate(position)[0] if self.timeline.clips else 0
        selection_changed = selected != self._selected
        self._selected = selected
        self._view.show_position(position)
        self._time_label.setText(format_time(position))
        self._total_label.setText(f"/ {format_time(self.timeline.duration)}")
        self._scroll.ensureVisible(self._view.playhead_x, 0, 60, 0)
        if selection_changed:
            self._refresh()

    def _on_playing_changed(self, is_playing: bool) -> None:
        self._play_button.setIcon(icon("pause" if is_playing else "play"))

    def _on_preview_failed(self, message: str) -> None:
        QMessageBox.warning(self, "Não deu para tocar", message)

    def _on_export_finished(self, path: str) -> None:
        self.has_unsaved_work = False
        self._end_export()
        QMessageBox.information(self, "Pronto", f"Vídeo salvo em:\n{path}")

    def _on_export_failed(self, message: str) -> None:
        self._end_export()
        QMessageBox.critical(self, "A exportação falhou", message)

    def _end_export(self) -> None:
        self._refresh()

    def _show_progress(self, percent: int) -> None:
        self._progress.setValue(percent)
        self._progress_label.setText(f"Exportando {percent}%")

    def _apply_zoom(self, zoom: int) -> None:
        visible_width = self._scroll.viewport().width()
        self._view.setMinimumWidth(visible_width * zoom if zoom > 1 else 0)
        self._scroll.ensureVisible(self._view.playhead_x, 0, 60, 0)

    def _refresh(self) -> None:
        clips = self.timeline.clips
        has_clips = bool(clips)
        self._sound.show_clip(clips[self._selected] if has_clips else None)
        self._view.show_state(self.preview.position, self._selected)
        for button in (
            self._back_button,
            self._play_button,
            self._forward_button,
            self._split_button,
            self._remove_button,
        ):
            button.setEnabled(has_clips)
        self._left_button.setEnabled(has_clips and self._selected > 0)
        self._right_button.setEnabled(has_clips and self._selected < len(clips) - 1)
        self._undo_button.setEnabled(self.timeline.can_undo)
        self._export_button.setEnabled(has_clips and not self.exporter.is_running)
        for widget in (self._progress_label, self._progress, self._cancel_button):
            widget.setVisible(self.exporter.is_running)


def format_time(seconds: float) -> str:
    total_tenths = round(seconds * 10)
    minutes, tenths = divmod(total_tenths, 600)
    return f"{minutes:02d}:{tenths // 10:02d}.{tenths % 10}"


def _normalized(path: str) -> str:
    return os.path.normcase(os.path.realpath(path))
