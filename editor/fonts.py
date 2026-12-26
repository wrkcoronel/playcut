from pathlib import Path

from PySide6.QtGui import QFont, QFontDatabase

FONTS_FOLDER = Path(__file__).resolve().parent.parent / "fontes"

# Lista e ordem da caixa de texto do Power BI Desktop. As DIN são arquivos internos
# do Power BI; a Bahnschrift é o desenho DIN que vem no Windows.
POWER_BI_FONTS = {
    "Arial": "Arial",
    "Arial Black": "Arial Black",
    "Arial Unicode MS": "Arial Unicode MS",
    "Calibri": "Calibri",
    "Cambria": "Cambria",
    "Cambria Math": "Cambria Math",
    "Candara": "Candara",
    "Comic Sans MS": "Comic Sans MS",
    "Consolas": "Consolas",
    "Constantia": "Constantia",
    "Corbel": "Corbel",
    "Courier New": "Courier New",
    "DIN": "Bahnschrift",
    "DIN Light": "Bahnschrift Light",
    "Georgia": "Georgia",
    "Lucida Sans Unicode": "Lucida Sans Unicode",
    "Segoe (Bold)": "Segoe UI",
    "Segoe UI": "Segoe UI",
    "Segoe UI Light": "Segoe UI Light",
    "Segoe UI Semibold": "Segoe UI Semibold",
    "Symbol": "Symbol",
    "Tahoma": "Tahoma",
    "Times New Roman": "Times New Roman",
    "Trebuchet MS": "Trebuchet MS",
    "Verdana": "Verdana",
    "Wingdings": "Wingdings",
}
BUNDLED_FONTS = (
    "Archivo Black",
    "Della Respira",
    "Homemade Apple",
    "Meow Script",
    "Pinyon Script",
    "Tiny5",
)
# Fontes pagas ou sem licença clara: só aparecem quando estão instaladas no Windows.
OPTIONAL_FONTS = {
    "Amoresa": ("Amoresa",),
    "Anaktoria": ("Anaktoria",),
    "Architype Fodor": ("Architype Fodor",),
    "Celandine": ("Celandine",),
    "Cooper BT": ("Cooper BT", "Cooper Lt BT", "Cooper Md BT"),
    "Kamasunday": ("Kamasunday",),
    "Keratine": ("Keratine",),
    "Larios Script": ("Larios",),
    "Lavonia Classy": ("Lavonia",),
    "Low Def": ("Low Def",),
    "Moonlight": ("Moonlight",),
    "Park Avenue Script": ("Park Avenue", "ParkAvenue"),
    "Retropix": ("Retropix",),
    "Slight": ("Slight",),
    "Sugar Pie": ("Sugar Pie",),
    "Superdario": ("Superdario", "Super Dario"),
    "Telegraph": ("Telegraf", "Telegraph"),
    "The Seasons": ("The Seasons",),
    "The Youngest": ("The Youngest",),
    "Uplift": ("Uplift",),
}
SYMBOL_FONTS = ("Symbol", "Wingdings")
ALWAYS_BOLD_FONTS = ("Segoe (Bold)",)
FALLBACK_FAMILY = "Arial"


def load_bundled_fonts() -> None:
    for path in sorted(FONTS_FOLDER.glob("*.ttf")):
        QFontDatabase.addApplicationFont(str(path))


def font_groups() -> tuple[tuple[str, ...], ...]:
    installed = tuple(name for name in OPTIONAL_FONTS if _find_optional(name))
    return tuple(POWER_BI_FONTS), BUNDLED_FONTS + installed


def create_caption_font(
    name: str,
    pixel_size: int,
    bold: bool = False,
    italic: bool = False,
    underline: bool = False,
) -> QFont:
    family = POWER_BI_FONTS.get(name) or _find_optional(name) or name
    if not QFontDatabase.hasFamily(family):
        family = FALLBACK_FAMILY
    font = QFont(family)
    font.setPixelSize(max(1, pixel_size))
    if bold or name in ALWAYS_BOLD_FONTS:
        font.setBold(True)
    font.setItalic(italic)
    font.setUnderline(underline)
    font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    return font


def _find_optional(name: str) -> str:
    beginnings = tuple(start.lower() for start in OPTIONAL_FONTS.get(name, ()))
    if not beginnings:
        return ""
    families = QFontDatabase.families()
    return next((one for one in families if one.lower().startswith(beginnings)), "")
