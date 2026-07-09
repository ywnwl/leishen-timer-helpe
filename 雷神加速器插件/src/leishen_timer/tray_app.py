import threading
import time

import win32api
import win32con
import win32gui

from leishen_timer.pause_action import pause_leishen
from leishen_timer.timer_state import CountdownState, PRESETS_SECONDS


APP_NAME = "Leishen Timer Helper"
WM_TRAY = win32con.WM_USER + 20
ID_PAUSE_NOW = 1001
ID_TIMER_30M = 1002
ID_TIMER_1H = 1003
ID_TIMER_2H = 1004
ID_CANCEL = 1005
ID_EXIT = 1006


class TrayApp:
    def __init__(self) -> None:
        self.hwnd: int | None = None
        self.icon_handle: int | None = None
        self.timer_state = CountdownState()
        self.timer: threading.Timer | None = None

    def run(self) -> None:
        self._create_window()
        self._add_tray_icon()
        self.notify("雷神定时暂停助手已启动。")
        win32gui.PumpMessages()

    def _create_window(self) -> None:
        message_map = {
            win32con.WM_DESTROY: self._on_destroy,
            win32con.WM_COMMAND: self._on_command,
            win32con.WM_QUERYENDSESSION: self._on_query_end_session,
            WM_TRAY: self._on_tray,
        }
        wc = win32gui.WNDCLASS()
        wc.hInstance = win32api.GetModuleHandle(None)
        wc.lpszClassName = APP_NAME
        wc.lpfnWndProc = message_map
        class_atom = win32gui.RegisterClass(wc)
        self.hwnd = win32gui.CreateWindow(
            class_atom,
            APP_NAME,
            0,
            0,
            0,
            win32con.CW_USEDEFAULT,
            win32con.CW_USEDEFAULT,
            0,
            0,
            wc.hInstance,
            None,
        )

    def _add_tray_icon(self) -> None:
        if self.hwnd is None:
            raise RuntimeError("window is not created")
        self.icon_handle = win32gui.LoadIcon(0, win32con.IDI_APPLICATION)
        flags = win32gui.NIF_ICON | win32gui.NIF_MESSAGE | win32gui.NIF_TIP
        nid = (self.hwnd, 0, flags, WM_TRAY, self.icon_handle, APP_NAME)
        win32gui.Shell_NotifyIcon(win32gui.NIM_ADD, nid)

    def _on_tray(self, hwnd: int, msg: int, wparam: int, lparam: int) -> int:
        if lparam == win32con.WM_RBUTTONUP:
            self._show_menu()
        elif lparam == win32con.WM_LBUTTONDBLCLK:
            self._pause_now()
        return 0

    def _show_menu(self) -> None:
        if self.hwnd is None:
            return

        menu = win32gui.CreatePopupMenu()
        try:
            win32gui.AppendMenu(menu, win32con.MF_STRING, ID_PAUSE_NOW, "立即暂停")
            win32gui.AppendMenu(menu, win32con.MF_SEPARATOR, 0, "")
            win32gui.AppendMenu(menu, win32con.MF_STRING, ID_TIMER_30M, "30 分钟后暂停")
            win32gui.AppendMenu(menu, win32con.MF_STRING, ID_TIMER_1H, "1 小时后暂停")
            win32gui.AppendMenu(menu, win32con.MF_STRING, ID_TIMER_2H, "2 小时后暂停")
            win32gui.AppendMenu(menu, win32con.MF_STRING, ID_CANCEL, "取消定时")
            win32gui.AppendMenu(menu, win32con.MF_SEPARATOR, 0, "")
            win32gui.AppendMenu(menu, win32con.MF_STRING, ID_EXIT, "退出")

            x, y = win32gui.GetCursorPos()
            win32gui.SetForegroundWindow(self.hwnd)
            win32gui.TrackPopupMenu(menu, win32con.TPM_LEFTALIGN, x, y, 0, self.hwnd, None)
            win32gui.PostMessage(self.hwnd, win32con.WM_NULL, 0, 0)
        finally:
            win32gui.DestroyMenu(menu)

    def _on_command(self, hwnd: int, msg: int, wparam: int, lparam: int) -> int:
        command_id = wparam & 0xFFFF
        if command_id == ID_PAUSE_NOW:
            self._pause_now()
        elif command_id == ID_TIMER_30M:
            self._start_timer("30m")
        elif command_id == ID_TIMER_1H:
            self._start_timer("1h")
        elif command_id == ID_TIMER_2H:
            self._start_timer("2h")
        elif command_id == ID_CANCEL:
            self._cancel_timer()
        elif command_id == ID_EXIT:
            self._exit()
        return 0

    def _start_timer(self, preset: str) -> None:
        seconds = PRESETS_SECONDS[preset]
        self._cancel_timer(show_notice=False)
        self.timer_state.start(seconds, now=time.time())
        self.timer = threading.Timer(seconds, self._timer_expired)
        self.timer.daemon = True
        self.timer.start()
        self.notify(f"已设置 {seconds // 60} 分钟后暂停时长。")

    def _timer_expired(self) -> None:
        self.timer_state.cancel()
        self.timer = None
        self._pause_now()

    def _cancel_timer(self, show_notice: bool = True) -> None:
        if self.timer is not None:
            self.timer.cancel()
            self.timer = None
        self.timer_state.cancel()
        if show_notice:
            self.notify("已取消定时暂停。")

    def _pause_now(self) -> None:
        result = pause_leishen()
        self.notify(result.message)

    def notify(self, message: str) -> None:
        if self.hwnd is None or self.icon_handle is None:
            return
        flags = win32gui.NIF_INFO
        nid = (
            self.hwnd,
            0,
            flags,
            WM_TRAY,
            self.icon_handle,
            APP_NAME,
            message,
            2000,
            APP_NAME,
        )
        win32gui.Shell_NotifyIcon(win32gui.NIM_MODIFY, nid)

    def _on_query_end_session(self, hwnd: int, msg: int, wparam: int, lparam: int) -> int:
        self._pause_now()
        return 1

    def _exit(self) -> None:
        self._cancel_timer(show_notice=False)
        self._pause_now()
        if self.hwnd is not None:
            win32gui.DestroyWindow(self.hwnd)

    def _on_destroy(self, hwnd: int, msg: int, wparam: int, lparam: int) -> int:
        if self.hwnd is not None:
            win32gui.Shell_NotifyIcon(win32gui.NIM_DELETE, (self.hwnd, 0))
        win32gui.PostQuitMessage(0)
        return 0


def run() -> None:
    TrayApp().run()
