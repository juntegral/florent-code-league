"""Per-cell table of v112 results in us terms (docs/build-v112-track-share-2026-12-01.md).
  python3 -I summ112.py RES.jsonl [ARM]
Per (map, seat, opp, seed): arm W/L, base W/L ('=' when the arm game had no switch action: it is the base game), Ti us,
track.share picks / uses, intercept spikes / go / enemy builders killed beside an intercept spike, our harvesters lost.
Flags: NEW-L (base W, arm L), L->W, ERR (traceback / TLE / puppet error / failed run)."""
import json
import sys
from collections import defaultdict

res = sys.argv[1]
arm = sys.argv[2] if len(sys.argv) > 2 else "A2"
R = {}
for line in open(res):
    o = json.loads(line)
    R[(o["us"], o["opp"], o["map"], o["seat"], int(o["seed"]))] = o


def wl(o):
    if o is None:
        return "?"
    if o.get("fail"):
        return "F"
    return "W" if o["us_w"] else "L"


def err(o):
    return o is not None and (o.get("fail") or o.get("tb") or o.get("tle") or o.get("pup_err"))


import os
SAME = set()     # "#= v75 OPP MAP SEAT SEED" in jobs112.txt: the base is seed-invariant there; read its seed-1 game
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "jobs112.txt")):
    f = l.split()
    if l.startswith("#= ") and len(f) == 6:
        SAME.add((f[2], f[3], f[4], int(f[5])))
cells = defaultdict(list)
for k, o in sorted(R.items()):
    if k[0] != arm:
        continue
    b = R.get(("v75",) + k[1:])
    if b is None and k[1:] in SAME:
        b = R.get(("v75",) + k[1:4] + (1,))
    if (k[2], k[3]) in (("andoya", "A"), ("aland", "A")) and not arm.startswith("A4"):
        acted = o.get("tr_use", 0)      # land.intercept is live in the base there (addbase112.py LIVE)
    else:
        acted = o.get("tr_pick", 0) or o.get("ic_spike", 0) or o.get("ic_go", 0) or o.get("zg", 0)
    bw = wl(b) if b is not None else ("=" if not acted else "?")
    aw = wl(o)
    flag = ""
    eff_b = aw if bw == "=" else bw
    if eff_b == "W" and aw == "L":
        flag = "NEW-L"
    elif eff_b == "L" and aw == "W":
        flag = "L->W"
    if err(o) or err(b):
        flag += " ERR"
    cells[(k[2], k[3])].append((k[1], k[4], aw, bw, o.get("turns"), o.get("us_ti"), b.get("us_ti") if b else None,
                                o.get("tr_pick", 0), o.get("tr_use", 0), o.get("ic_spike", 0), o.get("ic_go", 0),
                                o.get("ic_kills", 0), o.get("harv_lost"), b.get("harv_lost") if b else None, flag))
for c in sorted(cells):
    print("== %s %s" % c)
    for r in cells[c]:
        print("  %-22s s%-2d %s/%s r%-4s Ti %s/%s pick %d use %d sp %d go %d kill %d harvL %s/%s %s" % r)
if "--md" in sys.argv:
    # one row per (cell, opponent): arm wins / base wins over the seeds, the seeds, flips, marks summed, harvesters lost
    print("\n| 칸 | 상대 | 씨앗 | 팔 W | 바탕 W | 뒤집힘 | pick / use | 요격 가시 / go / 죽인 적 | 하베스터 잃음 팔 / 바탕 |")
    print("|---|---|---|---|---|---|---|---|---|")
    for c in sorted(cells):
        by = defaultdict(list)
        for r in cells[c]:
            by[r[0]].append(r)
        for opp in sorted(by):
            rs = by[opp]
            n = len(rs)
            aw = sum(r[2] == "W" for r in rs)
            bw = sum((r[2] if r[3] == "=" else r[3]) == "W" for r in rs)
            unk = sum(r[3] == "?" for r in rs)
            fl = ", ".join("s%d %s" % (r[1], r[-1].strip()) for r in rs if r[-1].strip())
            hl = "%s / %s" % (sum(r[12] or 0 for r in rs), sum((r[12] if r[3] == "=" else r[13]) or 0 for r in rs))
            sd = ",".join(str(r[1]) for r in rs)
            print("| %s %s | %s | %s | %d/%d | %d/%d%s | %s | %d / %d | %d / %d / %d | %s |" % (
                c[0], c[1], opp, sd, aw, n, bw, n, " (?%d)" % unk if unk else "", fl or "-",
                sum(r[7] for r in rs), sum(r[8] for r in rs), sum(r[9] for r in rs), sum(r[10] for r in rs),
                sum(r[11] for r in rs), hl))
tot = defaultdict(int)
for c in cells.values():
    for r in c:
        tot["games"] += 1
        tot["new_l"] += "NEW-L" in r[-1]
        tot["l2w"] += "L->W" in r[-1]
        tot["err"] += "ERR" in r[-1]
        if r[3] in ("W", "L"):
            tot["paired"] += 1
            tot["same_ti"] += r[5] == r[6]      # the arm game and the base game ended with the same Ti (same game)
print(dict(tot))
