from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import QPaintEvent, QStandardItem
from PySide6.QtWidgets import (
    QComboBox,
    QStyle,
    QStyleOptionComboBox,
    QStylePainter,
)

from editor.language import translate
from editor.style import create_font

LETTER_STYLES = (
    ("bold", "Negrito"),
    ("italic", "Itálico"),
    ("underline", "Sublinhado"),
)
LIST_WIDTH = 130


class LetterStyleBox(QComboBox):
    """Lista em que se marca mais de um estilo sem ela fechar."""

    style_toggled = Signal(str, bool)

    def __init__(self) -> None:
        super().__init__()
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAccessibleName("Estilo do texto")
        self.setToolTip("Negrito, itálico e sublinhado")
        for name, title in LETTER_STYLES:
            item = QStandardItem(title)
            item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            font = create_font()
            font.setBold(name == "bold")
            font.setItalic(name == "italic")
            font.setUnderline(name == "underline")
            item.setFont(font)
            self.model().appendRow(item)
        self.view().setMinimumWidth(LIST_WIDTH)
        self.view().viewport().installEventFilter(self)

    def show_styles(self, **styles: bool) -> None:
        for row, (name, title) in enumerate(LETTER_STYLES):
            self.model().item(row).setText(translate(title))
            state = Qt.CheckState.Checked if styles[name] else Qt.CheckState.Unchecked
            self.model().item(row).setCheckState(state)
        self.update()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() != QEvent.Type.MouseButtonRelease:
            return super().eventFilter(watched, event)
        index = self.view().indexAt(event.position().toPoint())
        if index.isValid():
            self._toggle(index.row())
        return True

    def wheelEvent(self, event: QEvent) -> None:
        event.ignore()

    def paintEvent(self, _event: QPaintEvent) -> None:
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        option.currentText = self._summary()
        painter = QStylePainter(self)
        painter.drawComplexControl(QStyle.ComplexControl.CC_ComboBox, option)
        painter.drawControl(QStyle.ControlElement.CE_ComboBoxLabel, option)

    def _summary(self) -> str:
        letters = [
            translate(title)[0]
            for row, (_name, title) in enumerate(LETTER_STYLES)
            if self._is_checked(row)
        ]
        if len(letters) == len(LETTER_STYLES):
            return translate("Tudo")
        return " ".join(letters) or translate("Estilo")

    def _is_checked(self, row: int) -> bool:
        return self.model().item(row).checkState() == Qt.CheckState.Checked

    def _toggle(self, row: int) -> None:
        self.style_toggled.emit(LETTER_STYLES[row][0], not self._is_checked(row))
