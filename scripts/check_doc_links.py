#!/usr/bin/env python3
"""check_doc_links.py — verify relative links in Markdown files resolve.

Scans every tracked-ish Markdown file (skipping virtualenvs, git internals
and node-style vendored dirs) and checks that each relative link target
exists on disk. External (http/https/mailto) and pure-anchor links are
ignored.

Usage (from repo root):
  python3 scripts/check_doc_links.py
Exit code 0 when all links resolve, 1 otherwise.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_PARTS = {".git", ".venv", "node_modules", "__pycache__",
              "poe_evidence_app.egg-info", ".agents", ".claude"}

LINK_RE = re.compile(r"\]\((?!https?://|mailto:|#)([^)\s#]+)")


def main() -> int:
    bad: list[str] = []
    for md in sorted(ROOT.rglob("*.md")):
        if SKIP_PARTS & set(md.parts):
            continue
        text = md.read_text(encoding="utf-8", errors="ignore")
        for target in LINK_RE.findall(text):
            target = target.strip("<>")
            if not (md.parent / target).exists():
                bad.append(f"{md.relative_to(ROOT)}: {target}")

    if bad:
        print("Broken relative links:")
        print("\n".join(f"  {b}" for b in bad))
        return 1
    print("All relative Markdown links resolve.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
