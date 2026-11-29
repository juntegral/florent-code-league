#!/usr/bin/env python3
"""v63 per-map verdict (docs/build-v63-adopt-2026-11-29.md) from run_adopt.py output and its replays.
Connected Ti harvesters (graphfeat flow conn_ti via the top-7 study's analyze(); a game that ended earlier counts 0).
Per map and seat (A / B) of the arm: r50 / r100 conn Ti summed over seeds, against V60 (base) in the same seat and seed of
base v base; wins vs RUSHT / CUTT against base's in the same seat. Keep = in both seats r100 sum >= V60's and no game vs
RUSHT / CUTT lost that base won in that seat. Safety totals: errors, over10, tracebacks, tled.
  python3 -I summarize.py RES.jsonl REPDIR [ARM ...]   (default arm: new)"""
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-top7-study"))
from extract import analyze  # noqa: E402

res = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
rep = sys.argv[2]
arms = sys.argv[3:] or ["new"]


def conn(r):
    try:
        _, N, sides = analyze(os.path.join(rep, r["tag"] + ".replay26"))
    except Exception:  # noqa: BLE001
        return None
    out = {}
    for t in "AB":
        f = sides[t]["flow"]
        out[t] = [((f.get(k) or {}).get("conn_ti") or 0) if r["turns"] and r["turns"] >= k else 0 for k in (50, 100)]
    return out


safety = defaultdict(int)
base = {}       # (map, seed, seat) -> [c50, c100]
games = []
for r in res:
    c = conn(r)
    r["c"] = c
    safety["errors"] += sum(r["errors"].values())
    safety["over10"] += sum(r["over10"].values())
    safety["tracebacks"] += r["tracebacks"]
    safety["tled"] += sum(r["tled"].values())
    safety["games"] += 1
    a, b = r["A"].split("/")[0], r["B"].split("/")[0]
    if a == "base" and b == "base" and r["A"] == r["B"] and c:
        base[(r["map"], r["seed"], "A")] = c["A"]
        base[(r["map"], r["seed"], "B")] = c["B"]
print("safety", dict(safety))

for arm in arms:
    print("== arm", arm)
    rows = defaultdict(lambda: {"n50": 0, "n100": 0, "b50": 0, "b100": 0, "w": 0, "n": 0, "opp": {}})
    for r in res:
        a, b = r["A"].split("/")[0], r["B"].split("/")[0]
        for seat, me, other, oth_ent in (("A", a, b, r["B"]), ("B", b, a, r["A"])):
            if me != arm:
                continue
            k = (r["map"], seat)
            row = rows[k]
            if oth_ent == "base/v60log":
                ref = base.get((r["map"], r["seed"], seat))
                if r["c"] is None or ref is None:
                    continue
                row["n50"] += r["c"][seat][0]
                row["n100"] += r["c"][seat][1]
                row["b50"] += ref[0]
                row["b100"] += ref[1]
                row["n"] += 1
                row["w"] += r["winner"] == seat
            else:
                o = oth_ent.split("/")[1]
                bw = None
                for q in res:
                    if q["map"] == r["map"] and q["seed"] == r["seed"] and \
                            ((seat == "A" and q["A"] == "base/v60log" and q["B"] == oth_ent) or
                             (seat == "B" and q["B"] == "base/v60log" and q["A"] == oth_ent)):
                        bw = q["winner"] == seat
                row["opp"][o] = (r["winner"] == seat, bw)
    maps = sorted(set(m for m, s in rows))
    for m in maps:
        keep = True
        parts = []
        for seat in "AB":
            row = rows.get((m, seat))
            if row is None:
                keep = False
                continue
            newloss = [o for o, (w, bw) in row["opp"].items() if bw and not w]
            if row["n"] == 0 or row["n100"] < row["b100"] or newloss:
                keep = False
            opp = " ".join("%s:%s/%s" % (o, "W" if w else "L", "-" if bw is None else ("W" if bw else "L"))
                           for o, (w, bw) in sorted(row["opp"].items()))
            parts.append("%s r50 %d/%d r100 %d/%d wins %d/%d %s" % (seat, row["n50"], row["b50"], row["n100"],
                                                                     row["b100"], row["w"], row["n"], opp))
        print("%-10s %s | %s" % (m, "KEEP" if keep else "drop", " | ".join(parts)))
