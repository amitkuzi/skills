#!/usr/bin/env python3
"""Copy fractal-docs into the skills that depend on it, so each works when installed alone.

Edit only fractal-docs/, then run:  python scripts/sync_fractal_docs.py
CI runs it with --check, which writes nothing and fails if a bundled copy differs.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fractal-docs"
DEPENDENTS = ("csharp-standards", "ai-standards")


def read(path):
    return path.read_text(encoding="utf-8")


def bundle():
    """Return {file name: content} for the bundled copy."""
    match = re.match(r"---\n(.*?)\n---\n+(.*)", read(SOURCE / "SKILL.md"), re.S)
    version = match and re.search(r'^\s+version: "([^"]+)"', match[1], re.M)
    if not version:
        sys.exit("fractal-docs/SKILL.md: frontmatter version not found")
    banner = (
        f"<!-- GENERATED from fractal-docs {version[1]} by scripts/sync_fractal_docs.py."
        " Do not edit here. -->\n\n"
    )
    # Not named SKILL.md: hosts would treat a nested SKILL.md as a second skill.
    return {
        "rules.md": banner + match[2].replace("references/process.md", "process.md"),
        "process.md": banner + read(SOURCE / "references" / "process.md"),
    }


def main():
    check = "--check" in sys.argv[1:]
    stale = []
    for skill in DEPENDENTS:
        for name, content in bundle().items():
            target = ROOT / skill / "references" / "fractal-docs" / name
            if target.exists() and read(target) == content:
                continue
            stale.append(str(target.relative_to(ROOT)))
            if not check:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8", newline="\n")
    if check and stale:
        sys.exit("Out of date, run scripts/sync_fractal_docs.py:\n  " + "\n  ".join(stale))
    print("Updated: " + ", ".join(stale) if stale else "Bundled copies match fractal-docs.")


if __name__ == "__main__":
    main()
