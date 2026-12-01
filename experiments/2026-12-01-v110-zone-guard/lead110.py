"""How early the intruder is seen before a harmful build near my critical tiles (docs/build-v110-zone-guard-2026-12-01.md 3.1).
  python3 -I lead110.py REPLAYDIR K [MINVER]
Same games as edgeall110.py. For every enemy spike / turret / launcher / barrier built on or beside (Chebyshev 1) a critical
tile of ours (edge110's definition, on the board of the round before), the nearest enemy builder's Manhattan distance to
that tile and our best builder's, 1, 3, 5 and 10 rounds before. Prints the medians and the share of builds whose builder
was already an intruder (r^2 100 of our core and on our side) 5 rounds before (what guard.zone can see)."""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, HERE)
import graphfeat as G  # noqa: E402
from edgeall110 import MAPS  # noqa: E402

HARM = ("spike", "sentinel", "gunner", "launcher", "barrier")
LAGS = (1, 3, 5, 10)


def man(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def crit_of(st, us, c):
    crit = set()
    for (x, y), e in st.bld.items():
        if e["team"] != us or e["kind"] not in ("harvester", "conveyor", "splitter"):
            continue
        if e["kind"] != "harvester":
            dx = 0 if c[0] <= x <= c[0] + 1 else min(abs(x - c[0]), abs(x - c[0] - 1))
            dy = 0 if c[1] <= y <= c[1] + 1 else min(abs(y - c[1]), abs(y - c[1] - 1))
            if max(dx, dy) > 3:
                continue
        for ddx in (-1, 0, 1):
            for ddy in (-1, 0, 1):
                q = (x + ddx, y + ddy)
                if (ddx or ddy) and st.walkable(*q) and q not in st.bld:
                    crit.add(q)
    return crit


def one(us, path, out):
    th = "B" if us == "A" else "A"
    hist = []
    seen = set()
    for st in G.iter_states(path):
        if st.core[us] is None or st.core[th] is None:
            continue
        c = (st.core[us]["x"], st.core[us]["y"])
        ec = (st.core[th]["x"], st.core[th]["y"])
        snap = ([(e["x"], e["y"]) for e in st.bots[th]], [(e["x"], e["y"]) for e in st.bots[us]])
        new = [e for e in st.ents if e["team"] == th and e["kind"] in HARM and e["id"] not in seen]
        for e in st.ents:
            seen.add(e["id"])
        if new and hist:
            crit = crit_of(prev_st, us, c)
            for e in new:
                t = (e["x"], e["y"])
                if not any(max(abs(t[0] - q[0]), abs(t[1] - q[1])) <= 1 for q in crit):
                    continue
                row = {}
                for lag in LAGS:
                    if len(hist) >= lag:
                        foes, mine = hist[-lag]
                        if foes:
                            row["e%d" % lag] = min(man(f, t) for f in foes)
                            f = min(foes, key=lambda f: man(f, t))
                            row["in%d" % lag] = (f[0] - c[0]) ** 2 + (f[1] - c[1]) ** 2 <= 100 and man(f, c) + 2 <= man(f, ec)
                        if mine:
                            row["u%d" % lag] = min(man(p, t) for p in mine)
                out.append(row)
        hist.append(snap)
        prev_st = st


def med(v):
    v = sorted(v)
    return v[len(v) // 2] if v else None


def main():
    rd, k = sys.argv[1], int(sys.argv[2])
    mv = int(sys.argv[3]) if len(sys.argv) > 3 else 55
    by = defaultdict(list)
    for line in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")):
        o = json.loads(line)
        if o.get("result") != 0 or o.get("map") not in MAPS or (o.get("version") or 0) < mv:
            continue
        p = os.path.join(rd, o["gid"] + ".replay26")
        if os.path.exists(p):
            by[(o["map"], o["seat"])].append((o["version"], o["gid"], p))
    out = []
    n = 0
    for key in sorted(by):
        for (_v, _gid, p) in sorted(by[key])[-k:]:
            try:
                one(key[1], p, out)
                n += 1
            except Exception as ex:  # noqa: BLE001
                print("skip", _gid, str(ex)[:60])
    print("games %d harmful builds near critical %d" % (n, len(out)))
    for lag in LAGS:
        e = [o["e%d" % lag] for o in out if "e%d" % lag in o]
        u = [o["u%d" % lag] for o in out if "u%d" % lag in o]
        i = [o["in%d" % lag] for o in out if "in%d" % lag in o]
        ok = sum(1 for o in out if "e%d" % lag in o and "u%d" % lag in o and o["u%d" % lag] <= o["e%d" % lag] - 1)
        print("lag %2d: enemy dist median %s, ours %s, builder already an intruder %d/%d, ours <= enemy-1 %d/%d" % (
            lag, med(e), med(u), sum(i), len(i), ok, len(e)))


if __name__ == "__main__":
    main()
