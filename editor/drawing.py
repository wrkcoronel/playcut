from PySide6.QtCore import QPointF, QRectF, QSize, QSizeF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QImageReader, QPainter

from editor.caption import Caption
from editor.fonts import create_caption_font
from editor.output_format import OutputFormat

LONGEST_LOADED_SIDE = 3840
CAPTION_WIDTH = 0.95
CAPTION_FLAGS = (
    Qt.AlignmentFlag.AlignHCenter
    | Qt.TextFlag.TextWordWrap
    | Qt.TextFlag.TextDontClip
)


def read_image(path: str) -> QImage:
    reader = QImageReader(path)
    reader.setAutoTransform(True)
    reader.setDecideFormatFromContent(True)
    size = reader.size()
    if max(size.width(), size.height()) > LONGEST_LOADED_SIDE:
        limit = QSize(LONGEST_LOADED_SIDE, LONGEST_LOADED_SIDE)
        reader.setScaledSize(size.scaled(limit, Qt.AspectRatioMode.KeepAspectRatio))
    return reader.read()


def fit_inside(size: QSizeF, area: QRectF) -> QRectF:
    fitted = size.scaled(area.size(), Qt.AspectRatioMode.KeepAspectRatio)
    result = QRectF(0, 0, fitted.width(), fitted.height())
    result.moveCenter(area.center())
    return result


def draw_picture(painter: QPainter, picture: QImage, area: QRectF) -> None:
    painter.fillRect(area, QColor("#000000"))
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    painter.drawImage(fit_inside(QSizeF(picture.size()), area), picture)


def caption_bounds(caption: Caption, output: OutputFormat) -> QRectF:
    line_area = QRectF(0, 0, output.width * CAPTION_WIDTH, output.height * 100)
    metrics = QFontMetricsF(_font_of(caption, output))
    bounds = metrics.boundingRect(line_area, int(CAPTION_FLAGS), caption.text)
    width = max(bounds.width(), metrics.height())
    height = max(bounds.height(), metrics.height())
    result = QRectF(0, 0, width, height)
    result.moveCenter(QPointF(caption.x * output.width, caption.y * output.height))
    return result


def draw_caption(painter: QPainter, caption: Caption, output: OutputFormat) -> None:
    area = caption_bounds(caption, output)
    side = (output.width * CAPTION_WIDTH - area.width()) / 2
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    painter.setFont(_font_of(caption, output))
    painter.setPen(QColor(caption.color))
    painter.drawText(area.adjusted(-side, 0, side, 0), CAPTION_FLAGS, caption.text)


def render_caption(caption: Caption, output: OutputFormat) -> QImage:
    image = _blank_image(output)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    draw_caption(painter, caption, output)
    painter.end()
    return image


def render_picture(picture: QImage, output: OutputFormat) -> QImage:
    image = _blank_image(output)
    painter = QPainter(image)
    draw_picture(painter, picture, QRectF(image.rect()))
    painter.end()
    return image.convertToFormat(QImage.Format.Format_RGB888)


def _font_of(caption: Caption, output: OutputFormat) -> QFont:
    pixel_size = round(caption.size * output.height)
    return create_caption_font(
        caption.font, pixel_size, caption.bold, caption.italic, caption.underline
    )


def _blank_image(output: OutputFormat) -> QImage:
    image_format = QImage.Format.Format_ARGB32_Premultiplied
    return QImage(output.width, output.height, image_format)
