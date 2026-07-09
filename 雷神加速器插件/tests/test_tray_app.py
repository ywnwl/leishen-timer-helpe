import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from leishen_timer.tray_app import (
    ID_CANCEL,
    ID_EXIT,
    ID_PAUSE_NOW,
    ID_TIMER_1H,
    ID_TIMER_2H,
    ID_TIMER_30M,
    TrayApp,
)


class TrayAppTest(unittest.TestCase):
    def test_command_ids_are_unique(self):
        command_ids = {
            ID_PAUSE_NOW,
            ID_TIMER_30M,
            ID_TIMER_1H,
            ID_TIMER_2H,
            ID_CANCEL,
            ID_EXIT,
        }

        self.assertEqual(len(command_ids), 6)

    def test_initial_state_does_not_create_window_or_timer(self):
        app = TrayApp()

        self.assertIsNone(app.hwnd)
        self.assertIsNone(app.icon_handle)
        self.assertIsNone(app.timer)
        self.assertFalse(app.timer_state.is_active())


if __name__ == "__main__":
    unittest.main()
