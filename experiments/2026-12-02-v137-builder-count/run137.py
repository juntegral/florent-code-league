#!/usr/bin/env python3
"""Paired local games for v137 (bots.siege). Puppets and their builder: experiments/2026-12-02-v128-dovre-a-fable/run128.py
(pup_dir under SCRATCH/pup128, base SCRATCH/up/v75; "patient" v128 puppets). One fcode game and one decode per job.
  python3 -I run137.py SCRATCH JOBS.txt OUT.jsonl [--par N] [--keep]    (job lines: US OPP MAP SEAT SEED)
US = a folder under SCRATCH/up; OPP = pup:<slug> | mirror (SCRATCH/up/v75) | an archetype under SCRATCH/arch.
Per game: us_w (our seat won), cond, turns, us_ti / op_ti (Ti collected), siege marks of our seat (DL bots.siege spawn:
round and text), our builders alive max, rounds our core lost HP (HP below 3 rounds before), our core's last HP,
tb (Traceback / V3ERR in our stdout), tle (our turns over the limit), pup_err."""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-02-v128-dovre-a-fable"))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import run128  # noqa: E402
import decode as D  # noqa: E402

_R = run128._R
KEEP = "--keep" in sys.argv
# every puppet folder of the repository, after run128's own list (its folders first)
for _d in sorted(os.listdir(os.path.join(ROOT, "experiments"))):
    _p = os.path.join("experiments", _d, "puppets")
    if os.path.isdir(os.path.join(ROOT, _p)) and _p not in _R.PUPS:
        _R.PUPS.append(_p)


def play(job):
    S, (us, opp, m, seat, seed) = job
    usdir = os.path.join(S, "up", us)
    if opp.startswith("pup:"):
        od = _R.pup_dir(S, opp[4:])
    elif opp == "mirror":
        od = os.path.join(S, "up", "v75")
    else:
        od = os.path.join(S, "arch", opp)
    a, b = (usdir, od) if seat == "A" else (od, usdir)
    rep = os.path.join(S, "rep137", "%s_%s_%s_%s_%d.replay26" % (us, opp.replace(":", "_"), m, seat, seed))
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
    marks = []
    try:
        dd = D.decode(rep, with_entities=False)
        for e in dd["events"]:
            if e[1] == "tle" and e[3] == seat:
                tle += 1
            elif e[1] in ("stdout", "stdout_error"):
                if e[3] != seat:
                    pe += e[5].count("pup err")
                    continue
                d["tb"] += e[5].count("Traceback") + e[5].count("V3ERR")
        ov = D.overlays(rep)        # full stdout (decode() keeps 160 characters of a turn's stdout)
        for c in dd["header"]["cores"]:
            ov["team"].setdefault(c["id"], c["team"])
        for r, uid, so in ov["stdout"]:
            if ov["team"].get(uid) != seat:
                continue
            for ln in so.splitlines():
                if ln.startswith("siege-spawn "):
                    marks.append(ln[len("siege-spawn "):])
        d["dots"] = sum(1 for q in ov["dots"] if ov["team"].get(q[1]) == seat and tuple(q[4:7]) == (226, 120, 77))
        rows = dd["rounds"]
        d["max_b"] = max(rw[seat]["kinds"].get("builder_bot", 0) for rw in rows)
        d["lose_r"] = sum(1 for r in range(3, len(rows)) if rows[r][seat]["core_hp"] < rows[r - 3][seat]["core_hp"])
        d["hp_end"] = rows[-1][seat]["core_hp"]
    except Exception as ex:  # noqa: BLE001
        d["err"] = str(ex)[:80]
    d["siege"] = marks
    d["tle"] = tle
    d["pup_err"] = pe
    if not KEEP:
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
    for j in jobs:
        if j[1][1].startswith("pup:"):
            _R.pup_dir(S, j[1][1][4:])
    print("games", len(jobs), flush=True)
    with ThreadPoolExecutor(par) as ex, open(out, "a") as f:
        for d in ex.map(play, jobs):
            f.write(json.dumps(d) + "\n")
            f.flush()
            print(json.dumps({k: d.get(k) for k in ("us", "opp", "map", "seat", "seed", "us_w", "cond", "turns", "us_ti",
                                                    "op_ti", "max_b", "lose_r", "tb", "tle")}), flush=True)


if __name__ == "__main__":
    main()
