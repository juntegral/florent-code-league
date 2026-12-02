#!/usr/bin/env python3
"""Print one seat's stdout lines from a local replay that match the v145 marks (or a given substring).
  python3 -I marks145.py REPLAY SEAT [SUBSTR ...]   (default: DL front.guard / DL race.detach / pocket.spike / race-drop)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402

KEYS = ("DL front.guard", "DL race.detach", "pocket.spike", "race-drop", "DL side.spike")


def main():
    rep, seat = sys.argv[1], sys.argv[2]
    keys = tuple(sys.argv[3:]) or KEYS
    d = D.decode(rep, with_entities=False)
    for e in d["events"]:
        if e[1] in ("stdout", "stdout_error") and e[3] == seat:
            for line in e[5].splitlines():
                if any(k in line for k in keys):
                    print(e[0], line[:200])


if __name__ == "__main__":
    main()
