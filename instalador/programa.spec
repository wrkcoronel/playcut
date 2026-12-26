import re
from pathlib import Path

PROJECT = Path(SPECPATH).parent
QT_LIBRARIES = {
    "Core", "Gui", "Widgets", "Network", "OpenGL", "Svg",
    "Multimedia", "MultimediaWidgets", "MultimediaQuick",
    "Qml", "QmlMeta", "QmlModels", "QmlWorkerScript", "Quick",
}
QML_FOLDERS = ("QtMultimedia/", "QtQml/", "QtQuick/qmldir", "QtQuick/Window/")


def is_needed(entry):
    name = entry[0].replace("\\", "/")
    library = re.fullmatch(r"PySide6/Qt6(\w+)\.dll", name)
    if library:
        return library[1] in QT_LIBRARIES
    if name.startswith("PySide6/qml/"):
        inside = name.removeprefix("PySide6/qml/")
        is_quick_plugin = re.match(r"QtQuick/[^/]+\.(dll|qmltypes)$", inside)
        return inside.startswith(QML_FOLDERS) or bool(is_quick_plugin)
    if name.startswith("PySide6/translations/"):
        return name.endswith("qtbase_pt_BR.qm")
    return not name.endswith("opengl32sw.dll")


analysis = Analysis(
    [str(PROJECT / "main.py")],
    pathex=[str(PROJECT)],
    datas=[
        (str(PROJECT / "icones" / "programa.ico"), "icones"),
        (str(PROJECT / "LICENCAS.txt"), "."),
        (str(PROJECT / "fontes"), "fontes"),
    ],
    excludes=["tkinter", "PIL", "numpy"],
)
analysis.binaries = [entry for entry in analysis.binaries if is_needed(entry)]
analysis.datas = [entry for entry in analysis.datas if is_needed(entry)]
program = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    exclude_binaries=True,
    name="Playcut",
    console=False,
    icon=str(PROJECT / "icones" / "programa.ico"),
    version=str(PROJECT / "build" / "versao.txt"),
)
COLLECT(program, analysis.binaries, analysis.datas, name="Playcut")
