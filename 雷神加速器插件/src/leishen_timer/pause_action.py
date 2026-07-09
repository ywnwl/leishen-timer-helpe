from dataclasses import dataclass
from typing import Protocol

from PIL import Image

from leishen_timer.detector import find_pause_button
from leishen_timer.window_control import (
    activate_window,
    capture_full_screen,
    click_screen_position,
    find_leishen_window,
)


@dataclass(frozen=True)
class PauseResult:
    success: bool
    message: str


class PauseController(Protocol):
    def find_window(self) -> int | None:
        ...

    def activate_window(self, hwnd: int) -> None:
        ...

    def capture_screen(self) -> tuple[Image.Image, tuple[int, int]]:
        ...

    def find_button(self, image: Image.Image) -> tuple[int, int] | None:
        ...

    def click(self, x: int, y: int) -> None:
        ...

    def save_diagnostic_image(self, image: Image.Image) -> str:
        ...


class WindowsPauseController:
    def find_window(self) -> int | None:
        return find_leishen_window()

    def activate_window(self, hwnd: int) -> None:
        activate_window(hwnd)

    def capture_screen(self) -> tuple[Image.Image, tuple[int, int]]:
        return capture_full_screen()

    def find_button(self, image: Image.Image) -> tuple[int, int] | None:
        return find_pause_button(image)

    def click(self, x: int, y: int) -> None:
        click_screen_position(x, y)

    def save_diagnostic_image(self, image: Image.Image) -> str:
        from pathlib import Path

        diagnostics_dir = Path("diagnostics")
        diagnostics_dir.mkdir(exist_ok=True)
        path = diagnostics_dir / "last-leishen-capture.png"
        image.save(path)
        return str(path)


def pause_leishen(controller: PauseController | None = None) -> PauseResult:
    active_controller = controller or WindowsPauseController()
    hwnd = active_controller.find_window()

    try:
        if hwnd is not None:
            active_controller.activate_window(hwnd)

        image, origin = active_controller.capture_screen()
        match = active_controller.find_button(image)
        if match is None:
            path = active_controller.save_diagnostic_image(image)
            if hwnd is None:
                return PauseResult(False, f"没有找到可见的雷神主窗口，整屏里也没有识别到暂停时长按钮。诊断截图：{path}")
            return PauseResult(False, f"整屏里没有识别到暂停时长按钮，请手动暂停。诊断截图：{path}")

        screen_x = origin[0] + match[0]
        screen_y = origin[1] + match[1]
        active_controller.click(screen_x, screen_y)
        return PauseResult(True, "已发送暂停时长点击。")
    except Exception as exc:
        return PauseResult(False, f"暂停时长失败：{exc}")
