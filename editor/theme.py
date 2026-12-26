from dataclasses import dataclass

from editor.settings import settings

SETTING_NAME = "tema"


@dataclass(frozen=True)
class Theme:
    key: str
    title: str
    is_dark: bool
    background: str
    block: str
    hover: str
    text: str
    muted: str
    disabled: str
    accent: str
    track: str
    wave: str
    playhead: str
    selected: str
    selected_text: str
    clip_text: str
    clip_colors: tuple[str, ...]


BLACK_THEME = Theme(
    key="preto",
    title="Preto",
    is_dark=True,
    background="#000000",
    block="#1c1c1c",
    hover="#333333",
    text="#d4d4d4",
    muted="#808080",
    disabled="#555555",
    accent="#d4d4d4",
    track="#0d0d0d",
    wave="#00d050",
    playhead="#ff0000",
    selected="#ffffff",
    selected_text="#000000",
    clip_text="#ffffff",
    clip_colors=("#006a6a", "#6a6a00", "#6a006a", "#00408a", "#8a2a00"),
)
PAPER_THEME = Theme(
    key="papel",
    title="Tinta no papel",
    is_dark=False,
    background="#fff3dc",
    block="#f0dcb6",
    hover="#e4c995",
    text="#14161c",
    muted="#6f5f43",
    disabled="#b39f7a",
    accent="#f0383b",
    track="#f8e8c9",
    wave="#14161c",
    playhead="#f0383b",
    selected="#14161c",
    selected_text="#fff3dc",
    clip_text="#14161c",
    clip_colors=("#eab868", "#b5cf9c", "#a3c8d8", "#f0a898", "#cfb4dc"),
)
THEMES = (BLACK_THEME, PAPER_THEME)

_active = BLACK_THEME


def active_theme() -> Theme:
    return _active


def use_theme(theme: Theme) -> None:
    global _active
    _active = theme


def load_theme() -> None:
    saved_key = settings().value(SETTING_NAME, BLACK_THEME.key)
    for theme in THEMES:
        if theme.key == saved_key:
            use_theme(theme)


def save_theme() -> None:
    settings().setValue(SETTING_NAME, _active.key)
