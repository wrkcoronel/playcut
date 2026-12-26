import ctypes
import sys

from PySide6.QtWidgets import QWidget

NON_CLIENT_ACTIVATE = 0x0086


def redraw_title_bar(window: QWidget) -> None:
    if sys.platform != "win32" or not window.isVisible():
        return
    send_message = ctypes.WinDLL("user32").SendMessageW
    send_message.argtypes = [ctypes.c_void_p] + [ctypes.c_ssize_t] * 3
    is_active = int(window.isActiveWindow())
    for state in (1 - is_active, is_active):
        send_message(int(window.winId()), NON_CLIENT_ACTIVATE, state, 0)
