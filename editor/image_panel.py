from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QVBoxLayout

from editor.clip import Clip
from editor.widgets import create_button, create_label, create_seconds_box

MAXIMUM_IMAGE_SECONDS = 3600


class ImagePanel(QFrame):
    duration_changed = Signal(float)
    apply_to_all_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._duration = create_seconds_box(
            "Duração da imagem", 0.1, MAXIMUM_IMAGE_SECONDS
        )
        self._duration.valueChanged.connect(self.duration_changed)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(create_label("Imagem", "panelTitle"))
        layout.addSpacing(8)
        layout.addWidget(create_label("Duração", "muted"))
        layout.addWidget(self._duration)
        layout.addStretch()
        layout.addWidget(
            create_button(self.apply_to_all_requested.emit, "Usar em todas as imagens")
        )

    def show_clip(self, clip: Clip) -> None:
        self._duration.blockSignals(True)
        self._duration.setValue(clip.duration)
        self._duration.blockSignals(False)
