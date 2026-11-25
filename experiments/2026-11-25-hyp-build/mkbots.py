#!/usr/bin/env python3
"""Scratch copy of bots/v15 with run entries for the hypothesis build (experiments/2026-11-25-hyp-build).

  python3 -I mkbots.py DEST [--rev REV | --src DIR] NAME=SET[+SET...] ...

DEST must be outside the repo. Without --rev the working tree's bots/v15 is copied; with --rev the tree of that commit
(git archive), so a run sees exactly a commit; with --src a staged copy (the tree a commit will hold). Every entry id_<NAME>.py is make_player(as_cfg(SET, ..., {"cpu.soft_us":
10 ** 9})) over the entries.py names (or JSON dicts) given: cpu.soft_us fixed (architecture 12 F4) so the time branch
is deterministic. Diagnosis entries only, never uploaded. Prints the sha256 of the copied tree."""
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def main():
    a = sys.argv[1:]
    dest = os.path.abspath(a.pop(0))
    if dest.startswith(ROOT + "/"):
        raise SystemExit("DEST must be outside the repo")
    rev = None
    src = os.path.join(ROOT, "bots", "v15")
    if a and a[0] == "--rev":
        a.pop(0)
        rev = a.pop(0)
    elif a and a[0] == "--src":
        a.pop(0)
        src = os.path.abspath(a.pop(0))
    d = os.path.join(dest, "v15")
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(dest, exist_ok=True)
    if rev is None:
        shutil.copytree(src, d, ignore=shutil.ignore_patterns("__pycache__"))
    else:
        tar = subprocess.run(["git", "archive", rev, "bots/v15"], cwd=ROOT, capture_output=True, check=True).stdout
        subprocess.run(["tar", "-x", "-C", dest, "--strip-components=1"], input=tar, check=True)
    tree = hashlib.sha256()
    for f in sorted(os.listdir(d)):
        if f.endswith(".py"):
            tree.update(f.encode() + b"\0" + open(os.path.join(d, f), "rb").read())
    for spec in a:
        name, sets = spec.split("=", 1)
        parts = []
        for s in sets.split("+"):
            parts.append(s if not s.startswith("{") else repr(json.loads(s)))
        body = ('"""hypothesis-build run entry (experiments/2026-11-25-hyp-build): diagnosis only, never uploaded."""\n'
                "from botcore import make_player\nfrom params import as_cfg\nfrom entries import *  # noqa: F401,F403\n\n"
                "_Base = make_player(as_cfg(%s, {\"cpu.soft_us\": 10 ** 9}))\n\n\nclass Player(_Base):\n    pass\n"
                % ", ".join(parts))
        with open(os.path.join(d, "id_%s.py" % name), "w") as fh:
            fh.write(body)
    print("%s <- %s; tree sha256 %s; entries %s" % (d, ("bots/v15 at " + rev) if rev else src.replace(ROOT + "/", ""), tree.hexdigest()[:16],
                                                                 ", ".join("id_%s.py" % s.split("=")[0] for s in a)))


if __name__ == "__main__":
    main()
