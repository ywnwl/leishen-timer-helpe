import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PIL import Image

from leishen_timer.window_control import (
    _capture_all_screens,
    _capture_with_fallback,
    _looks_like_leishen_taskbar_button,
    _looks_like_leishen_window,
    _select_best_window,
    _virtual_screen_rect_from_metrics,
)


class WindowControlTest(unittest.TestCase):
    def test_matches_leigod_process_path(self):
        self.assertTrue(
            _looks_like_leishen_window(
                title="",
                process_path=r"C:\Program Files\LeiGod\leigod.exe",
            )
        )

    def test_does_not_match_helper_window_title(self):
        self.assertFalse(
            _looks_like_leishen_window(
                title="Leishen Timer Helper",
                process_path=r"E:\codex_item\helper\python.exe",
            )
        )

    def test_matches_leigod_taskbar_button(self):
        self.assertTrue(_looks_like_leishen_taskbar_button("leigod - 1 个运行窗口"))

    def test_matches_chinese_leishen_taskbar_button(self):
        self.assertTrue(_looks_like_leishen_taskbar_button("雷神加速器"))

    def test_does_not_match_unrelated_taskbar_button(self):
        self.assertFalse(_looks_like_leishen_taskbar_button("Leishen Timer Helper"))

    def test_selects_largest_candidate_window(self):
        candidates = [
            (10, (0, 0, 1020, 637), False),
            (20, (110, 57, 1593, 1008), False),
            (30, (0, 0, 300, 200), False),
        ]

        self.assertEqual(_select_best_window(candidates), 20)

    def test_prefers_normal_window_over_hidden_window(self):
        candidates = [
            (10, (-32000, -32000, -31763, -31961), True),
            (20, (110, 57, 1593, 1008), False),
        ]

        self.assertEqual(_select_best_window(candidates), 20)

    def test_selects_hidden_window_when_it_is_the_only_candidate(self):
        candidates = [
            (10, (-32000, -32000, -31763, -31961), True),
        ]

        self.assertEqual(_select_best_window(candidates), 10)

    def test_returns_none_when_no_candidate_window_exists(self):
        self.assertIsNone(_select_best_window([]))

    def test_builds_virtual_screen_rect_from_metrics(self):
        metrics = {
            76: -100,
            77: 20,
            78: 2024,
            79: 900,
        }

        self.assertEqual(_virtual_screen_rect_from_metrics(metrics.get), (-100, 20, 1924, 920))

    def test_capture_all_screens_uses_pillow_all_screens_mode(self):
        calls = []

        def grabber(**kwargs):
            calls.append(kwargs)
            return Image.new("RGB", (2560, 1440), "green")

        image = _capture_all_screens(grabber)

        self.assertEqual(image.size, (2560, 1440))
        self.assertEqual(calls, [{"all_screens": True}])

    def test_capture_uses_full_window_capture_when_available(self):
        calls = []

        def full_capture(hwnd, rect):
            calls.append(("full", hwnd, rect))
            return Image.new("RGB", (1483, 951), "red")

        def screen_capture(rect):
            calls.append(("screen", rect))
            return Image.new("RGB", (1020, 637), "blue")

        image = _capture_with_fallback(99, (110, 57, 1593, 1008), full_capture, screen_capture)

        self.assertEqual(image.size, (1483, 951))
        self.assertEqual(calls, [("full", 99, (110, 57, 1593, 1008))])

    def test_capture_falls_back_to_screen_capture(self):
        calls = []

        def full_capture(hwnd, rect):
            calls.append(("full", hwnd, rect))
            raise RuntimeError("print window failed")

        def screen_capture(rect):
            calls.append(("screen", rect))
            return Image.new("RGB", (1020, 637), "blue")

        image = _capture_with_fallback(99, (110, 57, 1593, 1008), full_capture, screen_capture)

        self.assertEqual(image.size, (1020, 637))
        self.assertEqual(calls, [("full", 99, (110, 57, 1593, 1008)), ("screen", (110, 57, 1593, 1008))])


if __name__ == "__main__":
    unittest.main()
