"""Optional Windows integration for sharp drawing and a dark title bar."""

import sys

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes


def enable_dpi_awareness() -> None:
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except AttributeError:
        ctypes.windll.user32.SetProcessDPIAware()


def system_scale() -> float:
    if sys.platform == "win32":
        try:
            dpi = ctypes.windll.user32.GetDpiForSystem()
            if dpi:
                return dpi / 96
        except AttributeError:
            pass
    return 1.0


def dark_title_bar(window_id: int) -> None:
    if sys.platform != "win32":
        return
    user = ctypes.windll.user32
    user.GetAncestor.argtypes = (wintypes.HWND, wintypes.UINT)
    user.GetAncestor.restype = wintypes.HWND
    window = user.GetAncestor(window_id, 2)
    enabled = ctypes.c_int(1)
    if window:
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            wintypes.HWND(window), 20, ctypes.byref(enabled), ctypes.sizeof(enabled),
        )
