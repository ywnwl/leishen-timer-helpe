# Leishen Timer Tray Helper Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Windows tray helper that can pause Leishen Accelerator immediately, after a countdown, and as a best-effort shutdown/logoff fallback.

**Architecture:** The app is a small Python package split into pure timer state, pure image detection, Windows window/click control, and a native tray shell. Pure modules are covered by standard-library `unittest`; Windows integration is kept behind narrow functions so it can be manually verified on the user's machine.

**Tech Stack:** Python 3.10, Pillow, pywin32, standard-library `unittest`, native Windows tray APIs through pywin32.

## Global Constraints

- The helper must show a visible Windows tray icon.
- Tray menu items: pause now, pause after 30 minutes, pause after 1 hour, pause after 2 hours, cancel timer, exit.
- The primary reliable path is timer-based pause.
- Shutdown/logoff pause is best-effort because Windows can terminate apps quickly.
- The pause action must activate Leishen and click the red pause-time button in the upper-right region.
- If Leishen is not running, the window cannot be activated, or the button is not found, show a notification.
- Do not kill Leishen processes to stop time usage.
- Do not require GitHub CLI for local development.

---

## File Structure

- Create `README.md`: user-facing setup, run, GitHub upload, and manual test notes.
- Create `requirements.txt`: runtime dependencies already present on this machine (`Pillow`, `pywin32`).
- Create `src/leishen_timer/__init__.py`: package marker and version.
- Create `src/leishen_timer/timer_state.py`: pure countdown state and preset durations.
- Create `src/leishen_timer/detector.py`: pure screenshot color detection for the red pause button.
- Create `src/leishen_timer/window_control.py`: Windows-specific Leishen window discovery, activation, screenshot, and click.
- Create `src/leishen_timer/pause_action.py`: orchestration for one pause attempt and result messages.
- Create `src/leishen_timer/tray_app.py`: native tray icon, menu, timer scheduling, notifications, and shutdown hook.
- Create `src/leishen_timer/main.py`: app entry point.
- Create `tests/test_timer_state.py`: tests for countdown behavior.
- Create `tests/test_detector.py`: tests for generated screenshot button detection.
- Create `tests/test_pause_action.py`: tests for pause orchestration outcomes using fakes.

---

### Task 1: Timer State

**Files:**
- Create: `src/leishen_timer/__init__.py`
- Create: `src/leishen_timer/timer_state.py`
- Test: `tests/test_timer_state.py`

**Interfaces:**
- Produces: `PRESETS_SECONDS: dict[str, int]`
- Produces: `CountdownState.start(seconds: int, now: float) -> None`
- Produces: `CountdownState.cancel() -> None`
- Produces: `CountdownState.is_active() -> bool`
- Produces: `CountdownState.remaining_seconds(now: float) -> int`
- Produces: `CountdownState.is_expired(now: float) -> bool`

- [ ] **Step 1: Write the failing test**

Create `tests/test_timer_state.py`:

```python
import unittest

from leishen_timer.timer_state import CountdownState, PRESETS_SECONDS


class CountdownStateTest(unittest.TestCase):
    def test_presets_match_menu_durations(self):
        self.assertEqual(PRESETS_SECONDS["30m"], 30 * 60)
        self.assertEqual(PRESETS_SECONDS["1h"], 60 * 60)
        self.assertEqual(PRESETS_SECONDS["2h"], 2 * 60 * 60)

    def test_start_reports_remaining_time(self):
        state = CountdownState()
        state.start(120, now=1000.0)

        self.assertTrue(state.is_active())
        self.assertEqual(state.remaining_seconds(now=1030.2), 90)
        self.assertFalse(state.is_expired(now=1119.0))
        self.assertTrue(state.is_expired(now=1120.0))

    def test_cancel_clears_timer(self):
        state = CountdownState()
        state.start(120, now=1000.0)
        state.cancel()

        self.assertFalse(state.is_active())
        self.assertEqual(state.remaining_seconds(now=1030.0), 0)
        self.assertFalse(state.is_expired(now=2000.0))

    def test_start_rejects_non_positive_seconds(self):
        state = CountdownState()

        with self.assertRaises(ValueError):
            state.start(0, now=1000.0)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_timer_state -v`

Expected: FAIL or ERROR because `leishen_timer.timer_state` does not exist.

