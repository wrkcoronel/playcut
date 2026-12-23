from collections.abc import Callable

from PySide6.QtWidgets import QMenuBar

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
