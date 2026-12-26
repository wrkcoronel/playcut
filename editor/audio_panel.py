import os

from PySide6.QtCore import QSignalBlocker, Signal
from PySide6.QtWidgets import QFrame, QGridLayout, QVBoxLayout

from editor.audio_item import AudioItem
from editor.sound_panel import SoundPanel
from editor.widgets import create_button, create_label, create_seconds_box

MAXIMUM_SECONDS = 86400


class AudioPanel(QFrame):
    start_changed = Signal(float)
    duration_changed = Signal(float)
    start_here_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.sound = SoundPanel("Áudio", "Volume do áudio", can_copy=False)
        self._name = create_label("", "muted")
        self._name.setWordWrap(True)
        self._start = create_seconds_box("Começo do áudio", 0, MAXIMUM_SECONDS)
        self._start.valueChanged.connect(self.start_changed)
        self._duration = create_seconds_box("Duração do áudio", 0.1, MAXIMUM_SECONDS)
        self._duration.valueChanged.connect(self.duration_changed)
        grid = QGridLayout()
        grid.setVerticalSpacing(4)
        grid.setColumnStretch(1, 1)
        rows = (("Começa em", self._start), ("Duração", self._duration))
        for row, (text, widget) in enumerate(rows):
            grid.addWidget(create_label(text, "muted"), row, 0)
            grid.addWidget(widget, row, 1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self.sound)
        layout.addSpacing(8)
        layout.addLayout(grid)
        layout.addWidget(
            create_button(
                self.start_here_requested.emit,
                "Começar na linha vermelha",
                tooltip="O áudio toca a partir do ponto em que o vídeo está parado",
            )
        )
        layout.addSpacing(4)
        layout.addWidget(self._name)
        layout.addStretch()

    def show_audio(self, item: AudioItem) -> None:
        self.sound.show_clip(item.clip)
        self._name.setText(os.path.basename(item.clip.media.path))
        blockers = [QSignalBlocker(self._start), QSignalBlocker(self._duration)]
        self._start.setValue(item.start)
        self._duration.setValue(item.duration)
        del blockers