- [ ] **Step 3: Write minimal implementation**

Create `src/leishen_timer/__init__.py`:

```python
__version__ = "0.1.0"
```

Create `src/leishen_timer/timer_state.py`:

```python
from dataclasses import dataclass


PRESETS_SECONDS = {
    "30m": 30 * 60,
    "1h": 60 * 60,
    "2h": 2 * 60 * 60,
}


@dataclass
class CountdownState:
    deadline: float | None = None

    def start(self, seconds: int, now: float) -> None:
        if seconds <= 0:
            raise ValueError("seconds must be positive")
        self.deadline = now + seconds

    def cancel(self) -> None:
        self.deadline = None

    def is_active(self) -> bool:
        return self.deadline is not None

    def remaining_seconds(self, now: float) -> int:
        if self.deadline is None:
            return 0
        remaining = int(round(self.deadline - now))
        return max(0, remaining)

    def is_expired(self, now: float) -> bool:
        return self.deadline is not None and now >= self.deadline
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests.test_timer_state -v`

Expected: PASS with 4 tests.

- [ ] **Step 5: Commit**

```bash
git add src/leishen_timer/__init__.py src/leishen_timer/timer_state.py tests/test_timer_state.py
git commit -m "feat: add countdown timer state"
```

---

### Task 2: Pause Button Detection

**Files:**
- Create: `src/leishen_timer/detector.py`
- Test: `tests/test_detector.py`

**Interfaces:**
- Produces: `ButtonMatch = tuple[int, int]`
- Produces: `find_pause_button(image: PIL.Image.Image) -> ButtonMatch | None`

- [ ] **Step 1: Write the failing test**

Create `tests/test_detector.py`:

```python
import unittest

from PIL import Image, ImageDraw

from leishen_timer.detector import find_pause_button


class DetectorTest(unittest.TestCase):
    def test_finds_red_pause_button_in_upper_right(self):
        image = Image.new("RGB", (1000, 600), (25, 32, 36))
        draw = ImageDraw.Draw(image)
        draw.rectangle((810, 20, 930, 62), fill=(220, 35, 45))

        self.assertEqual(find_pause_button(image), (870, 41))

    def test_ignores_red_button_outside_upper_right_search_area(self):
        image = Image.new("RGB", (1000, 600), (25, 32, 36))
        draw = ImageDraw.Draw(image)
        draw.rectangle((60, 400, 180, 442), fill=(220, 35, 45))

        self.assertIsNone(find_pause_button(image))

    def test_returns_none_when_red_area_is_too_small(self):
        image = Image.new("RGB", (1000, 600), (25, 32, 36))
        draw = ImageDraw.Draw(image)
        draw.rectangle((910, 20, 918, 28), fill=(220, 35, 45))

        self.assertIsNone(find_pause_button(image))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_detector -v`

Expected: FAIL or ERROR because `leishen_timer.detector` does not exist.

- [ ] **Step 3: Write minimal implementation**

Create `src/leishen_timer/detector.py`:

```python
from PIL import Image


ButtonMatch = tuple[int, int]


def find_pause_button(image: Image.Image) -> ButtonMatch | None:
    rgb = image.convert("RGB")
    width, height = rgb.size
    x_start = int(width * 0.62)
    x_end = width
    y_start = 0
    y_end = int(height * 0.18)

    pixels = rgb.load()
    xs: list[int] = []
    ys: list[int] = []

    for y in range(y_start, y_end):
        for x in range(x_start, x_end):
            r, g, b = pixels[x, y]
            if r >= 180 and g <= 90 and b <= 95 and (r - max(g, b)) >= 80:
                xs.append(x)
                ys.append(y)

    if not xs:
        return None

    left, right = min(xs), max(xs)
    top, bottom = min(ys), max(ys)
    match_width = right - left + 1
    match_height = bottom - top + 1

    if match_width < 40 or match_width > 180:
        return None
    if match_height < 18 or match_height > 70:
        return None

    return ((left + right) // 2, (top + bottom) // 2)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests.test_detector -v`

Expected: PASS with 3 tests.

- [ ] **Step 5: Commit**

```bash
git add src/leishen_timer/detector.py tests/test_detector.py
git commit -m "feat: detect pause button in screenshot"
```

---

### Task 3: Pause Action Orchestration

