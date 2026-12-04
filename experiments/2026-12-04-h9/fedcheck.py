"""H9: for each enemy spike touching our core's inlets / core (as delay.py), was a conveyor / splitter of ours on an inlet
tile out of every enemy spike's 8 tiles (the "fed" case: H9 keeps the old urgency) 5 rounds after its birth, and did
our side spike come within 30 rounds. Replay truth, not the bot's memory.
  python3 -I experiments/2026-12-04-h9/fedcheck.py DIR [DIR...]"""
import collections
import glob
import os
import sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
from decode import decode  # noqa: E402

for D in [a for a in sys.argv[1:] if a != "-v"]:
    c = collections.Counter()
    for p in sorted(glob.glob(os.path.join(D, "*.r26"))):
        T = os.path.basename(p)[:-4].split("_")[-3]
        E = "B" if T == "A" else "A"
        d = decode(p)
        ev = [e for e in d["events"] if e[1] in ("place", "remove")]
        w = "W" if d["result"]["winner"] == T else "L"
        cx, cy = [k for k in d["header"]["cores"] if k["team"] == T][0]["pos"]
        foot = {(cx, cy), (cx + 1, cy), (cx, cy + 1), (cx + 1, cy + 1)}
        inl = {(x + dx, y + dy) for x, y in foot for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - foot
        ring = inl | foot

        def hits(x, y):
            return any(max(abs(x - a), abs(y - b)) <= 1 and (x, y) != (a, b) for a, b in ring)
        births = [(e[0], e[5], e[6]) for e in ev if e[1] == "place" and e[3] == E and e[4] == "spike" and hits(e[5], e[6])]
        ours = [(e[0], e[5], e[6]) for e in ev if e[1] == "place" and e[3] == T and e[4] == "spike"]
        for r0, x, y in births:
            live = {}
            for e in ev:
                if e[0] > r0 + 5:
                    break
                if e[1] == "place":
                    live[e[2]] = e
                elif e[2] in live:
                    del live[e[2]]
            spk = [(v[5], v[6]) for v in live.values() if v[3] == E and v[4] == "spike"]
            fed = any(v[3] == T and v[4] in ("conveyor", "splitter") and (v[5], v[6]) in inl and
                      not any(max(abs(v[5] - a), abs(v[6] - b)) <= 1 for a, b in spk) for v in live.values())
            ans = any(r0 <= r <= r0 + 30 and max(abs(a - x), abs(b - y)) == 1 for r, a, b in ours)
            c[(w, "fed" if fed else "starved", "ans30" if ans else "no30")] += 1
            if "-v" in sys.argv:
                print("   ", os.path.basename(p), r0, (x, y), w, "fed" if fed else "starved", "ans30" if ans else "no30")
    print("==", D)
    for k in sorted(c):
        print(" ", k, c[k])
