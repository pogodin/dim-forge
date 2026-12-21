#!/usr/bin/env python3
"""Link 2 of spec sync (factory/spec-sync.md): every spec item says which code it describes,
and a change to that code must either update the item or say why it is still true.

A spec item is any part of a Markdown document: a whole document, a section, a paragraph,
a table, a diagram. It declares what it describes with a comment on the line before it
(other comment lines, such as the dashboard's `<!-- map: id -->`, may sit in between):

    <!-- spec: covers=factory/digest/**,.github/workflows/digest.yml -->
    ## How the digest is published

The item runs from the marker to the end of what follows it: a heading owns its section
(before the first heading of a document: the whole document), a code fence owns the fenced
block, anything else owns the paragraph or table up to the next blank line.

Usage: spec_sync.py BASE_REF      (compares BASE_REF...HEAD; PR description in $PR_BODY)

Fails when:
  - a cover pattern matches no tracked file (the item points at code that is gone);
  - covered files changed, the item did not, and the PR description has no line
    `No spec impact: <reason>`.
Also prints how much of the repository is covered by at least one item (information only).

The tool has no factory-specific knowledge: it works in any repository that uses the marker.
"""
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from fnmatch import fnmatch

MARKER = re.compile(r"^<!--\s*spec:\s*covers=(\S+?)\s*-->\s*$")
COMMENT = re.compile(r"^<!--.*-->\s*$")
FENCE = re.compile(r"^(`{3,}|~{3,})")
HEADING = re.compile(r"^(#{1,6})\s")
WAIVER = re.compile(r"^\s*No spec impact:\s*(\S.{9,})$", re.I | re.M)
# Files that are spec or bookkeeping themselves, not something a spec item should describe.
NOT_CODE = ("*.md", "docs/**", "*.lock", "*package-lock.json", ".gitignore", "LICENSE", "*.png", "*.jpg", "*.svg")


@dataclass
class Item:
    doc: str
    start: int  # 1-based line of the marker
    end: int  # 1-based last line of the item
    patterns: list
    title: str


def matches(path: str, patterns) -> bool:
    """"dir/**" covers everything under dir; other patterns are shell globs on the whole path."""
    return any(path.startswith(p[:-2]) if p.endswith("/**") else fnmatch(path, p) for p in patterns)


def parse_items(doc: str, text: str) -> list:
    lines = text.split("\n")
    # Lines that are inside a fenced block (including both fence lines).
    fenced, fence = [False] * len(lines), None
    for i, line in enumerate(lines):
        m = FENCE.match(line)
        if fence is None and m:
            fence, fenced[i] = m.group(1), True
        elif fence is not None:
            fenced[i] = True
            if line.startswith(fence) and line.strip() == fence[0] * len(line.strip()):
                fence = None
    first_heading = next((i for i, l in enumerate(lines) if not fenced[i] and HEADING.match(l)), None)
    items = []
    for i, line in enumerate(lines):
        m = MARKER.match(line)
        if not m or fenced[i]:
            continue
        j = i + 1
        while j < len(lines) and COMMENT.match(lines[j]):
            j += 1
        if j >= len(lines):
            continue
        head = HEADING.match(lines[j])
        if head and not fenced[j]:
            level = 0 if j == first_heading else len(head.group(1))  # the document title owns everything
            end = next(
                (k for k in range(j + 1, len(lines))
                 if not fenced[k] and HEADING.match(lines[k]) and len(HEADING.match(lines[k]).group(1)) <= level),
                len(lines),
            ) - 1
        elif fenced[j]:
            end = next((k for k in range(j, len(lines)) if not fenced[k]), len(lines)) - 1
        else:
            end = next((k for k in range(j, len(lines)) if not lines[k].strip()), len(lines)) - 1
        title = lines[j].lstrip("# ").strip()[:60] or "(block)"
        items.append(Item(doc, i + 1, end + 1, [p for p in m.group(1).split(",") if p], title))
    return items


def changed_lines(diff: str) -> list:
    """New-side line ranges touched by a `git diff -U0` of one file. A pure deletion counts as its position."""
    ranges = []
    for m in re.finditer(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", diff, re.M):
        start, count = int(m.group(1)), int(m.group(2) or 1)
        ranges.append((start, start + max(count, 1) - 1))
    return ranges


def check(items, tracked, changed, touched, pr_body):
    """touched: doc -> list of changed (start, end) line ranges. Returns (dead, stale, waiver reason or None)."""
    dead = [(it, p) for it in items for p in it.patterns if not any(matches(f, [p]) for f in tracked)]
    stale = []
    for it in items:
        hits = [f for f in changed if matches(f, it.patterns)]
        updated = any(a <= it.end and b >= it.start for a, b in touched.get(it.doc, []))
        if hits and not updated:
            stale.append((it, hits))
    waiver = WAIVER.search(pr_body or "")
    return dead, stale, waiver.group(1).strip() if waiver else None


def coverage(items, tracked):
    code = [f for f in tracked if not matches(f, NOT_CODE)]
    patterns = [p for it in items for p in it.patterns]
    uncovered = [f for f in code if not matches(f, patterns)]
    return len(code), uncovered


def git(*args) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def main() -> int:
    base = sys.argv[1]
    os.chdir(git("rev-parse", "--show-toplevel").strip())
    tracked = git("ls-files").split("\n")[:-1]
    changed = git("diff", "--name-only", f"{base}...HEAD").split("\n")[:-1]
    items = []
    for doc in tracked:
        if doc.endswith(".md"):
            with open(doc, encoding="utf-8") as fh:
                items += parse_items(doc, fh.read())
    docs = {it.doc for it in items}
    touched = {d: changed_lines(git("diff", "-U0", f"{base}...HEAD", "--", d)) for d in docs if d in changed}
    dead, stale, waiver = check(items, tracked, changed, touched, os.environ.get("PR_BODY", ""))

    for it, pattern in dead:
        print(f"::error file={it.doc},line={it.start}::Spec item \"{it.title}\" covers {pattern}, which matches no file. "
              f"Point it at the code it describes, or remove the item.")
    for it, hits in stale:
        shown = ", ".join(hits[:5]) + (" ..." if len(hits) > 5 else "")
        level = "notice" if waiver else "error"
        print(f"::{level} file={it.doc},line={it.start}::Spec item \"{it.title}\" describes {shown}, which this change "
              f"touches without touching the item." + ("" if waiver else
              " Update the item, or add a line `No spec impact: <reason>` to the PR description."))
    if stale and waiver:
        print(f"{len(stale)} spec item(s) left as they are. Declared reason: {waiver}")
        print("The reviewer checks that reason against the diff.")

    total, uncovered = coverage(items, tracked)
    if total:
        print(f"Coverage: {total - len(uncovered)} of {total} non-document files are described by a spec item "
              f"({len(items)} items).")
        groups = sorted({"/".join(f.split("/")[:2]) for f in uncovered})
        if groups:
            print("Not described by any item: " + ", ".join(groups))
    failed = bool(dead) or (bool(stale) and not waiver)
    print("FAILED" if failed else "Spec and code are in step.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
