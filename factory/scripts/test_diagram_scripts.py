"""Tests for diagram_guard.py and gen_diagrams.py. Run: python3 -m unittest discover -s factory/scripts -p 'test_*.py'"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import diagram_guard  # noqa: E402
import gen_diagrams  # noqa: E402

DOC = "text\n<!-- diagram: covers=factory/digest/**,.github/workflows/digest.yml -->\n```mermaid\nflowchart LR\n```\n"


class Guard(unittest.TestCase):
    def test_flags_covered_change_without_the_doc(self):
        stale = diagram_guard.find_stale(["factory/digest/publish.sh", "README.md"], {"factory/digest.md": DOC})
        self.assertEqual(stale, [("factory/digest.md", ["factory/digest/**", ".github/workflows/digest.yml"], ["factory/digest/publish.sh"])])

    def test_quiet_when_the_doc_changed_too(self):
        self.assertEqual(diagram_guard.find_stale(["factory/digest/publish.sh", "factory/digest.md"], {"factory/digest.md": DOC}), [])

    def test_quiet_for_unrelated_changes(self):
        self.assertEqual(diagram_guard.find_stale(["dashboard/src/App.tsx"], {"factory/digest.md": DOC}), [])

    def test_exact_file_pattern(self):
        self.assertEqual(len(diagram_guard.find_stale([".github/workflows/digest.yml"], {"d.md": DOC})), 1)

    def test_marker_must_sit_right_before_a_mermaid_block(self):
        example = "```\n<!-- diagram: covers=src/** -->\n```\n"
        self.assertEqual(diagram_guard.find_stale(["src/a.ts"], {"d.md": example}), [])

    def test_allows_the_map_marker_in_between(self):
        doc = "<!-- diagram: covers=factory/autonomy.yaml -->\n<!-- map: autonomy -->\n```mermaid\nflowchart TB\n```\n"
        self.assertEqual(len(diagram_guard.find_stale(["factory/autonomy.yaml"], {"d.md": doc})), 1)

    def test_dir_pattern_does_not_match_sibling_prefix(self):
        self.assertFalse(diagram_guard.covered("factory/digest.md", ["factory/digest/**"]))


class Generated(unittest.TestCase):
    def test_pipeline_diagram_has_every_stage_and_gate(self):
        d = gen_diagrams.pipeline_diagram()
        self.assertTrue(d.startswith("```mermaid\nflowchart LR"))
        for word in ("spec", "architecture", "build", "release", "gate:spec", "gate:release"):
            self.assertIn(word, d)

    def test_autonomy_table_lists_every_type_once(self):
        import yaml
        types = yaml.safe_load((gen_diagrams.ROOT / "factory/autonomy.yaml").read_text())["types"]
        table = gen_diagrams.autonomy_table()
        for t in types:
            self.assertEqual(table.count(f'`{t["id"]}`'), 1)

    def test_committed_blocks_are_up_to_date(self):
        sys.argv = ["gen_diagrams.py", "--check"]
        self.assertEqual(gen_diagrams.main(), 0)


if __name__ == "__main__":
    unittest.main()
