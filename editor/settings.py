from PySide6.QtCore import QSettings

IMAGE_SECONDS_CHOICES = (2, 3, 5, 10, 15)
DEFAULT_IMAGE_SECONDS = 5
IMAGE_SECONDS_NAME = "segundos_da_imagem"
CHECK_UPDATES_NAME = "procurar_atualizacoes"


def settings() -> QSettings:
    return QSettings("wrkcoronel", "Playcut")


def image_seconds() -> int:
    seconds = settings().value(IMAGE_SECONDS_NAME, DEFAULT_IMAGE_SECONDS, int)
    return seconds if seconds in IMAGE_SECONDS_CHOICES else DEFAULT_IMAGE_SECONDS


def save_image_seconds(seconds: int) -> None:
    settings().setValue(IMAGE_SECONDS_NAME, seconds)


def checks_updates() -> bool:
    return settings().value(CHECK_UPDATES_NAME, True, bool)


def save_checks_updates(is_on: bool) -> None:
    settings().setValue(CHECK_UPDATES_NAME, is_on)
