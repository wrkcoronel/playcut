import os

from PySide6.QtCore import Qt, QTimer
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
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from editor.audio_panel import AudioPanel
from editor.caption_panel import CaptionPanel
from editor.clip import Clip
from editor.empty_page import EmptyPage
from editor.exporter import Exporter
from editor.icons import icon
from editor.image_panel import ImagePanel
from editor.language import (
    localize_number,
    save_language,
    translate,
    translate_window,
    use_language,
)
from editor.media_art import MediaArt
from editor.menus import add_settings_menu, fill_menu_bar
from editor.preview import Preview
from editor.probe import AUDIO_SUFFIXES, IMAGE_SUFFIXES, ProbeError, probe
from editor.settings import image_seconds
from editor.sound_panel import SoundPanel
from editor.style import create_font, create_style_sheet
from editor.theme import Theme, active_theme, save_theme, use_theme
from editor.timeline import Timeline
from editor.timeline_view import TimelineView
from editor.title_bar import redraw_title_bar
from editor.widgets import create_button, create_label

VIDEO_PATTERNS = (
    "*.mp4 *.mov *.mkv *.avi *.webm *.m4v *.wmv *.flv *.ts *.mpg *.3gp *.gif"
)
IMAGE_PATTERNS = " ".join(f"*{suffix}" for suffix in IMAGE_SUFFIXES)
AUDIO_PATTERNS = " ".join(f"*{suffix}" for suffix in AUDIO_SUFFIXES)
NEW_CAPTION_TEXT = "Seu texto"
PANEL_WIDTH = 260
MAXIMUM_ZOOM = 30
SCROLL_BAR_HEIGHT = 14
MAXIMUM_TIMELINE_HEIGHT = 300
PLAYHEAD_SCROLL_MARGIN = 60


class EditorWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Playcut")
        self.resize(1240, 820)
        self.setMinimumSize(1060, 640)
        QApplication.setFont(create_font())
        self.setAcceptDrops(True)
        self.timeline = Timeline()
        self.has_unsaved_work = False
        self._selected = 0
        self._selected_caption: int | None = None
        self._selected_audio: int | None = None
        self._art = MediaArt(self)
        self._view = TimelineView(self.timeline, self._art)
        self._sound = SoundPanel()
        self._image_panel = ImagePanel()
        self._caption_panel = CaptionPanel()
        self._audio_panel = AudioPanel()
        self._panels = QStackedWidget()
        self._panels.setFixedWidth(PANEL_WIDTH)
        for panel in (
            self._sound,
            self._image_panel,
            self._caption_panel,
            self._audio_panel,
        ):
            self._panels.addWidget(panel)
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
        translate_window(self)
        self._apply_theme()
        self._refresh()

    def add_files(self, paths: list[str]) -> None:
        new_clips = []
        new_audios = []
        for path in paths:
            try:
                media = probe(path)
            except (ProbeError, OSError) as error:
                title = translate("Não deu para abrir")
                QMessageBox.warning(self, title, f"{path}\n\n{error}")
                continue
            if media.is_audio:
                new_audios.append(Clip(media, 0.0, media.duration))
                continue
            seconds = image_seconds() if media.is_image else media.duration
            new_clips.append(Clip(media, 0.0, float(seconds)))
            self._art.load(media)
        audio_position = self.preview.position
        if new_clips:
            self._selected_caption = None
            self._selected_audio = None
            first_new_position = self.timeline.duration
            self.timeline.add(new_clips)
            self._after_edit(first_new_position)
        if new_audios:
            self._add_audios(new_audios, audio_position)

    def _add_audios(self, clips: list[Clip], position: float) -> None:
        if not self.timeline.clips:
            message = "Abra um vídeo ou uma imagem antes de adicionar o áudio."
            QMessageBox.information(
                self, translate("Adicionar áudio"), translate(message)
            )
            return
        self.preview.pause()
        for clip in clips:
            index = self.timeline.add_audio(clip, position)
            self._art.load(clip.media)
        self._after_edit(position)
        self.select_audio(index)

    def split(self) -> None:
        position = self.preview.position
        if self.timeline.split_at(position):
            self._after_edit(position)

    def add_caption(self) -> None:
        if not self.timeline.clips:
            return
        self.preview.pause()
        index = self.timeline.add_caption(
            translate(NEW_CAPTION_TEXT), self.preview.position
        )
        self._after_edit(self.preview.position)
        self.select_caption(index)
        self._caption_panel.edit_text()

    def select_caption(self, index: int | None) -> None:
        self._selected_caption = index
        self._selected_audio = None
        self.preview.stage.select(index)
        if index is not None:
            caption = self.timeline.captions[index]
            if not caption.is_visible_at(self.preview.position):
                self.preview.seek(caption.start)
        self._refresh()

    def select_audio(self, index: int) -> None:
        self._selected_audio = index
        self._selected_caption = None
        self.preview.stage.select(None)
        self._refresh()

    def _leave_selection(self) -> None:
        self._clear_focus()
        self.select_caption(None)

    def remove_selected(self) -> None:
        if self._selected_caption is not None:
            self.timeline.remove_caption(self._selected_caption)
            self._selected_caption = None
            self._after_edit(self.preview.position)
        elif self._selected_audio is not None:
            self.timeline.remove_audio(self._selected_audio)
            self._selected_audio = None
            self._after_edit(self.preview.position)
        elif self.timeline.clips:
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
        clips = self.timeline.clips + tuple(
            item.clip for item in self.timeline.audios
        )
        sources = {_normalized(clip.media.path) for clip in clips}
        if _normalized(output_path) in sources:
            message = "Escolha outro nome, para não apagar o vídeo original."
            QMessageBox.warning(self, translate("Exportar"), translate(message))
            return
        self.preview.pause()
        self._show_progress(0)
        self.exporter.start(
            self.timeline.clips,
            output_path,
            self.timeline.captions,
            self.timeline.audios,
        )
        self._refresh()

    def choose_theme(self, theme: Theme) -> None:
        use_theme(theme)
        save_theme()
        self._apply_theme()
        QTimer.singleShot(0, lambda: redraw_title_bar(self))

    def choose_language(self, language: str) -> None:
        use_language(language)
        save_language()
        translate_window(self)
        self._on_position_changed(self.preview.position)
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
            answer = QMessageBox.question(
                self, translate("Fechar"), translate(question)
            )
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
        self._caption_button = create_button(self.add_caption, "Adicionar texto")
        self._audio_button = create_button(self._choose_audios, "Adicionar áudio")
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
        workspace.addWidget(self._panels)
        page = QWidget()
        page.setObjectName("page")
        page.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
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
        layout.addWidget(self._caption_button)
        layout.addWidget(self._audio_button)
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
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self._scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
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
                ("Apagar", "Delete", self.remove_selected),
                ("Mover para antes", "", lambda: self.move_selected(-1)),
                ("Mover para depois", "", lambda: self.move_selected(1)),
            ),
            "Inserir": (
                ("Imagem...", "Ctrl+I", self._choose_images),
                ("Áudio...", "A", self._choose_audios),
                ("Texto", "T", self.add_caption),
            ),
            "Reproduzir": (
                ("Tocar ou pausar", "Espaço", self.preview.toggle),
                ("Quadro anterior", "Seta esquerda", lambda: self._step_frames(-1)),
                ("Próximo quadro", "Seta direita", lambda: self._step_frames(1)),
            ),
        }
        fill_menu_bar(self.menuBar(), menus)
        add_settings_menu(self.menuBar(), self.choose_theme, self.choose_language)

    def _apply_theme(self) -> None:
        theme = active_theme()
        scheme = Qt.ColorScheme.Dark if theme.is_dark else Qt.ColorScheme.Light
        QApplication.styleHints().setColorScheme(scheme)
        self.setStyleSheet(create_style_sheet(theme))
        self._back_button.setIcon(icon("back"))
        self._forward_button.setIcon(icon("forward"))
        self._on_playing_changed(self.preview.is_playing)
        self._view.update()

    def _connect_signals(self) -> None:
        self._empty_page.add_requested.connect(self._choose_files)
        self._view.seek_requested.connect(self.preview.seek)
        self._view.clip_pressed.connect(lambda: self.select_caption(None))
        self._view.caption_pressed.connect(self.select_caption)
        self._view.caption_timed.connect(
            lambda index, start, duration: self._change_caption(
                index, "drag", start=start, duration=duration
            )
        )
        self._view.audio_pressed.connect(self.select_audio)
        self._view.audio_timed.connect(self._drag_audio)
        self._audio_panel.start_changed.connect(self._move_audio)
        self._audio_panel.start_here_requested.connect(
            lambda: self._move_audio(self.preview.position)
        )
        self._audio_panel.duration_changed.connect(self._change_audio_duration)
        self._audio_panel.sound.volume_changed.connect(self._change_audio_volume)
        self._audio_panel.sound.option_changed.connect(self._change_audio_option)
        self._view.drag_ended.connect(self.timeline.end_group)
        self.preview.stage.caption_pressed.connect(self.select_caption)
        self.preview.stage.caption_moved.connect(
            lambda index, x, y: self._change_caption(index, "place", x=x, y=y)
        )
        self.preview.stage.drag_ended.connect(self.timeline.end_group)
        self._image_panel.duration_changed.connect(self._change_image_duration)
        self._image_panel.apply_to_all_requested.connect(self._copy_image_duration)
        self._caption_panel.changed.connect(self._change_caption_field)
        self._caption_panel.group_ended.connect(self.timeline.end_group)
        self._caption_panel.start_here_requested.connect(
            lambda: self._change_caption_field("start", self.preview.position)
        )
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
            "Ctrl+I": self._choose_images,
            "A": self._choose_audios,
            "T": self.add_caption,
            "Escape": self._leave_selection,
            "Left": lambda: self._step_frames(-1),
            "Right": lambda: self._step_frames(1),
            "Shift+Left": lambda: self.preview.seek(self.preview.position - 1),
            "Shift+Right": lambda: self.preview.seek(self.preview.position + 1),
        }
        for keys, action in shortcuts.items():
            QShortcut(QKeySequence(keys), self).activated.connect(action)

    def _choose_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            translate("Abrir vídeos, imagens ou áudios"),
            "",
            _file_filter(
                "Vídeos, imagens e áudios",
                f"{VIDEO_PATTERNS} {IMAGE_PATTERNS} {AUDIO_PATTERNS}",
            ),
        )
        self.add_files(paths)

    def _choose_images(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            translate("Adicionar imagens"),
            "",
            _file_filter("Imagens", IMAGE_PATTERNS),
        )
        self.add_files(paths)

    def _choose_audios(self) -> None:
        if not self.timeline.clips:
            return
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            translate("Adicionar áudio"),
            "",
            _file_filter("Áudios", AUDIO_PATTERNS),
        )
        self.add_files(paths)

    def _choose_export(self) -> None:
        if not self.timeline.clips or self.exporter.is_running:
            return
        first_path = self.timeline.clips[0].media.path
        suggestion = f"{os.path.splitext(first_path)[0]} - {translate('editado')}.mp4"
        path, _ = QFileDialog.getSaveFileName(
            self,
            translate("Exportar"),
            suggestion,
            f"{translate('Vídeo MP4')} (*.mp4)",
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

    def _change_image_duration(self, seconds: float) -> None:
        self.timeline.change_image_duration(self._selected, seconds)
        self._after_edit(self.timeline.start_of(self._selected))

    def _copy_image_duration(self) -> None:
        self.timeline.copy_image_duration_to_all(self._selected)
        self._after_edit(self.timeline.start_of(self._selected))

    def _change_caption_field(self, name: str, value: object) -> None:
        if self._selected_caption is not None:
            self._change_caption(self._selected_caption, name, **{name: value})

    def _change_caption(self, index: int, group: str, **fields) -> None:
        self.timeline.change_caption(index, group, **fields)
        self.has_unsaved_work = True
        self.preview.show_captions()
        self._refresh()

    def _drag_audio(
        self, index: int, edge: str, start: float, duration: float
    ) -> None:
        if edge == "left":
            self.timeline.trim_audio_start(index, start, "drag")
        elif edge == "right":
            self.timeline.change_audio_duration(index, duration, "drag")
        else:
            self.timeline.move_audio(index, start, "drag")
        self._after_sound_change()

    def _move_audio(self, start: float) -> None:
        self.timeline.move_audio(self._selected_audio, start)
        self._after_sound_change()

    def _change_audio_duration(self, seconds: float) -> None:
        self.timeline.change_audio_duration(self._selected_audio, seconds)
        self._after_sound_change()

    def _change_audio_volume(self, volume: float, remember: bool) -> None:
        if remember:
            self.timeline.end_group()
        self.timeline.change_audio_sound(
            self._selected_audio, "volume", volume=volume
        )
        self._after_sound_change()

    def _change_audio_option(self, name: str, is_checked: bool) -> None:
        self.timeline.change_audio_sound(self._selected_audio, **{name: is_checked})
        self._after_sound_change()

    def _after_sound_change(self) -> None:
        self.has_unsaved_work = True
        self.preview.update_volume()
        self._refresh()

    def _after_edit(self, position: float) -> None:
        self.has_unsaved_work = bool(self.timeline.clips)
        if (self._selected_caption or 0) >= len(self.timeline.captions):
            self._selected_caption = None
        if (self._selected_audio or 0) >= len(self.timeline.audios):
            self._selected_audio = None
        self.preview.stage.select(self._selected_caption)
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
        self._show_playhead()
        if selection_changed:
            self._refresh()

    def _on_playing_changed(self, is_playing: bool) -> None:
        self._play_button.setIcon(icon("pause" if is_playing else "play"))
        if is_playing:
            self._clear_focus()

    def _on_preview_failed(self, message: str) -> None:
        QMessageBox.warning(self, translate("Não deu para tocar"), message)

    def _on_export_finished(self, path: str) -> None:
        self.has_unsaved_work = False
        self._end_export()
        message = f"{translate('Vídeo salvo em:')}\n{path}"
        QMessageBox.information(self, translate("Pronto"), message)

    def _on_export_failed(self, message: str) -> None:
        self._end_export()
        QMessageBox.critical(self, translate("A exportação falhou"), message)

    def _end_export(self) -> None:
        self._refresh()

    def _show_progress(self, percent: int) -> None:
        self._progress.setValue(percent)
        self._progress_label.setText(f"{translate('Exportando')} {percent}%")

    def _apply_zoom(self, zoom: int) -> None:
        visible_width = self._scroll.viewport().width()
        self._view.setMinimumWidth(visible_width * zoom if zoom > 1 else 0)
        self._show_playhead()

    def _refresh(self) -> None:
        clips = self.timeline.clips
        has_clips = bool(clips)
        self._show_panel(clips[self._selected] if has_clips else None)
        self._view.show_state(
            self.preview.position,
            self._selected,
            self._selected_caption,
            self._selected_audio,
        )
        self._view.setMinimumHeight(self._view.content_height)
        shown_height = min(self._view.content_height, MAXIMUM_TIMELINE_HEIGHT)
        self._scroll.setFixedHeight(shown_height + SCROLL_BAR_HEIGHT)
        self._remove_button.setText(translate(self._remove_text()))
        for button in (
            self._back_button,
            self._play_button,
            self._forward_button,
            self._split_button,
            self._remove_button,
            self._caption_button,
            self._audio_button,
        ):
            button.setEnabled(has_clips)
        self._left_button.setEnabled(has_clips and self._selected > 0)
        self._right_button.setEnabled(has_clips and self._selected < len(clips) - 1)
        self._undo_button.setEnabled(self.timeline.can_undo)
        self._export_button.setEnabled(has_clips and not self.exporter.is_running)
        for widget in (self._progress_label, self._progress, self._cancel_button):
            widget.setVisible(self.exporter.is_running)

    def _remove_text(self) -> str:
        if self._selected_caption is not None:
            return "Apagar texto"
        if self._selected_audio is not None:
            return "Apagar áudio"
        return "Apagar trecho"

    def _show_playhead(self) -> None:
        bar = self._scroll.horizontalScrollBar()
        x = self._view.playhead_x
        first = x + PLAYHEAD_SCROLL_MARGIN - self._scroll.viewport().width()
        bar.setValue(max(first, min(bar.value(), x - PLAYHEAD_SCROLL_MARGIN)))

    def _show_panel(self, clip: Clip | None) -> None:
        if self._selected_caption is not None:
            panel = self._caption_panel
            panel.show_caption(self.timeline.captions[self._selected_caption])
        elif self._selected_audio is not None:
            panel = self._audio_panel
            panel.show_audio(self.timeline.audios[self._selected_audio])
        elif clip is not None and clip.media.is_image:
            panel = self._image_panel
            panel.show_clip(clip)
        else:
            panel = self._sound
            panel.show_clip(clip)
        if panel is not self._panels.currentWidget():
            self._clear_focus()
            self._panels.setCurrentWidget(panel)

    def _clear_focus(self) -> None:
        focused = self.focusWidget()
        if focused is not None:
            focused.clearFocus()


def format_time(seconds: float) -> str:
    total_tenths = round(seconds * 10)
    minutes, tenths = divmod(total_tenths, 600)
    return localize_number(f"{minutes:02d}:{tenths // 10:02d}.{tenths % 10}")


def _file_filter(title: str, patterns: str) -> str:
    all_files = f"{translate('Todos os arquivos')} (*)"
    return f"{translate(title)} ({patterns});;{all_files}"


def _normalized(path: str) -> str:
    return os.path.normcase(os.path.realpath(path))
