"""factory/scripts/defects.py: what a pull request must say about defects, and who found them."""
import unittest

import defects

BODY = "Seen: x\n\nIntroduced in: #12\nFound by: nightly random tests\nLived: 2 days\nShould have been caught by: integration"


def problem(body=BODY, labels=("problem",), **more):
    return {"body": body, "labels": [{"name": n} for n in labels], **more}


class Check(unittest.TestCase):
    def check(self, text, issue=None):
        self.read = []

        def read(repo, number):
            self.read.append((repo, number))
            return issue or problem()
        return defects.check(text, "o/a", read)

    def test_one_of_the_two_lines_is_needed(self):
        for text in ("", "Fixes #12", "Not a defect:", "Not a defect: no", "<!-- Not a defect: hidden from the reader -->",
                     "say `Fixes problem #N` or not"):
            with self.subTest(text):
                self.assertEqual(len(self.check(text)), 1)
        self.assertEqual(self.check("What\r\n\r\nNot a defect: a new screen\r\n"), [])

    def test_a_fix_names_a_complete_issue(self):
        self.assertEqual(self.check("Text\nFixes problem #12.\nfixes problem p/b#3"), [])
        self.assertEqual(self.read, [("o/a", "12"), ("p/b", "3")])

    def test_what_an_incomplete_issue_lacks_is_said(self):
        self.assertIn("no label", self.check("Fixes problem #1", problem(labels=()))[0])
        self.assertIn("pull request", self.check("Fixes problem #1", problem(pull_request={}))[0])
        self.assertIn("Lived", self.check("Fixes problem #1", problem(BODY.replace("Lived: 2 days", "Lived:")))[0])
        self.assertIn("must start with", self.check("Fixes problem #1", problem(BODY.replace("nightly", "luck")))[0])
        self.assertEqual(len(self.check("Fixes problem #1", problem(None))), 4)

    def test_a_reason_does_not_excuse_an_incomplete_issue(self):
        self.assertEqual(len(self.check("Fixes problem #1\nNot a defect: some reason", problem(None))), 4)

    def test_the_fields_may_be_formatted(self):
        self.assertEqual(self.check("Fixes problem #1", problem("\n".join("- **" + l.replace(":", ":**", 1) for l in BODY.split("\n")[2:]))), [])


class Count(unittest.TestCase):
    def test_by_finder(self):
        self.assertEqual(defects.count([problem(), problem("Found by: Sergey, on his phone"), problem("Found by: luck"), problem(None)]),
                         {"nightly": 1, "not recorded": 2, "sergey": 1})


if __name__ == "__main__":
    unittest.main()
