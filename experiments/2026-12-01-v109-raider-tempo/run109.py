#!/usr/bin/env python3
"""Paired local games for v109 (docs/build-v109-raider-tempo-2026-12-01.md): run103.py's game and counts plus the raider
tempo from the replay.

Usage: python3 -I run109.py SCRATCH JOBS.txt OUT.jsonl [--par N] [--max N]
JOBS.txt: one game per line `US OPP MAP SEAT SEED` (as run103.py: US a folder under SCRATCH/up; OPP rusht|cutt|spiker|sentry,
mirror (SCRATCH/up/v75), or pup:<slug>).
Raider tempo (us): arr1 = first round any builder of ours stands within Chebyshev 3 of the enemy core block; n_arr = our
builders that ever did; rdr = (born, arrived, died) of each of them (first 6); lau = our launchers built; lau_end = ours
standing at the end; hop = DL throw.hop marks (hop launchers built / thrown / landed); siege spikes / barriers (DL)."""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-01-v103-siege-rollout"))
import run103 as R  # noqa: E402

D = R.D


def cheb_block(x, y, c):
    return max(max(c[0] - x, 0, x - (c[0] + 1)), max(c[1] - y, 0, y - (c[1] + 1)))


def tempo(rep, seat):
    d = D.decode(rep, with_entities=True)
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    them = "B" if seat == "A" else "A"
    E = cores[them]
    out = {"arr1": None, "n_arr": 0, "rdr": [], "lau": 0, "lau_end": 0,
           "slow5": d["result"]["slow_turns_5ms"][seat], "max_us": d["result"]["max_exec_us"][seat]}
    for l in d["lifetimes"]:
        if l["team"] != seat:
            continue
        if l["kind"] == "launcher":
            out["lau"] += 1
            if l["died"] is None:
                out["lau_end"] += 1
        if l["kind"] != "builder_bot":
            continue
        path = [(l["born"], l["x"], l["y"])] + [tuple(p) for p in l.get("path", [])]
        arr = next((r for r, x, y in path if cheb_block(x, y, E) <= 3), None)
        if arr is None:
            continue
        out["n_arr"] += 1
        out["rdr"].append((l["born"], arr, l["died"]))
        if out["arr1"] is None or arr < out["arr1"]:
            out["arr1"] = arr
    out["rdr"] = sorted(out["rdr"])[:6]
    hop = {}
    for e in d["events"]:
        if e[1] in ("stdout", "stdout_error") and e[3] == seat:
            for k in ("throw.hop build", "throw.hop throw", "throw.hop land", "throw.hop avoid"):
                hop[k] = hop.get(k, 0) + e[5].count("DL " + k)
    out["hop"] = hop
    return out


def play(job):
    S, (us, opp, m, seat, seed) = job
    usdir = os.path.join(S, "up", us)
    if opp.startswith("pup:"):
        od = R.pup_dir(S, opp[4:])
    elif opp == "mirror":       # SCRATCH/up/mirror when it exists (the branch head before v109), else the old base
        od = os.path.join(S, "up", "mirror") if os.path.isdir(os.path.join(S, "up", "mirror")) else os.path.join(S, "up", "v75")
    else:
        od = os.path.join(S, "arch", opp)
    a, b = (usdir, od) if seat == "A" else (od, usdir)
    rep = os.path.join(S, "rep", "%s_%s_%s_%s_%d.replay26" % (us, opp.replace(":", "_"), m, seat, seed))
    os.makedirs(os.path.dirname(rep), exist_ok=True)
    p = subprocess.run([R.FCODE, "run", a, b, os.path.join(R.MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10",
                        "--json", "--replay", rep], capture_output=True, text=True, timeout=3600)
    d = {"us": us, "opp": opp, "map": m, "seat": seat, "seed": seed}
    try:
        res = json.loads(p.stdout)
    except ValueError:
        d.update({"fail": True, "out": (p.stdout + p.stderr)[-300:]})
        return d
    o = "B" if seat == "A" else "A"
    d.update({"us_w": res.get("winner") == seat, "cond": res.get("win_condition"), "turns": res.get("turns"),
              "us_ti": res.get(seat.lower() + "_titanium_collected"), "op_ti": res.get(o.lower() + "_titanium_collected"),
              "tb": p.stderr.count("Traceback")})
    tle = 0
    sg = {}
    try:
        for e in D.decode(rep, with_entities=False)["events"]:
            if e[1] == "tle" and e[3] == seat:
                tle += 1
            elif e[1] in ("stdout", "stdout_error") and e[3] == seat:
                d["tb"] += e[5].count("Traceback")
                for k in ("throw.raid walk", "throw.raid throw", "throw.siege spike", "throw.siege barrier"):
                    sg[k] = sg.get(k, 0) + e[5].count("DL " + k)
                    if ("DL " + k) in e[5] and k + "_r" not in sg:
                        sg[k + "_r"] = e[0]
        d.update(tempo(rep, seat))
    except Exception as ex:  # noqa: BLE001
        d["decode"] = str(ex)[:80]
    d["siege"] = sg
    d["tle"] = tle
    try:
        os.remove(rep)
    except OSError:
        pass
    return d


def main():
    S, jobs_f, out = sys.argv[1], sys.argv[2], sys.argv[3]
    par = int(sys.argv[sys.argv.index("--par") + 1]) if "--par" in sys.argv else 2
    done = set()
    if os.path.exists(out):
        for line in open(out):
            o = json.loads(line)
            done.add((o["us"], o["opp"], o["map"], o["seat"], int(o["seed"])))
    jobs = []
    for line in open(jobs_f):
        f = line.split()
        if len(f) == 5:
            k = (f[0], f[1], f[2], f[3], int(f[4]))
            if k not in done:
                jobs.append((S, k))
    if "--max" in sys.argv:
        jobs = jobs[:int(sys.argv[sys.argv.index("--max") + 1])]
    for j in jobs:
        if j[1][1].startswith("pup:"):
            R.pup_dir(S, j[1][1][4:])
    print("games", len(jobs), flush=True)
    with ThreadPoolExecutor(par) as ex, open(out, "a") as f:
        for d in ex.map(play, jobs):
            f.write(json.dumps(d) + "\n")
            f.flush()
            print(json.dumps({k: d.get(k) for k in ("us", "opp", "map", "seat", "seed", "us_w", "turns", "us_ti", "op_ti",
                                                    "arr1", "n_arr", "lau", "lau_end", "tb", "tle", "slow5")}), flush=True)


if __name__ == "__main__":
    main()
