from collections.abc import Callable

from PySide6.QtGui import QActionGroup
from PySide6.QtWidgets import QMenu, QMenuBar

from editor.language import LANGUAGES, active_language
from editor.settings import (
    IMAGE_SECONDS_CHOICES,
    checks_updates,
    image_seconds,
    save_checks_updates,
    save_image_seconds,
)
from editor.theme import THEMES, Theme, active_theme

MenuItem = tuple[str, str, Callable[[], None]]


def fill_menu_bar(
    menu_bar: QMenuBar, menus: dict[str, tuple[MenuItem | None, ...]]
) -> None:
    for title, items in menus.items():
        menu = menu_bar.addMenu(title)
        for item in items:
            if item is None:
                menu.addSeparator()
                continue
            text, keys, action = item
            menu_action = menu.addAction(f"{text}\t{keys}")
            menu_action.triggered.connect(lambda _checked=False, run=action: run())


def add_settings_menu(
    menu_bar: QMenuBar,
    choose_theme: Callable[[Theme], None],
    choose_language: Callable[[str], None],
) -> None:
    menu = menu_bar.addMenu("Configurações")
    themes = [(theme.title, theme) for theme in THEMES]
    _add_choice_menu(menu, "Tema", themes, active_theme(), choose_theme)
    languages = [(title, language) for language, title in LANGUAGES.items()]
    _add_choice_menu(menu, "Idioma", languages, active_language(), choose_language)
    menu.addSeparator()
    durations = [(f"{seconds} s", seconds) for seconds in IMAGE_SECONDS_CHOICES]
    title = "Duração das imagens novas"
    _add_choice_menu(menu, title, durations, image_seconds(), save_image_seconds)
    updates = menu.addAction("Procurar atualizações ao abrir")
    updates.setCheckable(True)
    updates.setChecked(checks_updates())
    updates.toggled.connect(save_checks_updates)


def _add_choice_menu(
    parent: QMenu,
    title: str,
    choices: list[tuple[str, object]],
    active: object,
    choose: Callable[[object], None],
) -> None:
    menu = parent.addMenu(title)
    group = QActionGroup(menu)
    for text, value in choices:
        action = menu.addAction(text)
        action.setCheckable(True)
        action.setChecked(value == active)
        action.triggered.connect(lambda _checked=False, chosen=value: choose(chosen))
        group.addAction(action)
