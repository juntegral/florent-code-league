#!/usr/bin/env python3
"""v90 race-order hill-climb (docs/build-v90-tf-inari-varanger-2026-12-01.md): opt3.py's mutations (one op moved, a swap,
a dropped conveyor/splitter, a tail, pulse ends, deaths, spawns) from TF's newest order, scored vs an idle bot by the whole
r1000 tiebreak (Ti collected, live harvesters, Ti stored) lexicographic (eval90.Ev; the order goes in race_sched_v90).
  python3 -I opt90.py MAP BASE SCR OUT.json DATA.py [--passes 2] [--par 4] [--late 101] [--seats x,y]"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from eval90 import Ev, load  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("map"); ap.add_argument("base"); ap.add_argument("scr"); ap.add_argument("out"); ap.add_argument("data", nargs="+")
ap.add_argument("--passes", type=int, default=2)
ap.add_argument("--par", type=int, default=4)
ap.add_argument("--late", type=int, default=101)
ap.add_argument("--seats", nargs="*")
ap.add_argument("--dry", action="store_true")
ap.add_argument("--only", default="", help="comma list of mutation kinds to keep (one,swap,drop,tail,pulse,death,spawn)")
a = ap.parse_args()
m = a.map
start = {}
for f in a.data:
    for core, seat in load(f)[m].items():
        start[core] = seat
ev = Ev(a.base, a.scr, par=a.par)


def key(v):
    us, th, err, w = v
    return tuple(us) if err == 0 and us[0] >= 0 else (-1, -1, -1)


def cp(seat):
    return {"src": seat["src"], "team": seat["team"], "final": seat["final"], "spawns": list(seat["spawns"]),
            "deaths": list(seat["deaths"]), "ops": {k: list(v) for k, v in seat["ops"].items()}}


def rnd(op):
    return op[1]


def ok(ops):
    return all(rnd(ops[i]) <= rnd(ops[i + 1]) for i in range(len(ops) - 1))


def mutations(seat):
    out = []
    for k, ops in seat["ops"].items():
        for i, op in enumerate(ops):
            if op[0] in ("m", "b", "d") and op[1] <= a.late:
                for d in (-3, -2, -1, 1, 2):
                    if op[1] + d < 0:
                        continue
                    s = cp(seat)
                    s["ops"][k][i] = (op[0], op[1] + d) + tuple(op[2:])
                    if ok(s["ops"][k]):
                        out.append(("one b%d#%d %s r%d %+d" % (k, i, op[0], op[1], d), s))
                if i + 1 < len(ops) and ops[i + 1][0] in ("m", "b", "d"):
                    s = cp(seat)
                    nx = ops[i + 1]
                    s["ops"][k][i] = (nx[0], op[1]) + tuple(nx[2:])
                    s["ops"][k][i + 1] = (op[0], nx[1]) + tuple(op[2:])
                    out.append(("swap b%d#%d r%d/r%d" % (k, i, op[1], nx[1]), s))
            if op[0] == "b" and op[2] in ("conveyor", "splitter"):
                s = cp(seat)
                del s["ops"][k][i]
                out.append(("drop b%d#%d %s" % (k, i, op[2:5]), s))
            if op[0] in ("m", "b", "d") and i > 0:
                for d in (1, 2, 3):
                    if op[1] - d < ops[i - 1][1]:
                        break
                    s = cp(seat)
                    s["ops"][k] = ops[:i] + [(b[0], b[1] - d) + tuple(b[2:]) if b[0] in ("m", "b", "d") else b
                                             for b in ops[i:]]
                    out.append(("tail b%d#%d r%d -%d" % (k, i, op[1], d), s))
            if op[0] in ("p", "q"):
                for j, d in ((1, -1), (1, 1), (2, -1), (2, 1)):
                    s = cp(seat)
                    q = list(op)
                    q[j] += d
                    s["ops"][k][i] = tuple(q)
                    out.append(("pulse b%d %s %+d" % (k, "r0" if j == 1 else "r1", d), s))
        dth = seat["deaths"][k] if k < len(seat["deaths"]) else None
        last = max([op[2] if op[0] in ("p", "q") else op[1] for op in ops], default=0)
        if dth is not None:
            for d in (1, 2, 3):
                if dth - d < last:
                    break
                s = cp(seat)
                s["deaths"][k] = dth - d
                out.append(("death b%d %d -%d" % (k, dth, d), s))
        if k < len(seat["spawns"]) and seat["spawns"][k][0] > 0:
            for d in (-10, -5, -3, -2, -1, 1, 2, 3, 5, 10):
                r0, x, y = seat["spawns"][k]
                if r0 + d < 0:
                    continue
                s = cp(seat)
                s["spawns"][k] = (r0 + d, x, y)
                out.append(("spawn b%d r%d %+d" % (k, r0, d), s))
    return out


best = {}
cores = [tuple(int(t) for t in c.split(",")) for c in a.seats] if a.seats else sorted(start)
for core in cores:
    seat = start[core]
    b0 = ev.run([(m, core, seat)])[0] if not a.dry else ((0, 0, 0), None, 0, None)
    print("seat", core, "start", key(b0), flush=True)
    cur, curk = seat, key(b0)
    hist = []
    for ps in range(a.passes):
        muts = mutations(cur)
        if a.only:
            muts = [x for x in muts if x[0].split()[0] in a.only.split(",")]
        if a.dry:
            import collections
            print(len(muts), collections.Counter(x[0].split()[0] for x in muts)); break
        res = ev.run([(m, core, s) for _, s in muts])
        ranked = sorted(zip(res, range(len(muts))), key=lambda t: key(t[0]), reverse=True)
        print("  pass %d: %d mutations, top %s" % (ps, len(muts), [(muts[j][0], key(v)) for v, j in ranked[:8]]), flush=True)
        if not ranked or key(ranked[0][0]) <= curk:
            break
        v, j = ranked[0]
        print("  pass %d accept %s %s" % (ps, muts[j][0], key(v)), flush=True)
        hist.append(muts[j][0])
        cur, curk = muts[j][1], key(v)
        best["%d,%d" % core] = {"key": curk, "hist": hist, "seat": {**cur, "ops": {str(kk): vv for kk, vv in cur["ops"].items()}}}
        json.dump(best, open(a.out, "w"))
    print("seat", core, "best", curk, flush=True)
