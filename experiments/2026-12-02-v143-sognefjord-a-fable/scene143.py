#!/usr/bin/env python3
"""Scene dump of a local sognefjord A replay (v143): the map near my core, then per round r0..R the builders' tiles
(mine "a<id>", theirs "b<id>") and every building placed / removed within the window, plus my DL / race marks.
  python3 -I scene143.py REPLAY [R=80] [x0 x1 y0 y1]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

rep = sys.argv[1]
R = int(sys.argv[2]) if len(sys.argv) > 2 else 80
x0, x1, y0, y1 = (int(v) for v in sys.argv[3:7]) if len(sys.argv) > 6 else (0, 17, 4, 18)
dd = D.decode(rep, with_entities=True)
h = dd["header"]
rows = h.get("rows") or h.get("tiles")
print("cores", h["cores"])
if rows:
    print("    " + "".join("%3d" % x for x in range(x0, x1 + 1)))
    for y in range(y0, y1 + 1):
        print("%3d " % y + "".join("%3s" % str(rows[y][x])[:2] for x in range(x0, x1 + 1)))
ins = lambda x, y: x0 <= x <= x1 and y0 <= y <= y1  # noqa: E731
pos = {}
for lf in dd["lifetimes"]:
    if lf["kind"] == "builder_bot":
        p = {lf["born"]: (lf["x"], lf["y"])}
        for r, x, y in lf.get("path", []):
            p[r] = (x, y)
        pos[lf["id"]] = (lf["team"], lf["born"], lf.get("died"), p)
ev = {}
for e in dd["events"]:
    if e[0] > R:
        continue
    k = e[1]
    if k == "place" and e[4] != "builder_bot" and ins(e[5], e[6]):
        ev.setdefault(e[0], []).append("+%s%s(%d,%d)" % (e[3], e[4][:4], e[5], e[6]))
    elif k == "remove" and ins(e[5], e[6]):
        ev.setdefault(e[0], []).append("-%s%s(%d,%d)" % (e[3], e[4][:4], e[5], e[6]))
    elif k == "mine":
        ev.setdefault(e[0], []).append("MINE(%d,%d)" % (e[4], e[5]))
    elif k in ("stdout", "stdout_error") and e[3] == "A":
        for ln in e[5].split("\n"):
            if ln.startswith("DL ") or ln.startswith("race"):
                ev.setdefault(e[0], []).append("[%s]" % ln[:90])
    elif k in ("attack", "heal") and ins(e[4], e[5]):
        ev.setdefault(e[0], []).append("%s%s(%d,%d)->(%d,%d)" % (e[3], k[:3], e[4], e[5], e[6], e[7]))
for r in range(0, R + 1):
    cur = []
    for i, (t, b, d, p) in pos.items():
        if b > r or (d is not None and d < r):
            continue
        last = max((rr for rr in p if rr <= r), default=None)
        if last is None:
            continue
        x, y = p[last]
        if ins(x, y):
            cur.append("%s%d@%d,%d" % (t.lower(), i % 1000, x, y))
    try:
        ti = dd["rounds"][r]["A"]["titanium"]
    except Exception:  # noqa: BLE001
        ti = -1
    print("r%-3d ti=%-4s %s | %s" % (r, ti, " ".join(sorted(cur)), " ".join(ev.get(r, []))))
