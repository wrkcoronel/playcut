from PySide6.QtGui import QFont

BLACK = "#000000"
BLOCK = "#1c1c1c"
BLOCK_HOVER = "#333333"
TEXT = "#d4d4d4"
MUTED = "#808080"
DISABLED = "#555555"
WHITE = "#ffffff"
PLAYHEAD = "#ff0000"
WAVE = "#00d050"

STYLE_SHEET = f"""
* {{ color: {TEXT}; border: none; border-radius: 0; }}
QMainWindow, QDialog, QMessageBox, #page, #preview, #emptyPage {{
    background: {BLACK};
}}
#panelTitle {{ background: {BLOCK}; padding: 5px 8px; }}
#muted {{ color: {MUTED}; }}
QMenuBar {{ background: {BLACK}; padding: 2px 4px; }}
QMenuBar::item {{ background: {BLACK}; padding: 4px 9px; }}
QMenuBar::item:selected, QMenu::item:selected {{
    background: {TEXT}; color: {BLACK};
}}
QMenu {{ background: {BLOCK}; padding: 2px; }}
QMenu::item {{ padding: 5px 26px 5px 14px; }}
QMenu::item:disabled {{ color: {DISABLED}; }}
QMenu::separator {{ height: 1px; background: {BLOCK_HOVER}; margin: 3px 6px; }}
QPushButton {{ background: {BLOCK}; padding: 0 14px; min-height: 26px; }}
QPushButton:hover {{ background: {BLOCK_HOVER}; }}
QPushButton:pressed {{ background: {TEXT}; color: {BLACK}; }}
QPushButton:disabled {{ color: {DISABLED}; }}
QPushButton[kind="transport"] {{ padding: 0; min-width: 44px; max-width: 44px; }}
QSlider {{ min-height: 22px; background: transparent; }}
QSlider::groove:horizontal {{ height: 2px; background: {BLOCK_HOVER}; }}
QSlider::handle:horizontal {{
    background: {TEXT}; width: 9px; height: 20px; margin: -9px 0;
}}
QSlider::handle:horizontal:hover {{ background: {WHITE}; }}
QSlider::handle:horizontal:disabled {{ background: {BLOCK_HOVER}; }}
QProgressBar {{ background: {BLOCK}; max-height: 14px; min-height: 14px; }}
QProgressBar::chunk {{ background: {TEXT}; width: 8px; margin: 2px 1px; }}
QScrollArea, #timeline {{ background: {BLACK}; }}
QScrollBar:horizontal {{ background: {BLOCK}; height: 12px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: {MUTED}; min-width: 40px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: {BLOCK}; }}
QToolTip {{ background: {TEXT}; color: {BLACK}; padding: 3px; }}
"""


def create_font(pixel_size: int = 13, family: str = "Tahoma") -> QFont:
    font = QFont(family)
    font.setPixelSize(pixel_size)
    font.setStyleStrategy(QFont.StyleStrategy.NoAntialias)
    return font
