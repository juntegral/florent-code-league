#!/usr/bin/env python3
"""How fixed is the early raider's walk? fano server games since v75 vs OPP with our seat SEAT: per game, the first round an
enemy builder stood within r2 R2 of tile (X, Y) (the v127 gate tile) and the first enemy spike on my half (round, tile).
  python3 -I standcheck.py REPLAYDIR OPP SEAT X Y R2 [RBY]"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

rep, opp, seat = sys.argv[1], sys.argv[2], sys.argv[3]
X, Y, R2 = int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
RBY = int(sys.argv[7]) if len(sys.argv) > 7 else 1000
RFROM = int(sys.argv[8]) if len(sys.argv) > 8 else 0     # count only rounds >= RFROM (the gate's "from")
seen = set()
c = Counter()
for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")):
    r = json.loads(l)
    if r.get("map") != "fano" or r.get("opp") != opp or r.get("seat") != seat or (r.get("version") or 0) < 75 \
            or "result" not in r or r["gid"] in seen:
        continue
    seen.add(r["gid"])
    p = os.path.join(rep, r["gid"] + ".replay26")
    if not os.path.exists(p):
        continue
    d = D.decode(p, with_entities=True)
    th = "B" if seat == "A" else "A"
    cores = {q["team"]: tuple(q["pos"]) for q in d["header"]["cores"]}
    C, E = cores[seat], cores[th]
    first = None
    for lt in d["lifetimes"]:
        if lt["team"] != th or lt["kind"] != "builder_bot":
            continue
        for t, x, y in [(lt["born"], lt["x"], lt["y"])] + [tuple(q) for q in lt.get("path", [])]:
            if t >= RFROM and (x - X) ** 2 + (y - Y) ** 2 <= R2 and (first is None or t < first[0]):
                first = (t, x, y, lt["born"])
    sp = sorted((lt["born"], lt["x"], lt["y"]) for lt in d["lifetimes"] if lt["team"] == th and lt["kind"] == "spike" and
                abs(lt["x"] - C[0]) + abs(lt["y"] - C[1]) < abs(lt["x"] - E[0]) + abs(lt["y"] - E[1]))
    c["games"] += 1
    if first and first[0] <= RBY:
        c["gate_by_rby"] += 1
    print("%s v%s %s: first within r2 %d of (%d,%d): %s | first spike on my half %s" % (
        r["gid"][:8], r.get("version"), "W" if r["result"] == 1 else "L", R2, X, Y,
        "r%d (%d,%d) builder born r%d" % first if first else "-", "r%d (%d,%d)" % sp[0] if sp else "-"))
print(dict(c))