**Files:**
- Create: `src/leishen_timer/pause_action.py`
- Create: `src/leishen_timer/window_control.py`
- Test: `tests/test_pause_action.py`

**Interfaces:**
- Consumes: `find_pause_button(image) -> tuple[int, int] | None`
- Produces: `PauseResult(success: bool, message: str)`
- Produces: `pause_leishen() -> PauseResult`
- Produces: `find_leishen_window() -> int | None`
- Produces: `activate_window(hwnd: int) -> None`
- Produces: `capture_window(hwnd: int) -> tuple[PIL.Image.Image, tuple[int, int]]`
- Produces: `click_screen_position(x: int, y: int) -> None`

- [ ] **Step 1: Write the failing orchestration test**

Create `tests/test_pause_action.py`:

```python
import unittest

from PIL import Image

from leishen_timer.pause_action import pause_leishen


class FakeController:
    def __init__(self, hwnd=123, match=(20, 30)):
        self.hwnd = hwnd
        self.match = match
        self.activated = []
        self.clicked = []

    def find_window(self):
        return self.hwnd

    def activate_window(self, hwnd):
        self.activated.append(hwnd)

    def capture_window(self, hwnd):
        return Image.new("RGB", (100, 80), (20, 20, 20)), (500, 200)

    def find_button(self, image):
        return self.match

    def click(self, x, y):
        self.clicked.append((x, y))


class PauseActionTest(unittest.TestCase):
    def test_reports_missing_window(self):
        controller = FakeController(hwnd=None)

        result = pause_leishen(controller)

        self.assertFalse(result.success)
        self.assertIn("没有找到", result.message)
        self.assertEqual(controller.clicked, [])

    def test_reports_missing_button(self):
        controller = FakeController(match=None)

        result = pause_leishen(controller)

        self.assertFalse(result.success)
        self.assertIn("没有识别", result.message)
        self.assertEqual(controller.activated, [123])
        self.assertEqual(controller.clicked, [])

    def test_clicks_button_at_screen_position(self):
        controller = FakeController(match=(20, 30))

        result = pause_leishen(controller)

        self.assertTrue(result.success)
        self.assertEqual(controller.clicked, [(520, 230)])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_pause_action -v`

Expected: FAIL or ERROR because `leishen_timer.pause_action` does not exist.

- [ ] **Step 3: Write orchestration implementation**

Create `src/leishen_timer/window_control.py`:

```python
import time

from PIL import Image, ImageGrab
import win32api
import win32con
import win32gui
import win32process


WINDOW_TITLE_KEYWORDS = ("雷神", "leishen")
PROCESS_NAME_KEYWORDS = ("leishen", "ls")


def _is_visible_window(hwnd: int) -> bool:
    if not win32gui.IsWindowVisible(hwnd):
        return False
    left, top, right, bottom = win32gui.GetWindowRect(hwnd)
    return (right - left) >= 500 and (bottom - top) >= 300


def _window_process_name(hwnd: int) -> str:
    try:
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        handle = win32api.OpenProcess(
            win32con.PROCESS_QUERY_INFORMATION | win32con.PROCESS_VM_READ,
            False,
            pid,
        )
        try:
            path = win32process.GetModuleFileNameEx(handle, 0)
        finally:
            win32api.CloseHandle(handle)
        return path.lower()
    except Exception:
        return ""


def find_leishen_window() -> int | None:
    matches: list[int] = []

    def collect(hwnd: int, _extra: object) -> None:
        if not _is_visible_window(hwnd):
            return
        title = win32gui.GetWindowText(hwnd).lower()
        process_name = _window_process_name(hwnd)
        if any(keyword in title for keyword in WINDOW_TITLE_KEYWORDS):
            matches.append(hwnd)
            return
        if any(keyword in process_name for keyword in PROCESS_NAME_KEYWORDS) and "leishen" in process_name:
            matches.append(hwnd)

    win32gui.EnumWindows(collect, None)
    return matches[0] if matches else None


def activate_window(hwnd: int) -> None:
    if win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    else:
        win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
    win32gui.SetForegroundWindow(hwnd)
    time.sleep(0.4)


def capture_window(hwnd: int) -> tuple[Image.Image, tuple[int, int]]:
    left, top, right, bottom = win32gui.GetWindowRect(hwnd)
    image = ImageGrab.grab(bbox=(left, top, right, bottom))
    return image, (left, top)


def click_screen_position(x: int, y: int) -> None:
    win32api.SetCursorPos((x, y))
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, x, y, 0, 0)
    time.sleep(0.05)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, x, y, 0, 0)
```

