import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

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
