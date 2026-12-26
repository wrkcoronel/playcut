from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QSlider, QVBoxLayout

from editor.clip import Clip
from editor.language import translate
from editor.style import create_font
from editor.widgets import CheckBox, create_button, create_label

MAXIMUM_VOLUME_PERCENT = 200


class SoundPanel(QFrame):
    volume_changed = Signal(float, bool)
    option_changed = Signal(str, bool)
    apply_to_all_requested = Signal()

    def __init__(
        self,
        title: str = "Som do trecho",
        volume_note: str = "Volume do trecho",
        can_copy: bool = True,
    ) -> None:
        super().__init__()
        self._title = title
        self._volume_note = volume_note
        self._is_new_change = True
        self._slider = QSlider(Qt.Orientation.Horizontal)
        self._slider.setRange(0, MAXIMUM_VOLUME_PERCENT)
        self._slider.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._slider.setAccessibleName("Volume")
        self._slider.valueChanged.connect(self._on_volume_changed)
        self._slider.sliderPressed.connect(self._on_slider_pressed)
        self._value = create_label("100%")
        self._value.setFont(create_font(28, "Lucida Console"))
        self._note = create_label("", "muted")
        self._note.setWordWrap(True)
        self._muted = self._create_option("Mudo", "muted")
        self._fade_in = self._create_option("Começar suave", "fade_in")
        self._fade_out = self._create_option("Terminar suave", "fade_out")
        self._apply_button = create_button(
            self.apply_to_all_requested.emit, "Usar em todos"
        )
        self._apply_button.setVisible(can_copy)
        self._build_layout()

    def show_clip(self, clip: Clip | None) -> None:
        has_sound = clip is not None and clip.media.has_audio
        for widget in (
            self._slider,
            self._muted,
            self._fade_in,
            self._fade_out,
            self._apply_button,
        ):
            widget.setEnabled(has_sound)
        if not has_sound:
            self._value.setText("")
            is_empty = clip is None
            note = "Escolha um trecho" if is_empty else "Este trecho não tem áudio"
            self._note.setText(translate(note))
            return
        percent = round(clip.volume * 100)
        self._show_without_signals(clip, percent)
        self._value.setText(f"{percent}%")
        is_boosted = percent > 100
        boost_note = "Acima de 100%: só no exportado"
        self._note.setText(translate(boost_note if is_boosted else self._volume_note))

    def _build_layout(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(create_label(self._title, "panelTitle"))
        layout.addSpacing(8)
        layout.addWidget(self._value)
        layout.addWidget(self._note)
        layout.addWidget(self._slider)
        layout.addSpacing(10)
        layout.addWidget(self._muted)
        layout.addWidget(self._fade_in)
        layout.addWidget(self._fade_out)
        layout.addStretch()
        layout.addWidget(self._apply_button)

    def _show_without_signals(self, clip: Clip, percent: int) -> None:
        self._slider.blockSignals(True)
        self._slider.setValue(percent)
        self._slider.blockSignals(False)
        states = (
            (self._muted, clip.muted),
            (self._fade_in, clip.fade_in),
            (self._fade_out, clip.fade_out),
        )
        for option, is_checked in states:
            option.blockSignals(True)
            option.setChecked(is_checked)
            option.blockSignals(False)
            option.update()

    def _create_option(self, text: str, name: str) -> CheckBox:
        option = CheckBox(text)
        option.toggled.connect(
            lambda is_checked: self.option_changed.emit(name, is_checked)
        )
        return option

    def _on_slider_pressed(self) -> None:
        self._is_new_change = True

    def _on_volume_changed(self, percent: int) -> None:
        is_dragging = self._slider.isSliderDown()
        remember = self._is_new_change or not is_dragging
        self._is_new_change = False
        self.volume_changed.emit(percent / 100, remember)