Create `src/leishen_timer/pause_action.py`:

```python
from dataclasses import dataclass

from leishen_timer.detector import find_pause_button
from leishen_timer.window_control import (
    activate_window,
    capture_window,
    click_screen_position,
    find_leishen_window,
)


@dataclass(frozen=True)
class PauseResult:
    success: bool
    message: str


class WindowsPauseController:
    def find_window(self) -> int | None:
        return find_leishen_window()

    def activate_window(self, hwnd: int) -> None:
        activate_window(hwnd)

    def capture_window(self, hwnd: int):
        return capture_window(hwnd)

    def find_button(self, image):
        return find_pause_button(image)

    def click(self, x: int, y: int) -> None:
        click_screen_position(x, y)


def pause_leishen(controller: WindowsPauseController | None = None) -> PauseResult:
    active_controller = controller or WindowsPauseController()
    hwnd = active_controller.find_window()
    if hwnd is None:
        return PauseResult(False, "没有找到雷神加速器窗口，请手动暂停时长。")

    try:
        active_controller.activate_window(hwnd)
        image, origin = active_controller.capture_window(hwnd)
        match = active_controller.find_button(image)
        if match is None:
            return PauseResult(False, "没有识别到暂停时长按钮，请手动暂停。")

        screen_x = origin[0] + match[0]
        screen_y = origin[1] + match[1]
        active_controller.click(screen_x, screen_y)
        return PauseResult(True, "已发送暂停时长点击。")
    except Exception as exc:
        return PauseResult(False, f"暂停时长失败：{exc}")
```

- [ ] **Step 4: Run orchestration test**

Run: `python -m unittest tests.test_pause_action -v`

Expected: PASS with 3 tests.

- [ ] **Step 5: Run existing tests**

Run: `python -m unittest discover -s tests -v`

Expected: PASS for timer, detector, and pause action tests.

- [ ] **Step 6: Commit**

```bash
git add src/leishen_timer/window_control.py src/leishen_timer/pause_action.py tests/test_pause_action.py
git commit -m "feat: add leishen pause action"
```

---

### Task 4: Native Windows Tray App

**Files:**
- Create: `src/leishen_timer/tray_app.py`
- Create: `src/leishen_timer/main.py`

**Interfaces:**
- Consumes: `CountdownState`, `PRESETS_SECONDS`, `pause_leishen`
- Produces: `run() -> None`

- [ ] **Step 1: Write tray app implementation**

Create `src/leishen_timer/tray_app.py`:

