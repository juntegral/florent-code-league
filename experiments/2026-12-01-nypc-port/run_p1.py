#!/usr/bin/env python3
"""P1 track.share smoke (docs/nypc-port-plan-2026-12-01.md 5): one local game at a time (the CPU is shared).

  python3 -I run_p1.py SCRATCH ARM OPP MAP SEAT SEED
SCRATCH/up/v75 is the upload folder of bots/v15 (experiments/2026-11-29-v37/mkup.py SCRATCH/up --src bots/v15).
ARM: off (v75 as built), IC (land.intercept on the seat), ICS (IC + track.share). The arm folders are SCRATCH/arm/<ARM>
(v75 + MAPCFG lines appended). OPP: pup:<slug> (a gauntlet puppet on SCRATCH/up/v75, built as run110.py does) or a folder.
Prints one JSON line: winner, round, Ti, our Tracebacks / TLE turns, the DL marks of land.intercept and track.share
(round of the first of each), puppet errors. The replay is deleted after decoding."""
import gzip
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
import decode as D  # noqa: E402
import mapcodec  # noqa: E402
from mapid_build import board  # noqa: E402

FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
PUPS = ["experiments/2026-11-30-gauntlet/puppets", "experiments/2026-12-01-v86-tf-rush/puppets",
        "experiments/2026-12-01-v91-claim/puppets", "experiments/2026-12-01-v88-hallands-b/puppets",
        "experiments/2026-12-01-v93-fano/puppets"]
CORE = {"andoya": ((2, 5), (20, 5)), "fano": ((3, 3), (11, 11)), "samso": ((3, 5), (21, 19)),
        "hallands": ((1, 1), (28, 28)), "aland": ((3, 3), (27, 27))}
ARMS = {"off": {}, "IC": {"land.intercept": (50, 10, 3, 6)},
        "ICS": {"land.intercept": (50, 10, 3, 6), "track.share": (36, 3)}}


def arm_dir(S, arm, m, seat):
    d = os.path.join(S, "arm", "%s_%s_%s" % (arm, m, seat))
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(os.path.join(S, "up", "v75"), d)
    c = CORE[m][0 if seat == "A" else 1]
    k = "%s@%d,%d" % (m, c[0], c[1])
    v = dict(ARMS[arm])
    if "land.intercept" in v:
        v["land.intercept"] = tuple(v["land.intercept"]) + (c,)
    if v:
        open(os.path.join(d, "mapcfg.py"), "a").write(
            "\n# nypc P1 arm %s (experiments/2026-12-01-nypc-port/run_p1.py)\nMAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n"
            % (arm, k, k, v))
    return d


def pup_dir(S, slug):
    dst = os.path.join(S, "pup", slug)
    if os.path.exists(os.path.join(dst, "pup_cfg.json")):
        return dst
    for p in PUPS:
        f = os.path.join(ROOT, p, slug + ".json.gz")
        if not os.path.exists(f):
            continue
        sc = json.loads(gzip.open(f).read())
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(os.path.join(S, "up", "v75"), dst)
        os.rename(os.path.join(dst, "main.py"), os.path.join(dst, "real_main.py"))
        shutil.copy(os.path.join(ROOT, "experiments", "2026-11-30-gauntlet", "pup_main.py"), os.path.join(dst, "main.py"))
        w, h, rows, _ = board(mapcodec.read(os.path.join(MAPS, sc["map"] + ".map26")))
        walls = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (1, 5)]
        ores = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (2, 4)]
        keep = {k: sc[k] for k in ("E", "own", "rounds", "bots", "throws", "react") if k in sc}
        json.dump({"w": w, "h": h, "walls": walls, "ores": ores, "script": keep},
                  open(os.path.join(dst, "pup_cfg.json"), "w"), separators=(",", ":"))
        return dst
    raise SystemExit("no puppet " + slug)


def main():
    S, arm, opp, m, seat, seed = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], int(sys.argv[6])
    us = arm_dir(S, arm, m, seat)
    od = pup_dir(S, opp[4:]) if opp.startswith("pup:") else opp
    a, b = (us, od) if seat == "A" else (od, us)
    rep = os.path.join(S, "rep", "%s_%s_%s_%s_%d.replay26" % (arm, opp.replace(":", "_"), m, seat, seed))
    os.makedirs(os.path.dirname(rep), exist_ok=True)
    cmd = [FCODE, "run", a, b, os.path.join(MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10", "--json",
           "--replay", rep]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    d = {"arm": arm, "opp": opp, "map": m, "seat": seat, "seed": seed}
    try:
        res = json.loads(p.stdout)
    except ValueError:
        d.update({"fail": True, "out": (p.stdout + p.stderr)[-300:]})
        print(json.dumps(d))
        return
    o = "B" if seat == "A" else "A"
    d.update({"us_w": res.get("winner") == seat, "cond": res.get("win_condition"), "turns": res.get("turns"),
              "us_ti": res.get(seat.lower() + "_titanium_collected"), "op_ti": res.get(o.lower() + "_titanium_collected"),
              "tb": p.stderr.count("Traceback")})
    marks = {}
    tle = pe = 0
    dd = D.decode(rep, with_entities=True)
    for e in dd["events"]:
        if e[1] == "tle" and e[3] == seat:
            tle += 1
        elif e[1] in ("stdout", "stdout_error"):
            if e[3] != seat:
                pe += e[5].count("pup err")
                continue
            d["tb"] += e[5].count("Traceback")
            for ln in e[5].splitlines():
                mm = re.match(r"DL (land\.intercept|track\.share) (\w+)", ln)
                if mm:
                    k = mm.group(1) + " " + mm.group(2)
                    n, r0 = marks.get(k, (0, e[0]))
                    marks[k] = (n + 1, min(r0, e[0]))
    d.update({"tle": tle, "pup_err": pe, "marks": marks})
    os.remove(rep)
    print(json.dumps(d))


if __name__ == "__main__":
    main()
