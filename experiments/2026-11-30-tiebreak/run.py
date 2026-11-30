#!/usr/bin/env python3
"""Tiebreak probe: v65 vs TF puppet (gauntlet pup dirs) and vs mirror on oresund/varanger/inari, seeds 1-3, both seats.
python3 -I experiments/2026-11-30-tiebreak/run.py UPDIR GAUNTLET_SCRATCH OUT_DIR   (UPDIR/v65 and GAUNTLET_SCRATCH/pup/<cell> must exist)"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
up, g, out = sys.argv[1:4]
FCODE = "/home/user/florent-code-league/.venv/bin/fcode"; MAPS = "/home/user/florent-code-league/maps/"
os.makedirs(out + "/rep", exist_ok=True)
jobs = []
for m in ("oresund", "varanger", "inari"):
    for seat in "AB":
        pup = "%s/pup/tf_%s_%s" % (g, m, seat)
        if os.path.isdir(pup):
            for s in (1, 2, 3): jobs.append((m, seat, "tf", pup, s))
        for s in (1, 2, 3): jobs.append((m, seat, "mirror", up + "/v65", s))
def run(j):
    m, seat, opp, od, s = j
    me = up + "/v65"
    a, b = (me, od) if seat == "A" else (od, me)
    rep = "%s/rep/%s_%s_%s_s%d.replay26" % (out, m, seat, opp, s)
    p = subprocess.run([FCODE, "run", a, b, MAPS + m + ".map26", "--seed", str(s), "--tle", "10", "--json", "--replay", rep], capture_output=True, text=True)
    r = json.loads(p.stdout); r.update(map=m, seat=seat, opp=opp, seed=s); return r
with ThreadPoolExecutor(6) as ex: res = list(ex.map(run, jobs))
with open(out + "/res.jsonl", "w") as f:
    for r in res: f.write(json.dumps(r) + "\n")
for r in res:
    us = r["seat"].lower(); th = "b" if us == "a" else "a"
    w = "us" if r["winner"] == r["seat"] else "them"
    print(r["map"], r["seat"], r["opp"], "s%d" % r["seed"], w, r["win_condition"], "coll %d/%d" % (r[us + "_titanium_collected"], r[th + "_titanium_collected"]),
          "stock %d/%d" % (r[us + "_titanium"], r[th + "_titanium"]), "bld %d/%d units %d/%d" % (r[us + "_buildings"], r[th + "_buildings"], r[us + "_units"], r[th + "_units"]), r["turns"])
