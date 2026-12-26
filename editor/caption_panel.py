from PySide6.QtCore import QSignalBlocker, Qt, Signal
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QColorDialog,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from editor.caption import Caption
from editor.fonts import SYMBOL_FONTS, create_caption_font, font_groups
from editor.language import translate
from editor.letter_style_box import LetterStyleBox
from editor.widgets import create_button, create_label, create_seconds_box

# Pontos na página padrão do Power BI, que tem 720 pixels (540 pontos) de altura.
PAGE_HEIGHT_POINTS = 540
MINIMUM_SIZE_POINTS = 8
MAXIMUM_SIZE_POINTS = 270
SIZE_CHOICES = (
    8, 9, 10, 11, 12, 14, 16, 18, 20, 24, 28, 32, 36, 40, 42, 44, 54, 60, 66, 72,
    80, 88, 96, 120, 150, 200, 270,
)
SIZE_BOX_WIDTH = 56
STYLE_BOX_WIDTH = 64
FONT_LIST_WIDTH = 230
VISIBLE_CHOICES = 10
MAXIMUM_SECONDS = 86400
FONT_SAMPLE_PIXELS = 17


class CaptionPanel(QFrame):
    changed = Signal(str, object)
    group_ended = Signal()
    start_here_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._color = "#ffffff"
        self._text = QPlainTextEdit()
        self._text.setFixedHeight(66)
        self._text.setAccessibleName("Texto")
        self._text.setTabChangesFocus(True)
        self._text.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self._text.textChanged.connect(
            lambda: self.changed.emit("text", self._text.toPlainText())
        )
        self._font = self._create_font_box()
        self._points = 0
        self._size = self._create_size_box()
        self._color_button = QPushButton()
        self._color_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._color_button.setAccessibleName("Cor do texto")
        self._color_button.clicked.connect(self._choose_color)
        self._styles = LetterStyleBox()
        self._styles.setFixedWidth(STYLE_BOX_WIDTH)
        self._styles.style_toggled.connect(
            lambda name, is_on: self.changed.emit(name, is_on)
        )
        self._start = create_seconds_box("Começo do texto", 0, MAXIMUM_SECONDS)
        self._start.valueChanged.connect(
            lambda seconds: self.changed.emit("start", seconds)
        )
        self._duration = create_seconds_box("Duração do texto", 0.1, MAXIMUM_SECONDS)
        self._duration.valueChanged.connect(
            lambda seconds: self.changed.emit("duration", seconds)
        )
        self._build_layout()

    def show_caption(self, caption: Caption) -> None:
        widgets = (
            self._text,
            self._font,
            self._size,
            self._start,
            self._duration,
        )
        blockers = [QSignalBlocker(widget) for widget in widgets]
        if self._text.toPlainText() != caption.text:
            self._text.setPlainText(caption.text)
        self._font.setCurrentIndex(self._font.findText(caption.font))
        self._points = round(caption.size * PAGE_HEIGHT_POINTS)
        self._size.setCurrentIndex(self._size.findText(str(self._points)))
        self._size.setEditText(str(self._points))
        self._start.setValue(caption.start)
        self._duration.setValue(caption.duration)
        del blockers
        self._styles.show_styles(
            bold=caption.bold, italic=caption.italic, underline=caption.underline
        )
        self._color = caption.color
        self._color_button.setStyleSheet(f"background: {caption.color};")

    def edit_text(self) -> None:
        self._text.setFocus()
        self._text.selectAll()

    def _build_layout(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self._text)
        font_row = QHBoxLayout()
        font_row.setSpacing(4)
        font_row.addWidget(self._font, 1)
        font_row.addWidget(self._size)
        font_row.addWidget(self._styles)
        layout.addLayout(font_row)
        grid = QGridLayout()
        grid.setVerticalSpacing(4)
        grid.setColumnStretch(1, 1)
        rows = (
            ("Cor", self._color_button),
            ("Começa em", self._start),
            ("Duração", self._duration),
        )
        for row, (name, widget) in enumerate(rows):
            grid.addWidget(create_label(name, "muted"), row, 0)
            grid.addWidget(widget, row, 1)
        layout.addLayout(grid)
        explanation = "O texto aparece a partir do ponto em que o vídeo está parado"
        start_button = create_button(
            self.start_here_requested.emit,
            "Começar na linha vermelha",
            tooltip=explanation,
        )
        layout.addWidget(start_button)
        layout.addStretch()

    def _create_size_box(self) -> QComboBox:
        box = QComboBox()
        box.setEditable(True)
        box.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        box.setCompleter(None)
        box.setFixedWidth(SIZE_BOX_WIDTH)
        box.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        box.setAccessibleName("Tamanho do texto")
        box.setToolTip("Tamanho do texto")
        box.setMaxVisibleItems(VISIBLE_CHOICES)
        box.view().setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        box.addItems([str(points) for points in SIZE_CHOICES])
        box.activated.connect(self._choose_size)
        box.lineEdit().editingFinished.connect(self._change_size)
        box.lineEdit().returnPressed.connect(box.clearFocus)
        return box

    def _choose_size(self, index: int) -> None:
        self._size.setEditText(self._size.itemText(index))
        self._change_size()
        self._size.clearFocus()

    def _change_size(self) -> None:
        text = self._size.currentText().strip()
        typed = int(text) if text.isdecimal() else self._points
        points = max(MINIMUM_SIZE_POINTS, min(typed, MAXIMUM_SIZE_POINTS))
        self._size.setEditText(str(points))
        if points != self._points:
            self.changed.emit("size", points / PAGE_HEIGHT_POINTS)
            self.group_ended.emit()

    def _create_font_box(self) -> QComboBox:
        box = QComboBox()
        box.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        box.setAccessibleName("Fonte")
        box.setMaxVisibleItems(VISIBLE_CHOICES)
        box.view().setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        box.setMinimumContentsLength(1)
        box.view().setMinimumWidth(FONT_LIST_WIDTH)
        for group in font_groups():
            if box.count():
                box.insertSeparator(box.count())
            for name in group:
                box.addItem(name)
                if name not in SYMBOL_FONTS:
                    sample: QFont = create_caption_font(name, FONT_SAMPLE_PIXELS)
                    box.setItemData(
                        box.count() - 1, sample, Qt.ItemDataRole.FontRole
                    )
        box.currentTextChanged.connect(lambda name: self.changed.emit("font", name))
        return box

    def _choose_color(self) -> None:
        title = translate("Cor do texto")
        color = QColorDialog.getColor(QColor(self._color), self, title)
        if color.isValid():
            self.changed.emit("color", color.name())
