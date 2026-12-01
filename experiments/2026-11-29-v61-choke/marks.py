"""v61 choke build: count the debug.mark stdout lines (`DL <decision> <method> ...`, `mapid ...`) per local game and seat
(decode.overlays), for the switch-firing check ("켜졌나").  Usage: python3 -I marks.py PATTERN REP [REP ...]
PATTERN: a substring the decision+method must contain (e.g. raid.ferry, choke., mapid); prints counts and first rounds."""
import collections
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

pat = sys.argv[1]
for rp in sys.argv[2:]:
    ov = decode.overlays(rp)
    team = ov["team"]
    c = collections.Counter()
    first = {}
    for r, i, txt in ov["stdout"]:
        for ln in txt.splitlines():
            ln = ln.strip()
            if ln.startswith("DL "):
                key = " ".join(ln.split()[1:3])
            elif ln.startswith("mapid"):
                key = " ".join(ln.split()[:2])
            else:
                continue
            if pat not in key:
                continue
            k = (team.get(i, "?"), key)
            c[k] += 1
            first.setdefault(k, r)
    print(os.path.basename(rp)[:-4], " ".join("%s:%s=%d@r%d" % (k[0], k[1], n, first[k]) for k, n in sorted(c.items())) or "-")
