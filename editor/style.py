from PySide6.QtGui import QFont

from editor.theme import Theme


def create_style_sheet(theme: Theme) -> str:
    return f"""
* {{ color: {theme.text}; border: none; border-radius: 0; }}
QMainWindow, QDialog, QMessageBox, #page, #preview, #emptyPage {{
    background: {theme.background};
}}
#panelTitle {{ background: {theme.block}; padding: 5px 8px; }}
#muted {{ color: {theme.muted}; }}
QMenuBar {{ background: {theme.background}; padding: 2px 4px; }}
QMenuBar::item {{ background: {theme.background}; padding: 4px 9px; }}
QMenuBar::item:selected, QMenu::item:selected {{
    background: {theme.text}; color: {theme.background};
}}
QMenu {{ background: {theme.block}; padding: 2px; }}
QMenu::item {{ padding: 5px 26px 5px 14px; }}
QMenu::item:disabled {{ color: {theme.disabled}; }}
QMenu::separator {{ height: 1px; background: {theme.hover}; margin: 3px 6px; }}
QPushButton {{ background: {theme.block}; padding: 0 14px; min-height: 26px; }}
QPushButton:hover {{ background: {theme.hover}; }}
QPushButton:pressed {{ background: {theme.text}; color: {theme.background}; }}
QPushButton:disabled {{ color: {theme.disabled}; }}
QPushButton[kind="transport"] {{ padding: 0; min-width: 44px; max-width: 44px; }}
QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background: {theme.block}; padding: 0 6px; min-height: 26px;
    selection-background-color: {theme.selected};
    selection-color: {theme.selected_text};
}}
QPlainTextEdit {{ padding: 2px; }}
QPlainTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    background: {theme.hover};
}}
QComboBox {{ combobox-popup: 0; }}
QComboBox:hover {{ background: {theme.hover}; }}
QComboBox QAbstractItemView {{
    background: {theme.block};
    selection-background-color: {theme.selected};
    selection-color: {theme.selected_text};
}}
QScrollBar:vertical {{ background: {theme.block}; width: 12px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {theme.muted}; min-height: 30px; }}
QSlider {{ min-height: 22px; background: transparent; }}
QSlider::groove:horizontal {{ height: 2px; background: {theme.hover}; }}
QSlider::handle:horizontal {{
    background: {theme.accent}; width: 9px; height: 20px; margin: -9px 0;
}}
QSlider::handle:horizontal:hover {{ background: {theme.selected}; }}
QSlider::handle:horizontal:disabled {{ background: {theme.hover}; }}
QProgressBar {{ background: {theme.block}; max-height: 14px; min-height: 14px; }}
QProgressBar::chunk {{ background: {theme.accent}; width: 8px; margin: 2px 1px; }}
QScrollArea, #timeline {{ background: {theme.background}; }}
QScrollBar:horizontal {{ background: {theme.block}; height: 12px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: {theme.muted}; min-width: 40px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: {theme.block}; }}
QToolTip {{ background: {theme.text}; color: {theme.background}; padding: 3px; }}
"""


def create_font(pixel_size: int = 13, family: str = "Tahoma") -> QFont:
    font = QFont(family)
    font.setPixelSize(pixel_size)
    font.setStyleStrategy(QFont.StyleStrategy.NoAntialias)
    return font
