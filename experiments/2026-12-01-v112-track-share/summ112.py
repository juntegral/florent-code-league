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


cells = defaultdict(list)
for k, o in sorted(R.items()):
    if k[0] != arm:
        continue
    b = R.get(("v75",) + k[1:])
    acted = o.get("tr_pick", 0) or o.get("ic_spike", 0) or o.get("ic_go", 0)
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
tot = defaultdict(int)
for c in cells.values():
    for r in c:
        tot["games"] += 1
        tot["new_l"] += "NEW-L" in r[-1]
        tot["l2w"] += "L->W" in r[-1]
        tot["err"] += "ERR" in r[-1]
print(dict(tot))
