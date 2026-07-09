import ctypes
import time

from PIL import Image, ImageGrab
import win32api
import win32con
import win32gui
import win32process
import win32ui


WINDOW_TITLE_KEYWORDS = ("雷神", "leishen", "leigod")
PROCESS_PATH_KEYWORDS = ("leishen", "leigod")
HELPER_TITLE = "leishen timer helper"
CHINESE_LEISHEN = "\u96f7\u795e"
WINDOW_TITLE_KEYWORDS = (CHINESE_LEISHEN, "leishen", "leigod")
SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79
_DPI_AWARENESS_SET = False


def _enable_dpi_awareness() -> None:
    global _DPI_AWARENESS_SET
    if _DPI_AWARENESS_SET:
        return

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
    _DPI_AWARENESS_SET = True


def _is_visible_window(hwnd: int) -> bool:
    if not win32gui.IsWindowVisible(hwnd):
        return False
    left, top, right, bottom = win32gui.GetWindowRect(hwnd)
    return (right - left) >= 500 and (bottom - top) >= 300


def _window_process_path(hwnd: int) -> str:
    try:
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        handle = win32api.OpenProcess(
            win32con.PROCESS_QUERY_INFORMATION | win32con.PROCESS_VM_READ,
            False,
            pid,
        )
        try:
            return win32process.GetModuleFileNameEx(handle, 0).lower()
        finally:
            win32api.CloseHandle(handle)
    except Exception:
        return ""


def _looks_like_leishen_window(title: str, process_path: str) -> bool:
    normalized_title = title.lower()
    normalized_path = process_path.lower()

    if normalized_title == HELPER_TITLE:
        return False
    if any(keyword in normalized_title for keyword in WINDOW_TITLE_KEYWORDS):
        return True
    return any(keyword in normalized_path for keyword in PROCESS_PATH_KEYWORDS)


def _looks_like_leishen_taskbar_button(name: str) -> bool:
    normalized = name.lower()
    if HELPER_TITLE in normalized:
        return False
    return "leigod" in normalized or "leishen" in normalized or CHINESE_LEISHEN in name


WindowCandidate = tuple[int, tuple[int, int, int, int], bool]


def _select_best_window(candidates: list[WindowCandidate]) -> int | None:
    if not candidates:
        return None

    normal_candidates = [candidate for candidate in candidates if not candidate[2]]
    pool = normal_candidates or candidates

    def area(candidate: WindowCandidate) -> int:
        _hwnd, rect, _is_hidden = candidate
        left, top, right, bottom = rect
        return max(0, right - left) * max(0, bottom - top)

    return max(pool, key=area)[0]


def _is_hidden_or_minimized(rect: tuple[int, int, int, int]) -> bool:
    left, top, right, bottom = rect
    return left <= -30000 or top <= -30000 or right <= 0 or bottom <= 0


def find_leishen_window() -> int | None:
    matches: list[WindowCandidate] = []

    def collect(hwnd: int, _extra: object) -> None:
        if not win32gui.IsWindowVisible(hwnd):
            return
        rect = win32gui.GetWindowRect(hwnd)
        title = win32gui.GetWindowText(hwnd).lower()
        process_path = _window_process_path(hwnd)
        if _looks_like_leishen_window(title, process_path):
            is_hidden = _is_hidden_or_minimized(rect)
            if is_hidden or _is_visible_window(hwnd):
                matches.append((hwnd, rect, is_hidden))

    win32gui.EnumWindows(collect, None)
    return _select_best_window(matches)


def activate_window(hwnd: int) -> None:
    if win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    else:
        win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
    try:
        win32gui.SetForegroundWindow(hwnd)
    except Exception:
        pass
    time.sleep(0.4)
    if _is_hidden_or_minimized(win32gui.GetWindowRect(hwnd)):
        _open_leishen_from_taskbar()
        time.sleep(0.8)


def _open_leishen_from_taskbar() -> bool:
    try:
        from pywinauto import Desktop
    except Exception:
        return False

    try:
        desktop = Desktop(backend="uia")
        for window in desktop.windows():
            for control in window.descendants():
                name = control.element_info.name or control.window_text() or ""
                if not _looks_like_leishen_taskbar_button(name):
                    continue
                try:
                    control.click_input()
                except Exception:
                    control.invoke()
                return True
    except Exception:
        return False
    return False


def _capture_full_window(hwnd: int, rect: tuple[int, int, int, int]) -> Image.Image:
    left, top, right, bottom = rect
    width = right - left
    height = bottom - top
    if width <= 0 or height <= 0:
        raise RuntimeError("window has invalid size")

    window_dc = win32gui.GetWindowDC(hwnd)
    source_dc = win32ui.CreateDCFromHandle(window_dc)
    memory_dc = source_dc.CreateCompatibleDC()
    bitmap = win32ui.CreateBitmap()
    bitmap.CreateCompatibleBitmap(source_dc, width, height)
    memory_dc.SelectObject(bitmap)

    try:
        result = win32gui.PrintWindow(hwnd, memory_dc.GetSafeHdc(), 2)
        if result != 1:
            raise RuntimeError("PrintWindow failed")
        bitmap_info = bitmap.GetInfo()
        bitmap_bits = bitmap.GetBitmapBits(True)
        return Image.frombuffer(
            "RGB",
            (bitmap_info["bmWidth"], bitmap_info["bmHeight"]),
            bitmap_bits,
            "raw",
            "BGRX",
            0,
            1,
        ).copy()
    finally:
        win32gui.DeleteObject(bitmap.GetHandle())
        memory_dc.DeleteDC()
        source_dc.DeleteDC()
        win32gui.ReleaseDC(hwnd, window_dc)


def _capture_screen_rect(rect: tuple[int, int, int, int]) -> Image.Image:
    return ImageGrab.grab(bbox=rect)


def _capture_all_screens(grabber=ImageGrab.grab) -> Image.Image:
    return grabber(all_screens=True)


def _virtual_screen_rect_from_metrics(get_metric) -> tuple[int, int, int, int]:
    left = get_metric(SM_XVIRTUALSCREEN)
    top = get_metric(SM_YVIRTUALSCREEN)
    width = get_metric(SM_CXVIRTUALSCREEN)
    height = get_metric(SM_CYVIRTUALSCREEN)
    return (left, top, left + width, top + height)


def _virtual_screen_rect() -> tuple[int, int, int, int]:
    _enable_dpi_awareness()
    return _virtual_screen_rect_from_metrics(win32api.GetSystemMetrics)


def capture_full_screen() -> tuple[Image.Image, tuple[int, int]]:
    left, top, _right, _bottom = _virtual_screen_rect()
    image = _capture_all_screens()
    return image, (left, top)


def _capture_with_fallback(
    hwnd: int,
    rect: tuple[int, int, int, int],
    full_capture=_capture_full_window,
    screen_capture=_capture_screen_rect,
) -> Image.Image:
    try:
        return full_capture(hwnd, rect)
    except Exception:
        return screen_capture(rect)


def capture_window(hwnd: int) -> tuple[Image.Image, tuple[int, int]]:
    return capture_full_screen()


def click_screen_position(x: int, y: int) -> None:
    win32api.SetCursorPos((x, y))
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, x, y, 0, 0)
    time.sleep(0.05)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, x, y, 0, 0)
