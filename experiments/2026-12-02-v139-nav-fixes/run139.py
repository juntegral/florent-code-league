#!/usr/bin/env python3
"""Paired local games for v139 (docs/build-v139-nav-fixes-2026-12-02.md): run128.py's game, counts and puppets (v120 /
v117 / v123 / v124 / v128 puppet folders; pup:<slug> built on SCRATCH/up/v75), plus the navigation numbers:
  spk1   first round a spike of ours stands on the enemy half (nearer the enemy core block than ours, Chebyshev)
  mine1  [round, x, y] of our first mine; mines = every mine of ours born before r120 [round, x, y];  cmine = first round of our mine on the tile given by --cmine X,Y (or None)
  rev    rounds (r < 400) in which one of our builders stepped back onto the tile it held two rounds before (any half;
         run122's osc = the same on the enemy half only)
  nav    counts and first rounds of the v139 marks (DL nav.bump_wait wait / detour, DL nav.known_terrain load)
  python3 -I run139.py SCRATCH JOBS.txt OUT.jsonl [--par N] [--keep] [--cmine X,Y]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-02-v128-dovre-a-fable"))
import run128  # noqa: E402

run122 = run128.run122
_R = run128._R
for _d in sorted(os.listdir(os.path.join(ROOT, "experiments"))):    # every puppet folder (newest first after the inserts)
    if os.path.isdir(os.path.join(ROOT, "experiments", _d, "puppets")) and "experiments/%s/puppets" % _d not in _R.PUPS:
        _R.PUPS.append("experiments/%s/puppets" % _d)
_R.PUPS.insert(0, "experiments/2026-12-02-v139-nav-fixes/puppets")
CM = None
if "--cmine" in sys.argv:
    CM = tuple(int(v) for v in sys.argv[sys.argv.index("--cmine") + 1].split(","))


def cheb(x, y, c):
    return max(max(c[0] - x, 0, x - (c[0] + 1)), max(c[1] - y, 0, y - (c[1] + 1)))


def extra(rep, seat):
    dd = _R.D.decode(rep, with_entities=True)
    cores = {c["team"]: tuple(c["pos"]) for c in dd["header"]["cores"]}
    M = cores[seat]
    E = cores["B" if seat == "A" else "A"]
    spk1 = None
    mine1 = None
    cmine = None
    rev = 0
    mines = []
    for l in dd["lifetimes"]:
        if l["team"] != seat:
            continue
        k = l["kind"]
        if k == "spike" and cheb(l["x"], l["y"], E) < cheb(l["x"], l["y"], M):
            if spk1 is None or l["born"] < spk1:
                spk1 = l["born"]
        elif k == "mine":
            if l["born"] < 120:
                mines.append([l["born"], l["x"], l["y"]])
            if mine1 is None or l["born"] < mine1[0]:
                mine1 = [l["born"], l["x"], l["y"]]
            if CM is not None and (l["x"], l["y"]) == CM and (cmine is None or l["born"] < cmine):
                cmine = l["born"]
        elif k == "builder_bot":
            path = [(l["born"], l["x"], l["y"])] + [tuple(p) for p in l.get("path", [])]
            for (r0, x0, y0), (r1, x1, y1), (r2, x2, y2) in zip(path, path[1:], path[2:]):
                if r2 >= 400:
                    break
                if (x2, y2) == (x0, y0) and (x1, y1) != (x0, y0) and r2 - r0 <= 2:
                    rev += 1
    nav = {}
    for e in dd["events"]:
        if e[1] in ("stdout", "stdout_error") and e[3] == seat:
            for k in ("nav.bump_wait wait", "nav.bump_wait detour", "nav.known_terrain load"):
                c = e[5].count("DL " + k)
                if c:
                    nav[k] = nav.get(k, 0) + c
                    nav.setdefault(k + "_r", e[0])
    return {"spk1": spk1, "mine1": mine1, "cmine": cmine, "mines": sorted(mines), "rev": rev, "nav": nav}


_inner = run128.play


def play(job):
    S, (us, opp, m, seat, seed) = job
    keep = run128.KEEP
    run128.KEEP = True
    try:
        d = _inner(job)
    finally:
        run128.KEEP = keep
    rep = run128._rep(S, us, opp, m, seat, seed)
    if not d.get("fail") and os.path.exists(rep):
        try:
            d.update(extra(rep, seat))
        except Exception as ex:  # noqa: BLE001
            d["dec139"] = str(ex)[:80]
    if not keep:
        try:
            os.remove(rep)
        except OSError:
            pass
    return d


if __name__ == "__main__":
    run122.KEEP = True
    run122.play = play
    run122.main()
