import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from check_story import InvalidStory, read_story, validate
from prepare_draft import render


class TestGenZoneStory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sample = read_story(ROOT / "examples" / "episode-001.json")

    def test_valid_six_panel_story(self):
        self.assertEqual(len(self.sample["panels"]), 6)
        validate(self.sample)

    def test_five_panels_rejected(self):
        invalid = copy.deepcopy(self.sample)
        invalid["panels"].pop()
        with self.assertRaises(InvalidStory):
            validate(invalid)

    def test_long_balloon_rejected(self):
        invalid = copy.deepcopy(self.sample)
        invalid["panels"][0]["balloons"][0]["text"] = "x" * 91
        with self.assertRaises(InvalidStory):
            validate(invalid)

    def test_missing_embedded_balloon_requirement_rejected(self):
        invalid = copy.deepcopy(self.sample)
        invalid["artwork"]["balloons_embedded_in_image"] = False
        with self.assertRaises(InvalidStory):
            validate(invalid)

    def test_dossier_is_explicitly_draft(self):
        text = render(self.sample)
        self.assertIn("NON PUBBLICARE", text)
        self.assertEqual(text.count("## Vignetta "), 6)


if __name__ == "__main__":
    unittest.main()
