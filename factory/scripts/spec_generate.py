#!/usr/bin/env python3
"""Link 1 of spec sync (factory/spec-sync.md): generates the diagrams and tables derived from factory data files.

A generated block lives between two marker lines in a Markdown file:

    <!-- generated:NAME:start (do not edit; run factory/scripts/spec_generate.py) -->
    ...
    <!-- generated:NAME:end -->

Usage:
    spec_generate.py           rewrite the blocks in place
    spec_generate.py --check   exit 1 if any block is out of date (used in CI)

Because the blocks are produced from the data files, they cannot drift from them.
"""
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def pipeline_diagram() -> str:
    data = yaml.safe_load((ROOT / "factory/pipeline.yaml").read_text())
    lines = ["```mermaid", "flowchart LR"]
    prev = None
    for i, stage in enumerate(data["stages"], 1):
        sid = stage["id"]
        agents = ", ".join(stage["agents"]) or "CI only"
        lines.append(f'  {sid}["{i} {stage["name"]}<br/>{agents}"]')
        if prev:
            lines.append(f"  {prev} --> {sid}")
        prev = sid
        if stage.get("gate"):
            gate = data["gates"][stage["gate"]]
            lines.append(f'  {sid}_gate{{{{"{gate["label"]}<br/>{gate["decider"]} decides"}}}}')
            lines.append(f"  {sid} --> {sid}_gate")
            prev = f"{sid}_gate"
    lines.append("```")
    return "\n".join(lines)


LEVELS = {
    "owner": "the developer decides (a card, the work waits)",
    "report": "The agent decides and tells the developer in the digest",
    "silent": "The agent decides, nothing is reported",
}


def autonomy_table() -> str:
    data = yaml.safe_load((ROOT / "factory/autonomy.yaml").read_text())
    rows = ["| Who decides | Type | What it covers | Can move |", "|---|---|---|---|"]
    for level in LEVELS:
        for t in data["types"]:
            if t["level"] == level:
                rows.append(f'| {level} | `{t["id"]}` | {t["what"]} | {"no" if t["fixed"] else "yes"} |')
    unknown = sorted({t["level"] for t in data["types"]} - set(LEVELS))
    if unknown:
        raise SystemExit(f"autonomy.yaml: unknown level(s) {unknown}")
    legend = "\n".join(f"- **{k}**: {v}" for k, v in LEVELS.items())
    return f"{legend}\n\n" + "\n".join(rows)


# name -> (file with the block, generator)
BLOCKS = {
    "pipeline-diagram": ("factory/pipeline.md", pipeline_diagram),
    "autonomy-table": ("factory/autonomy.md", autonomy_table),
}


def main() -> int:
    check = "--check" in sys.argv[1:]
    stale = []
    for name, (rel, make) in BLOCKS.items():
        path = ROOT / rel
        text = path.read_text()
        pattern = re.compile(
            rf"(<!-- generated:{re.escape(name)}:start[^\n]*-->\n)(?:.*?\n)??(<!-- generated:{re.escape(name)}:end -->)", re.S
        )
        if not pattern.search(text):
            raise SystemExit(f"{rel}: markers for generated block '{name}' not found")
        updated = pattern.sub(lambda m: m.group(1) + make() + "\n" + m.group(2), text)
        if updated != text:
            stale.append(f"{rel} ({name})")
            if not check:
                path.write_text(updated)
    if check and stale:
        print("Out of date: " + ", ".join(stale) + ". Run: python3 factory/scripts/spec_generate.py")
        return 1
    print(("Up to date." if not stale else "Updated: " + ", ".join(stale)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
