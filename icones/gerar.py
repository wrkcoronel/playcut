import io
import sys
from pathlib import Path

from desenhos_tesoura_play import ICONS, svg
from PIL import Image
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

FOLDER = Path(__file__).parent
LARGEST_SMALL_SIZE = 32
ICO_SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def render(number: int, size: int) -> Image.Image:
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    drawing = svg(number, is_small=size <= LARGEST_SMALL_SIZE)
    QSvgRenderer(QByteArray(drawing.encode())).render(painter)
    painter.end()
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return Image.open(io.BytesIO(bytes(buffer.data()))).convert("RGBA")


def save_program_icon(number: int) -> None:
    images = [render(number, size) for size in ICO_SIZES]
    images[-1].save(
        FOLDER / "programa.ico",
        sizes=[(size, size) for size in ICO_SIZES],
        append_images=images[:-1],
    )
    images[-1].save(FOLDER / "programa.png")


if __name__ == "__main__":
    chosen_number = int(sys.argv[1])
    save_program_icon(chosen_number)
    print(f"Ícone {chosen_number}: {ICONS[chosen_number - 1][0]}")
