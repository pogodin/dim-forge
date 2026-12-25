"""GitHub refuses a label description over 100 characters, and sync-labels.sh stops there."""
import pathlib
import re
import unittest

LABELS = pathlib.Path(__file__).resolve().parents[1] / "labels.yaml"


class Labels(unittest.TestCase):
    def test_descriptions_fit_github(self):
        found = re.findall(r'name: "([^"]+)".*description: "([^"]*)"', LABELS.read_text())
        self.assertGreater(len(found), 10)
        self.assertEqual([name for name, text in found if len(text) > 100], [])


if __name__ == "__main__":
    unittest.main()
