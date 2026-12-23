import sys
from pathlib import Path

from PySide6.QtCore import QLibraryInfo, QLocale, Qt, QTranslator
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from editor.opening import Opening
from editor.window import EditorWindow

ICON_PATH = Path(__file__).resolve().parent / "icones" / "programa.ico"


def main() -> int:
    application = QApplication(sys.argv)
    application.setStyle("Fusion")
    application.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    icon = QIcon(str(ICON_PATH))
    application.setWindowIcon(icon)
    translator = QTranslator(application)
    translations = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if translator.load(QLocale("pt_BR"), "qtbase", "_", translations):
        application.installTranslator(translator)
    window = EditorWindow()
    opening = Opening(window, icon)
    opening.finished.connect(lambda: window.add_files(sys.argv[1:]))
    window.show()
    opening.play()
    return application.exec()


if __name__ == "__main__":
    sys.exit(main())
