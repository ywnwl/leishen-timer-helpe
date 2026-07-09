import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PIL import Image

from leishen_timer.pause_action import pause_leishen


class FakeController:
    def __init__(self, hwnd=123, match=(20, 30)):
        self.hwnd = hwnd
        self.match = match
        self.activated = []
        self.captured_windows = []
        self.captured_screen = False
        self.clicked = []
        self.saved_images = []

    def find_window(self):
        return self.hwnd

    def activate_window(self, hwnd):
        self.activated.append(hwnd)

    def capture_window(self, hwnd):
        self.captured_windows.append(hwnd)
        return Image.new("RGB", (100, 80), (20, 20, 20)), (500, 200)

    def capture_screen(self):
        self.captured_screen = True
        return Image.new("RGB", (1000, 600), (20, 20, 20)), (0, 0)

    def find_button(self, image):
        return self.match

    def click(self, x, y):
        self.clicked.append((x, y))

    def save_diagnostic_image(self, image):
        self.saved_images.append(image.size)
        return "diagnostics/test-capture.png"


class PauseActionTest(unittest.TestCase):
    def test_reports_missing_window(self):
        controller = FakeController(hwnd=None, match=None)

        result = pause_leishen(controller)

        self.assertFalse(result.success)
        self.assertIn("整屏", result.message)
        self.assertEqual(controller.clicked, [])
        self.assertTrue(controller.captured_screen)

    def test_clicks_visible_button_even_when_window_is_not_found(self):
        controller = FakeController(hwnd=None, match=(820, 30))

        result = pause_leishen(controller)

        self.assertTrue(result.success)
        self.assertEqual(controller.activated, [])
        self.assertEqual(controller.clicked, [(820, 30)])

    def test_reports_missing_button(self):
        controller = FakeController(match=None)

        result = pause_leishen(controller)

        self.assertFalse(result.success)
        self.assertIn("没有识别", result.message)
        self.assertIn("diagnostics/test-capture.png", result.message)
        self.assertEqual(controller.activated, [123])
        self.assertTrue(controller.captured_screen)
        self.assertEqual(controller.clicked, [])
        self.assertEqual(controller.saved_images, [(1000, 600)])

    def test_clicks_button_at_screen_position(self):
        controller = FakeController(match=(20, 30))

        result = pause_leishen(controller)

        self.assertTrue(result.success)
        self.assertEqual(controller.clicked, [(20, 30)])


if __name__ == "__main__":
    unittest.main()
