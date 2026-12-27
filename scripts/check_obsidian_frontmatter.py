#!/usr/bin/env python3
"""Scan a directory of Obsidian .md files and verify each YAML frontmatter
block is properly delimited (--- opens then --- closes) and parses cleanly.

Run on the 小红书运营/ dir after generating any book list so the user never
opens Obsidian to a "YAML 语法无效" yellow banner.

Usage:
    python check_obsidian_frontmatter.py <directory>
    python check_obsidian_frontmatter.py   # defaults to cwd
"""
import os
import sys

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML not installed. pip install pyyaml")
    sys.exit(2)


def check_file(path: str) -> tuple[bool, str]:
    with open(path, encoding="utf-8") as f:
        txt = f.read()
    if not txt.startswith("---"):
        return True, "no frontmatter (skipped)"
    # First block must close with a standalone '---' line
    lines = txt.splitlines()
    # find the closing delimiter: a line that is exactly '---'
    close_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            close_idx = i
            break
    if close_idx is None:
        return False, "frontmatter opened with --- but never closed"
    fm = "\n".join(lines[1:close_idx])
    try:
        yaml.safe_load(fm)
        return True, "OK"
    except Exception as e:
        return False, "YAML parse error: " + str(e).split("\n")[0][:80]


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    if not os.path.isdir(d):
        print(f"Not a directory: {d}")
        sys.exit(1)
    bad = []
    total = 0
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".md"):
            continue
        total += 1
        ok, msg = check_file(os.path.join(d, fn))
        if ok:
            print(f"  OK   {fn}: {msg}")
        else:
            bad.append((fn, msg))
            print(f"  FAIL {fn}: {msg}")
    print("-" * 50)
    if bad:
        print(f"{len(bad)}/{total} files have INVALID frontmatter:")
        for fn, msg in bad:
            print(f"  - {fn}: {msg}")
        sys.exit(1)
    else:
        print(f"All {total} .md files: frontmatter valid.")


if __name__ == "__main__":
    main()
