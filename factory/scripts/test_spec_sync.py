"""Tests for spec_sync.py and spec_generate.py. Run: python3 -m unittest discover -s factory/scripts -p 'test_*.py'"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import spec_generate  # noqa: E402
import spec_sync  # noqa: E402

DOC = """<!-- spec: covers=factory/digest/** -->
# Digest

Intro.

<!-- spec: covers=.github/workflows/digest.yml -->
<!-- map: digest -->
```mermaid
flowchart LR
  A --> B
```

## Schedule

<!-- spec: covers=factory/labels.yaml -->
| a | b |
|---|---|
| 1 | 2 |

Trailing paragraph.

<!-- spec: covers=dashboard/** -->
### Dashboard

Text.

## Other

```
<!-- spec: covers=src/** -->
## Example only
```
"""
TRACKED = ["factory/digest/publish.sh", ".github/workflows/digest.yml", "factory/labels.yaml", "dashboard/src/App.tsx",
           "factory/digest.md", "README.md"]


def items():
    return spec_sync.parse_items("factory/digest.md", DOC)


def run(changed, touched=None, body=""):
    return spec_sync.check(items(), TRACKED, changed, {"factory/digest.md": touched} if touched else {}, body)


class Parse(unittest.TestCase):
    def test_finds_four_items_and_skips_the_fenced_example(self):
        self.assertEqual([i.title for i in items()], ["Digest", "```mermaid", "| a | b |", "Dashboard"])

    def test_title_marker_owns_the_whole_document(self):
        self.assertEqual((items()[0].start, items()[0].end), (1, len(DOC.split("\n"))))

    def test_fence_item_ends_at_the_closing_fence(self):
        self.assertEqual((items()[1].start, items()[1].end), (6, 11))

    def test_table_item_ends_at_the_blank_line(self):
        self.assertEqual((items()[2].start, items()[2].end), (15, 18))

    def test_section_item_ends_before_the_next_heading_of_its_level_or_higher(self):
        self.assertEqual((items()[3].start, items()[3].end), (22, 26))

    def test_dir_pattern_does_not_match_sibling_prefix(self):
        self.assertFalse(spec_sync.matches("factory/digest.md", ["factory/digest/**"]))

    def test_changed_lines_reads_new_side_ranges(self):
        diff = "@@ -3 +3,2 @@ x\n+a\n@@ -10,2 +11,0 @@\n-b\n@@ -20 +19 @@\n"
        self.assertEqual(spec_sync.changed_lines(diff), [(3, 4), (11, 11), (19, 19)])


class Check(unittest.TestCase):
    def test_code_change_without_the_item_is_stale(self):
        dead, stale, waiver = run([".github/workflows/digest.yml"])
        self.assertEqual((dead, waiver), ([], None))
        self.assertEqual([(i.title, hits) for i, hits in stale], [("```mermaid", [".github/workflows/digest.yml"])])

    def test_quiet_when_the_item_itself_was_edited(self):
        self.assertEqual(run([".github/workflows/digest.yml", "factory/digest.md"], [(9, 9)])[1], [])

    def test_editing_another_part_of_the_document_does_not_count(self):
        self.assertEqual(len(run(["factory/labels.yaml", "factory/digest.md"], [(24, 24)])[1]), 1)

    def test_whole_document_item_is_updated_by_any_edit(self):
        self.assertEqual(run(["factory/digest/publish.sh", "factory/digest.md"], [(28, 28)])[1], [])

    def test_unrelated_change_is_quiet(self):
        self.assertEqual(run(["README.md"])[1], [])

    def test_waiver_needs_a_real_reason(self):
        self.assertEqual(run([], body="Text\nNo spec impact: renamed a local variable only\n")[2], "renamed a local variable only")
        self.assertIsNone(run([], body="No spec impact: n/a")[2])
        self.assertIsNone(run([], body="There is no spec impact here")[2])

    def test_pattern_that_matches_nothing_is_a_dead_link(self):
        dead = spec_sync.check(items(), ["README.md", "factory/digest/a.sh"], [], {}, "")[0]
        self.assertEqual([p for _, p in dead], [".github/workflows/digest.yml", "factory/labels.yaml", "dashboard/**"])

    def test_coverage_counts_only_non_document_files(self):
        total, uncovered = spec_sync.coverage(items(), TRACKED + ["ops/x.sh", "docs/a.png"])
        self.assertEqual((total, uncovered), (5, ["ops/x.sh"]))


class Generated(unittest.TestCase):
    def test_pipeline_diagram_has_every_stage_and_gate(self):
        d = spec_generate.pipeline_diagram()
        self.assertTrue(d.startswith("```mermaid\nflowchart LR"))
        for word in ("spec", "architecture", "build", "release", "gate:spec", "gate:release"):
            self.assertIn(word, d)

    def test_autonomy_table_lists_every_type_once(self):
        import yaml
        types = yaml.safe_load((spec_generate.ROOT / "factory/autonomy.yaml").read_text())["types"]
        table = spec_generate.autonomy_table()
        for t in types:
            self.assertEqual(table.count(f'`{t["id"]}`'), 1)

    def test_committed_blocks_are_up_to_date(self):
        sys.argv = ["spec_generate.py", "--check"]
        self.assertEqual(spec_generate.main(), 0)


if __name__ == "__main__":
    unittest.main()
