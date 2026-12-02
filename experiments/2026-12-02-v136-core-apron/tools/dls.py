"""dls.py DECODED.json SEAT PATTERN [R0 R1] : stdout lines of SEAT matching PATTERN (substring, | separated), with round."""
import json
import sys

d = json.load(open(sys.argv[1]))
seat = sys.argv[2]
pats = sys.argv[3].split("|")
r0 = int(sys.argv[4]) if len(sys.argv) > 4 else 0
r1 = int(sys.argv[5]) if len(sys.argv) > 5 else 9999
for e in d["events"]:
    if e[1] in ("stdout", "stdout_error") and e[3] == seat and r0 <= e[0] <= r1:
        for ln in e[5].splitlines():
            if any(p in ln for p in pats):
                print(e[0], ln[:220])
