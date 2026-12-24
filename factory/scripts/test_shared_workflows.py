"""Workflows that products call run in the product's checkout, so a file of the factory must come from the factory.

Run: python3 -m unittest discover -s factory/scripts -p 'test_*.py'
"""
import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
# What a product keeps itself (factory/review-policy.md, "Setup").
OWN = {".github/ai-review/trust-core.txt", ".github/ai-review/reviewer-notes.md"}


def called():
    for path in sorted((ROOT / ".github/workflows").glob("*.yml")):
        flow = yaml.safe_load(path.read_text())
        on = flow.get("on", flow.get(True))
        if isinstance(on, dict) and "workflow_call" in on:
            yield path, flow


class SharedWorkflows(unittest.TestCase):
    def test_the_reviewer_and_its_helpers_can_be_called(self):
        self.assertLessEqual({"ai-review.yml", "conflicts.yml", "ui-shots.yml", "ui-shots-refresh.yml", "secret-scan.yml"}, {p.name for p, _ in called()})

    def test_no_factory_file_is_read_from_the_product(self):
        for path, flow in called():
            for name, job in flow["jobs"].items():
                for step in job.get("steps", []):
                    text = step.get("run", "") + str(step.get("with", ""))
                    text = re.sub(r"#.*", "", text)
                    for found in re.finditer(r"(\S*?)(\.github/(?:ai-review|conflicts)/[\w.-]+)", text):
                        before, file = found.groups()
                        if file in OWN or before.endswith("/factory/"):
                            continue
                        # The one question about the pull request's own diff: does it change the rules?
                        if file.endswith("escalate.py") and ("grep -qxF" in text and (before == "" or before.endswith("head:"))):
                            continue
                        self.fail(f"{path.name}, job {name}: {before}{file} does not exist in a product")

    def test_the_two_own_files_exist_here_too(self):
        for file in OWN:
            self.assertTrue((ROOT / file).is_file(), file)


if __name__ == "__main__":
    unittest.main()
