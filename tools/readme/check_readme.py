#!/usr/bin/env python3
"""Check README files and README SVGs.

Usage: python3 -I tools/readme/check_readme.py
  links: every relative link in README.md and README.ko.md (markdown ](...) and
         HTML src="..."/href="...") points to an existing file or folder that git
         tracks (or that this commit adds: pass --staged to count staged files).
  svg:   the SVGs built by tools/readme/build_header.py contain no rx=, ry=,
         stroke-linejoin="round", <script, <foreignObject, <animate, or remote url.
Exit 0 when everything passes, 1 otherwise. Output: one line per item.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
READMES = ["README.md", "README.ko.md"]
SVGS = ["assets/readme/header.svg", "assets/readme/loop.svg"]
LINK = re.compile(r'\]\(([^)\s]+)\)|(?:src|href)="([^"]+)"')
BANNED = ["rx=", "ry=", 'stroke-linejoin="round"', "<script", "<foreignObject", "<animate", "http://", "https://"]


def git_paths():
    args = ["git", "-C", ROOT, "ls-files"]
    paths = set(subprocess.run(args, capture_output=True, text=True, check=True).stdout.split("\n"))
    if "--staged" in sys.argv:
        out = subprocess.run(["git", "-C", ROOT, "diff", "--cached", "--name-only"],
                             capture_output=True, text=True, check=True).stdout
        paths |= set(out.split("\n"))
    paths.discard("")
    return paths


def tracked(rel, paths):
    rel = rel.rstrip("/")
    return rel in paths or any(p.startswith(rel + "/") for p in paths)


def main():
    bad = 0
    paths = git_paths()
    for name in READMES:
        path = os.path.join(ROOT, name)
        text = open(path, encoding="utf-8").read()
        # skip fenced code blocks
        text = re.sub(r"```.*?```", "", text, flags=re.S)
        for m in LINK.finditer(text):
            target = m.group(1) or m.group(2)
            if re.match(r"^(https?:|mailto:|#|data:)", target):
                continue
            rel = target.split("#", 1)[0]
            full = os.path.normpath(os.path.join(os.path.dirname(path), rel))
            exists = os.path.exists(full)
            ok = exists and tracked(os.path.relpath(full, ROOT), paths)
            bad += not ok
            status = "OK       " if ok else ("UNTRACKED" if exists else "MISSING  ")
            print(f"link {status} {name}: {target}")
    for name in SVGS:
        text = open(os.path.join(ROOT, name), encoding="utf-8").read()
        # the xmlns declaration is the only allowed URL
        text = text.replace('xmlns="http://www.w3.org/2000/svg"', "")
        for pat in BANNED:
            n = text.count(pat)
            bad += n > 0
            print(f"svg  {'OK  ' if n == 0 else 'FAIL'} {name}: {pat!r} x{n}")
        print(f"svg  size {name}: {os.path.getsize(os.path.join(ROOT, name))} bytes")
    print(f"problems: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
