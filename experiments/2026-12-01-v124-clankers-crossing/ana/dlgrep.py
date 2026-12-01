"""Our stdout lines (DL marks) in a decoded local game matching a regex, rounds R0-R1, with the unit's tile.
usage: dlgrep.py DEC.json SEAT REGEX [R0 R1]"""
import sys, json, re

d = json.load(open(sys.argv[1]))
seat, rx = sys.argv[2], re.compile(sys.argv[3])
R0, R1 = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (0, 9999)
for e in d['events']:
    if e[1] in ('stdout', 'stdout_error') and e[3] == seat and R0 <= e[0] <= R1:
        for ln in e[5].splitlines():
            if rx.search(ln):
                print(e[0], e[2], ln[:150])
