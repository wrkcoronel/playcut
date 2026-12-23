from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QVBoxLayout, QWidget

from editor.widgets import create_button, create_label


class EmptyPage(QWidget):
    add_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("emptyPage")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        center = Qt.AlignmentFlag.AlignCenter
        message = create_label("Nenhum vídeo aberto.")
        hint = create_label("Arraste os arquivos para cá ou clique em Abrir.", "muted")
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.addStretch()
        layout.addWidget(message, 0, center)
        layout.addWidget(hint, 0, center)
        layout.addSpacing(6)
        layout.addWidget(create_button(self.add_requested.emit, "Abrir..."), 0, center)
        layout.addStretch()
