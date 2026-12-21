#!/usr/bin/env python3
"""Warns when a change touches what a hand-written diagram describes, but not the diagram.

A hand-written Mermaid diagram declares what it describes on the line before its code fence
(one more comment line, such as the dashboard's `<!-- map: id -->`, may sit in between):

    <!-- diagram: covers=factory/digest/**,.github/workflows/digest.yml -->
    ```mermaid

Usage: diagram_guard.py BASE_REF        (compares BASE_REF...HEAD)

It never fails the build: a diagram is often still true after a change. It prints a GitHub
warning per diagram so the author and the reviewer look at it, and exits 0.
"""
import re
import subprocess
import sys
from fnmatch import fnmatch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# One other comment line (such as the dashboard's "map" marker) may sit between the marker and the fence.
MARKER = re.compile(r"<!--\s*diagram:\s*covers=([^\s>]+)\s*-->\r?\n(?:<!--[^\n]*-->\r?\n)?```mermaid")


def covered(path: str, patterns: list[str]) -> bool:
    # "dir/**" covers everything under dir; other patterns are shell globs on the whole path.
    return any(path.startswith(p[:-2]) if p.endswith("/**") else fnmatch(path, p) for p in patterns)


def find_stale(changed: list[str], docs: dict[str, str]) -> list[tuple[str, list[str], list[str]]]:
    """docs: path -> text. Returns (doc, patterns, files that hit the patterns) for diagrams left untouched."""
    stale = []
    for doc, text in docs.items():
        if doc in changed:
            continue
        for m in MARKER.finditer(text):
            patterns = [p for p in m.group(1).split(",") if p]
            hits = [f for f in changed if covered(f, patterns)]
            if hits:
                stale.append((doc, patterns, hits))
    return stale


def main() -> int:
    base = sys.argv[1]
    changed = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...HEAD"], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.split()
    tracked = subprocess.run(["git", "ls-files", "*.md"], cwd=ROOT, check=True, capture_output=True, text=True).stdout.split()
    docs = {p: (ROOT / p).read_text() for p in tracked}
    stale = find_stale(changed, docs)
    for doc, patterns, hits in stale:
        shown = ", ".join(hits[:5]) + (" ..." if len(hits) > 5 else "")
        print(f"::warning file={doc}::A diagram here covers {','.join(patterns)}; this change touches {shown} "
              f"but not the diagram. Update it, or confirm in the PR description that it is still true.")
    print(f"{len(stale)} diagram(s) to look at." if stale else "No covered paths changed without their diagram.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