```python
import threading
import time

from PIL import Image, ImageDraw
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
        self.exiting = False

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
        self.icon_handle = self._create_icon()
        flags = win32gui.NIF_ICON | win32gui.NIF_MESSAGE | win32gui.NIF_TIP
        nid = (self.hwnd, 0, flags, WM_TRAY, self.icon_handle, APP_NAME)
        win32gui.Shell_NotifyIcon(win32gui.NIM_ADD, nid)

    def _create_icon(self) -> int:
        image = Image.new("RGB", (64, 64), (31, 38, 42))
        draw = ImageDraw.Draw(image)
        draw.ellipse((10, 10, 54, 54), fill=(255, 166, 24))
        draw.rectangle((30, 10, 54, 54), fill=(255, 166, 24))
        bitmap = image.convert("RGBA").tobytes("raw", "BGRA")
        hbitmap = win32gui.CreateBitmap()
        hbitmap.CreateCompatibleBitmap(win32gui.GetDC(0), 64, 64)
        hdc = win32gui.CreateCompatibleDC()
        old = win32gui.SelectObject(hdc, hbitmap.GetHandle())
        try:
            win32gui.SetBitmapBits(hbitmap.GetHandle(), bitmap)
        finally:
            win32gui.SelectObject(hdc, old)
            win32gui.DeleteDC(hdc)
        icon_info = (True, 0, 0, hbitmap.GetHandle(), hbitmap.GetHandle())
        return win32gui.CreateIconIndirect(icon_info)

    def _on_tray(self, hwnd: int, msg: int, wparam: int, lparam: int) -> int:
        if lparam == win32con.WM_RBUTTONUP:
            self._show_menu()
        elif lparam == win32con.WM_LBUTTONDBLCLK:
            self._pause_now()
        return 0

    def _show_menu(self) -> None:
        menu = win32gui.CreatePopupMenu()
        win32gui.AppendMenu(menu, win32con.MF_STRING, ID_PAUSE_NOW, "立即暂停")
        win32gui.AppendMenu(menu, win32con.MF_SEPARATOR, 0, "")
        win32gui.AppendMenu(menu, win32con.MF_STRING, ID_TIMER_30M, "30 分钟后暂停")
        win32gui.AppendMenu(menu, win32con.MF_STRING, ID_TIMER_1H, "1 小时后暂停")
        win32gui.AppendMenu(menu, win32con.MF_STRING, ID_TIMER_2H, "2 小时后暂停")
        win32gui.AppendMenu(menu, win32con.MF_STRING, ID_CANCEL, "取消定时")
        win32gui.AppendMenu(menu, win32con.MF_SEPARATOR, 0, "")
        win32gui.AppendMenu(menu, win32con.MF_STRING, ID_EXIT, "退出")

        pos = win32gui.GetCursorPos()
        if self.hwnd is not None:
            win32gui.SetForegroundWindow(self.hwnd)
            win32gui.TrackPopupMenu(menu, win32con.TPM_LEFTALIGN, pos[0], pos[1], 0, self.hwnd, None)
            win32gui.PostMessage(self.hwnd, win32con.WM_NULL, 0, 0)

    def _on_command(self, hwnd: int, msg: int, wparam: int, lparam: int) -> int:
        command_id = win32api.LOWORD(wparam)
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
        self.exiting = True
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
```

Create `src/leishen_timer/main.py`:

```python
from leishen_timer.tray_app import run


if __name__ == "__main__":
    run()
```

- [ ] **Step 2: Run existing tests**

Run: `python -m unittest discover -s tests -v`

Expected: PASS for timer and detector tests.

- [ ] **Step 3: Manually run tray app**

Run: `python -m leishen_timer.main`

Expected: A tray icon appears. Right-click shows the menu. Double-click triggers pause now.

- [ ] **Step 4: Commit**

```bash
git add src/leishen_timer/tray_app.py src/leishen_timer/main.py
git commit -m "feat: add native tray app"
```

---

### Task 5: Documentation And GitHub Remote Setup

**Files:**
- Create: `README.md`
- Create: `requirements.txt`

**Interfaces:**
- Consumes: app entry point `python -m leishen_timer.main`
- Produces: setup and upload instructions

- [ ] **Step 1: Write documentation**

Create `requirements.txt`:

```text
Pillow
pywin32
```

Create `README.md`:

```markdown
# Leishen Timer Helper

Small Windows tray helper for pausing Leishen Accelerator usage time.

## Run

```powershell
python -m pip install -r requirements.txt
$env:PYTHONPATH="src"
python -m leishen_timer.main
```

## Use

Right-click the tray icon and choose:

- `立即暂停`
- `30 分钟后暂停`
- `1 小时后暂停`
- `2 小时后暂停`
- `取消定时`
- `退出`

The helper tries to click the red `暂停时长` button in the Leishen window.
Shutdown and logoff handling is best-effort; a timer is more reliable.

## Upload To GitHub

Create an empty GitHub repository first, then run:

```powershell
git remote add origin <your-github-repo-url>
git branch -M main
git push -u origin main
```

If Git asks for credentials, use a GitHub personal access token or sign in through Git Credential Manager.

## Manual Test

1. Open Leishen Accelerator and make sure `暂停时长` is visible.
2. Start this helper.
3. Choose `立即暂停`.
4. Confirm Leishen receives the pause click.
5. Start the helper again and test a timer.
```

- [ ] **Step 2: Run tests**

Run: `python -m unittest discover -s tests -v`

Expected: PASS for timer and detector tests.

- [ ] **Step 3: Commit**

```bash
git add README.md requirements.txt
git commit -m "docs: add setup and github instructions"
```

- [ ] **Step 4: Connect GitHub remote after user provides URL**

Run after the user provides the empty GitHub repository URL:

```bash
git remote add origin <provided-url>
git branch -M main
git push -u origin main
```

Expected: Git pushes all commits to the user's GitHub repository.
