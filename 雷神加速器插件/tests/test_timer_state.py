import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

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
