import os
import subprocess
import sys
from pathlib import Path

INSTALLER_FOLDER = Path(__file__).resolve().parent
PROJECT = INSTALLER_FOLDER.parent
sys.path.insert(0, str(PROJECT))

from editor import VERSION

DEFAULT_INNO = Path(os.environ["LOCALAPPDATA"], "Programs/Inno Setup 6/ISCC.exe")
INNO = os.environ.get("ISCC", str(DEFAULT_INNO))

VERSION_REPORT = """VSVersionInfo(
  ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}),
  kids=[
    StringFileInfo([StringTable("041604B0", [
      StringStruct("ProductName", "Editor de Vídeo"),
      StringStruct("FileDescription", "Editor de Vídeo"),
      StringStruct("FileVersion", "{version}"),
      StringStruct("ProductVersion", "{version}"),
    ])]),
    VarFileInfo([VarStruct("Translation", [1046, 1200])]),
  ],
)
"""


def write_version_report() -> None:
    numbers = tuple(int(part) for part in VERSION.split(".")) + (0,)
    report = VERSION_REPORT.format(numbers=numbers, version=VERSION)
    build_folder = PROJECT / "build"
    build_folder.mkdir(exist_ok=True)
    (build_folder / "versao.txt").write_text(report, encoding="utf-8")


def run(*command: str) -> None:
    subprocess.run(command, cwd=PROJECT, check=True)


def main() -> None:
    if len(sys.argv) > 1:
        run(sys.executable, "icones/gerar.py", sys.argv[1])
    write_version_report()
    spec = "instalador/programa.spec"
    run(sys.executable, "-m", "PyInstaller", "--noconfirm", "--log-level", "WARN", spec)
    run(INNO, "/Qp", f"/DVersao={VERSION}", "instalador/instalador.iss")
    print(f"Pronto: {PROJECT / 'dist' / 'Editor-de-Video-Setup.exe'}")


if __name__ == "__main__":
    main()
