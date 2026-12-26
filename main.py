import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from editor.fonts import load_bundled_fonts
from editor.language import load_language
from editor.opening import Opening
from editor.settings import checks_updates
from editor.theme import load_theme
from editor.update_dialogs import UpdateDialogs
from editor.updater import Updater
from editor.window import EditorWindow

ICON_PATH = Path(__file__).resolve().parent / "icones" / "programa.ico"


def main() -> int:
    application = QApplication(sys.argv)
    application.setStyle("Fusion")
    load_theme()
    load_language()
    load_bundled_fonts()
    icon = QIcon(str(ICON_PATH))
    application.setWindowIcon(icon)
    window = EditorWindow()
    opening = Opening(window, icon)
    opening.finished.connect(lambda: window.add_files(sys.argv[1:]))
    if getattr(sys, "frozen", False) and checks_updates():
        updater = Updater(window)
        UpdateDialogs(window, updater)
        opening.finished.connect(updater.check)
    window.show()
    opening.play()
    return application.exec()


if __name__ == "__main__":
    sys.exit(main())
