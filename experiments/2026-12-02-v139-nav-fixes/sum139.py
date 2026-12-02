#!/usr/bin/env python3
"""Summary of v139 paired games (us = our seat; every result read as us-W/L).
  python3 -I sum139.py RES.jsonl [RES ...] [--ref v75] [--arms KT,BW,KB] [--cells]
Prints: games with a failure / traceback / TLE per arm; for every arm against the reference on the same
(opp, map, seat, seed): pairs, same game (winner, turns and both Ti equal), W->L, L->W, the listed flips, and the
navigation numbers (median of first raid spike round spk1, first arrival beside the enemy core arr1, back steps rev;
counted on pairs where both have a value). --cells: one line per (map, seat) with the flips and the same-game count."""
import json
import statistics
import sys

args = [a for a in sys.argv[1:] if not a.startswith("--")]
ref = sys.argv[sys.argv.index("--ref") + 1] if "--ref" in sys.argv else "v75"
files = [a for a in args if a.endswith(".jsonl")]
R = {}
for f in files:
    for line in open(f):
        d = json.loads(line)
        R[(d["us"], d["opp"], d["map"], d["seat"], int(d["seed"]))] = d
arms = sys.argv[sys.argv.index("--arms") + 1].split(",") if "--arms" in sys.argv else \
    sorted(set(k[0] for k in R) - {ref})


def bad(d):
    return d.get("fail") or d.get("tb") or d.get("tle")


for a in [ref] + arms:
    b = [(k, d.get("fail") and d.get("out", "")[:60], d.get("tb"), d.get("tle")) for k, d in R.items() if k[0] == a and bad(d)]
    n = sum(1 for k in R if k[0] == a)
    mx = max([d.get("max_us") or 0 for k, d in R.items() if k[0] == a] or [0])
    print("%-5s games=%d bad=%d max_us=%d %s" % (a, n, len(b), mx, b[:4]))


def same(x, y):
    return all(x.get(f) == y.get(f) for f in ("us_w", "turns", "us_ti", "op_ti"))


def med(v):
    return statistics.median(v) if v else None


for a in arms:
    wl, lw, sm, n = [], [], 0, 0
    sp, ar, rv = [], [], []
    cells = {}
    for k, d in sorted(R.items()):
        if k[0] != a:
            continue
        r = R.get((ref,) + k[1:])
        if r is None or r.get("fail") or d.get("fail"):
            continue
        n += 1
        c = cells.setdefault((k[2], k[3]), [0, 0, 0, 0])
        c[0] += 1
        if same(d, r):
            sm += 1
            c[1] += 1
        if r["us_w"] and not d["us_w"]:
            wl.append(k[1:])
            c[2] += 1
        if not r["us_w"] and d["us_w"]:
            lw.append(k[1:])
            c[3] += 1
        if d.get("spk1") is not None and r.get("spk1") is not None:
            sp.append(d["spk1"] - r["spk1"])
        if d.get("arr1") is not None and r.get("arr1") is not None:
            ar.append(d["arr1"] - r["arr1"])
        if d.get("rev") is not None and r.get("rev") is not None:
            rv.append(d["rev"] - r["rev"])
    print("\n%s vs %s: pairs=%d same=%d W->L=%d L->W=%d | d(spk1) med=%s n=%d | d(arr1) med=%s n=%d | d(rev) med=%s sum=%d"
          % (a, ref, n, sm, len(wl), len(lw), med(sp), len(sp), med(ar), len(ar), med(rv), sum(rv)))
    print("  W->L", wl)
    print("  L->W", lw)
    if "--cells" in sys.argv:
        for (m, s), c in sorted(cells.items()):
            if c[2] or c[3] or c[1] != c[0]:
                print("  %-11s %s pairs=%d same=%d W->L=%d L->W=%d" % (m, s, c[0], c[1], c[2], c[3]))

if "--pup" in sys.argv:
    print("\npuppet games (us-W/L, end round, our Ti / their Ti, spk1, first mine, cmine, arr1, rev, osc, bump waits)")
    for k in sorted(set(k[1:] for k in R if k[1].startswith("pup:"))):
        for a in [ref] + arms:
            d = R.get((a,) + k)
            if d is None or d.get("fail"):
                continue
            nv = d.get("nav") or {}
            print("  %-26s %s s%d %-4s %s r%-4s %5s/%-5s spk1=%-4s mine1=%-14s cmine=%-4s arr1=%-4s rev=%-3s osc=%-3s bw=%s tle=%s tb=%s"
                  % (k[0][4:], k[2], k[3], a, "W" if d["us_w"] else "L", d.get("turns"), d.get("us_ti"), d.get("op_ti"),
                     d.get("spk1"), d.get("mine1"), d.get("cmine"), d.get("arr1"), d.get("rev"), d.get("osc"),
                     nv.get("nav.bump_wait wait", 0), d.get("tle"), d.get("tb")))
