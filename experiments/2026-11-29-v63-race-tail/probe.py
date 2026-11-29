#!/usr/bin/env python3
"""v63 race-tail probes (docs/build-v62-race-opt-2026-11-29.md, v63 section): play schedule variants of one map vs idle
(both seats, seed 1) and print titanium collected / end stock / tracebacks per variant.
  python3 -I probe.py MAP BASE SCR [VARIANT ...]     (BASE = an mkup.py v60log folder; no VARIANT = all of the map's)"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "2026-11-29-v62-race-opt"))
from evalsched import Evaluator, load_scheds  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def cp(seat):
    return {"src": seat["src"], "team": seat["team"], "final": seat["final"], "spawns": list(seat["spawns"]),
            "deaths": list(seat["deaths"]), "ops": {k: list(v) for k, v in seat["ops"].items()}}


def last_harv(ops):
    for a in reversed(ops):
        if a[0] == "b" and a[2] == "harvester":
            return a[3], a[4]


def inari_pulse(r0=349, r1=995, keep=0, k=6):
    def f(seat):
        s = cp(seat)
        x, y = last_harv(s["ops"][k])
        s["deaths"][k] = None
        s["ops"][k].append(("q", r0, r1, x, y, keep))
        return s
    return f


def pulse_end(k, r1, i=-1):
    def f(seat):
        s = cp(seat)
        a = s["ops"][k][i]
        s["ops"][k][i] = (a[0], a[1], r1) + tuple(a[3:])
        return s
    return f


def chain(*fs):
    def f(seat):
        for g in fs:
            seat = g(seat)
        return seat
    return f


INARI_WALK_A = [(1, 13), (2, 13), (3, 13), (4, 13), (4, 12), (4, 11), (4, 10)]  # path.py inari seat A r150 (0,13)->(4,10)


def inari_reuse(k=4, j=6, r=99):
    """builder k walks to builder j's spawn and plays j's order (j is not spawned: one builder spawn saved; stock for
    tiebreak 3). Seat B walks the point mirror (43 - x, 23 - y)."""
    def f(seat):
        s = cp(seat)
        mir = s["spawns"][0][1] > 20
        walk = [((43 - x, 23 - y) if mir else (x, y)) for x, y in INARI_WALK_A]
        s["ops"][k] = s["ops"][k] + [("m", r + i, x, y) for i, (x, y) in enumerate(walk)] + s["ops"][j]
        s["deaths"][k] = s["deaths"][j]
        del s["ops"][j]
        s["spawns"] = s["spawns"][:j]
        s["deaths"] = s["deaths"][:j]
        return s
    return f


VARIANTS = {
    "inari": {
        "base": lambda s: s,
        "q349-995": inari_pulse(),
        "q349-993": inari_pulse(r1=993),
        "q349-997": inari_pulse(r1=997),
        "q349-999": inari_pulse(r1=999),
        "reuse4": inari_reuse(),
    },
    "varanger": {
        "base": lambda s: s,
        "b3end993": pulse_end(3, 993),
        "b3end990": pulse_end(3, 990),
        "b3end997": pulse_end(3, 997),
        "b4no983": lambda s: {**cp(s), "ops": {**cp(s)["ops"], 4: cp(s)["ops"][4][:-1]}},
        "b4end977": pulse_end(4, 977, -2),
        "b4end975": pulse_end(4, 975, -2),
        "b4end980": pulse_end(4, 980, -2),
        "b4d983": lambda s: {**cp(s), "deaths": [983 if k == 4 else d for k, d in enumerate(s["deaths"])]},
        "b2d86": lambda s: {**cp(s), "deaths": [86 if k == 2 else d for k, d in enumerate(s["deaths"])]},
        "b2d86b4d983": lambda s: {**cp(s), "deaths": [{2: 86, 4: 983}.get(k, d) for k, d in enumerate(s["deaths"])]},
    },
    "gotland": {"base": lambda s: s},
    "oresund": {"base": lambda s: s},
}

if __name__ == "__main__":
    m, base, scr = sys.argv[1:4]
    names = sys.argv[4:] or list(VARIANTS[m])
    sc = load_scheds(os.path.join(ROOT, "bots", "v15", "race_sched_data.py"))
    ev = Evaluator(base, scr, sc)
    cands, tags = [], []
    for n in names:
        f = VARIANTS[m][n] if n in VARIANTS[m] else eval(n, dict(globals()))
        for core, seat in sc[m].items():
            cands.append((m, core, f(seat)))
            tags.append((n, core))
    for (n, core), v in zip(tags, ev.run(cands)):
        print("%s %-12s core=%s ti=%d stock=%d tb=%d" % (m, n, core, v[0], v[1], v[2]), flush=True)
