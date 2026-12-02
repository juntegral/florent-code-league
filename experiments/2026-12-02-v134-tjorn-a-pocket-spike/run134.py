#!/usr/bin/env python3
"""Paired local games for v134: experiments/2026-12-02-v129-tjorn-choke/run129.py (its puppets, pup_main129 with lsd +
mineaware + spikeaware, the same fcode call) with the v134 numbers per game added under "v134": the enemy sentinel on
the pocket tile ((7,10) seat A / (14,10) seat B) - lives and shots on my core -, the enemy builders that stood on the
door, my Ti collected at r100, my spikes on (6,9) / (6,11) (seat A; mirror for B) and the pocket.spike marks.
  python3 -I run134.py SCRATCH JOBS.txt OUT.jsonl [--par N] [--keep]   (job lines: US OPP MAP SEAT SEED)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-02-v129-tjorn-choke"))
sys.path.insert(0, HERE)
import run129  # noqa: E402
import pocket134  # noqa: E402

run122 = run129.run122
_R = run129._R
KEEP = "--keep" in sys.argv
MINE = {"A": ((6, 9), (6, 11)), "B": ((15, 9), (15, 11))}


def play(job):
    import json
    import subprocess
    S, (us, opp, m, seat, seed) = job
    usdir = os.path.join(S, "up", us)
    if opp.startswith("pup:"):
        od = _R.pup_dir(S, opp[4:])
    elif opp == "mirror":
        od = os.path.join(S, "up", "mirror") if os.path.isdir(os.path.join(S, "up", "mirror")) else os.path.join(S, "up", "v75")
    else:
        od = os.path.join(S, "arch", opp)
    a, b = (usdir, od) if seat == "A" else (od, usdir)
    rep = os.path.join(S, "rep", "%s_%s_%s_%s_%d.replay26" % (us, opp.replace(":", "_"), m, seat, seed))
    os.makedirs(os.path.dirname(rep), exist_ok=True)
    p = subprocess.run([_R.FCODE, "run", a, b, os.path.join(_R.MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10",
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
    tle = pe = 0
    v = {"marks": []}
    try:
        n, dd = pocket134.numbers(rep, seat, 60)
        for e in dd["events"]:
            if e[1] == "tle" and e[3] == seat:
                tle += 1
            elif e[1] in ("stdout", "stdout_error"):
                if e[3] != seat:
                    pe += e[5].count("pup err")
                    continue
                d["tb"] += e[5].count("Traceback") + e[5].count("V3ERR")
                if "DL pocket.spike" in e[5]:
                    for ln in e[5].splitlines():
                        if ln.startswith("DL pocket.spike "):
                            v["marks"].append(" ".join(ln.split()[2:4] + ln.split()[7:]))
        if m == "tjorn":
            v["T_lives"] = n["T_lives"]
            v["T_shots_core"] = n["T_shots"].get("core", 0)
            v["door"] = n["door_builders"][:3]
            v["ti100"] = n["ti100"]
            v["my_spikes"] = [(l["x"], l["y"], l["born"], l["died"]) for l in dd["lifetimes"]
                              if l["team"] == seat and l["kind"] == "spike" and (l["x"], l["y"]) in MINE[seat]
                              and l["born"] <= 200]
    except Exception as ex:  # noqa: BLE001
        v["err"] = str(ex)[:80]
    d["v134"] = v
    d["tle"] = tle
    d["pup_err"] = pe
    if not KEEP:
        try:
            os.remove(rep)
        except OSError:
            pass
    return d


run122.play = play

if __name__ == "__main__":
    run122.main()
