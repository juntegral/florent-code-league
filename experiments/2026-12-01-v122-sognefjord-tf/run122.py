#!/usr/bin/env python3
"""Paired local games for v122 (docs/build-v122-sognefjord-tf-2026-12-01.md): run109.py's game, tempo and siege counts,
plus run103.py's mine counts (mines we laid, enemy builders our mines killed, our harvesters / conveyors lost), the
v122 marks (DL land.mines mine/post, DL throw.raid broke) and the raider's back-and-forth (oscillation: rounds in which
a builder of ours on the enemy half stood on the tile it stood on two rounds before after moving, r < 400).

Usage: python3 -I run122.py SCRATCH JOBS.txt OUT.jsonl [--par N] [--keep]
JOBS.txt: one game per line `US OPP MAP SEAT SEED` (US: a folder under SCRATCH/up; OPP rusht|cutt|spiker|sentry
(SCRATCH/arch), mirror (SCRATCH/up/mirror, else SCRATCH/up/v75), or pup:<slug> (puppet built on SCRATCH/up/v75; slugs are
looked up in this folder's puppets/ first, then run103.PUPS)). --keep keeps the replay in SCRATCH/rep."""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-01-v109-raider-tempo"))
import run109 as T  # noqa: E402

R = T.R
D = R.D
R.PUPS.insert(0, "experiments/2026-12-01-v122-sognefjord-tf/puppets")
KEEP = "--keep" in sys.argv


def build_puppet(sc, basedir, dst):
    """run103.build_puppet with this folder's pup_main122.py (the server team's launcher self-destructs, "lsd") for a
    script that carries "lsd"; any other script: the gauntlet's pup_main.py as before."""
    import shutil
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(basedir, dst)
    os.rename(os.path.join(dst, "main.py"), os.path.join(dst, "real_main.py"))
    pm = os.path.join(HERE, "pup_main122.py") if "lsd" in sc else \
        os.path.join(ROOT, "experiments", "2026-11-30-gauntlet", "pup_main.py")
    shutil.copy(pm, os.path.join(dst, "main.py"))
    w, h, rows, _ = R.board(R.mapcodec.read(os.path.join(R.MAPS, sc["map"] + ".map26")))
    walls = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (1, 5)]
    keep = {k: sc[k] for k in ("E", "own", "rounds", "bots", "throws", "react", "lsd") if k in sc}
    ores = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (2, 4)]
    json.dump({"w": w, "h": h, "walls": walls, "ores": ores, "script": keep}, open(os.path.join(dst, "pup_cfg.json"), "w"),
              separators=(",", ":"))


R.build_puppet = build_puppet


def osc(rep, seat):
    """Rounds (< 400) in which one of our builders on the enemy half moved back onto the tile it held two rounds before."""
    d = D.decode(rep, with_entities=True)
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    E, M = cores["B" if seat == "A" else "A"], cores[seat]
    n = 0
    for l in d["lifetimes"]:
        if l["team"] != seat or l["kind"] != "builder_bot":
            continue
        path = [(l["born"], l["x"], l["y"])] + [tuple(p) for p in l.get("path", [])]
        for (r0, x0, y0), (r1, x1, y1), (r2, x2, y2) in zip(path, path[1:], path[2:]):
            if r2 >= 400:
                break
            half = abs(x2 - E[0]) < abs(x2 - M[0])
            if half and (x2, y2) == (x0, y0) and (x1, y1) != (x0, y0) and r2 - r0 <= 2:
                n += 1
    return n


def play(job):
    S, (us, opp, m, seat, seed) = job
    usdir = os.path.join(S, "up", us)
    if opp.startswith("pup:"):
        od = R.pup_dir(S, opp[4:])
    elif opp == "mirror":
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
    tle = pe = 0
    sg = {}
    mk = {}
    try:
        for e in D.decode(rep, with_entities=False)["events"]:
            if e[1] == "tle" and e[3] == seat:
                tle += 1
            elif e[1] in ("stdout", "stdout_error"):
                if e[3] != seat:
                    pe += e[5].count("pup err")
                    continue
                d["tb"] += e[5].count("Traceback")
                for k in ("throw.raid walk", "throw.raid throw", "throw.siege spike", "throw.siege barrier"):
                    sg[k] = sg.get(k, 0) + e[5].count("DL " + k)
                    if ("DL " + k) in e[5] and k + "_r" not in sg:
                        sg[k + "_r"] = e[0]
                for k in ("land.mines mine", "land.mines post", "throw.raid broke", "throw.raid home"):
                    c = e[5].count("DL " + k)
                    if c:
                        mk[k] = mk.get(k, 0) + c
                        mk.setdefault(k + "_r", e[0])
        d.update(T.tempo(rep, seat))
        d.update(R.counts(rep, seat))
        d["osc"] = osc(rep, seat)
    except Exception as ex:  # noqa: BLE001
        d["decode"] = str(ex)[:80]
    d["siege"] = sg
    d["mk"] = mk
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
            R.pup_dir(S, j[1][1][4:])
    print("games", len(jobs), flush=True)
    with ThreadPoolExecutor(par) as ex, open(out, "a") as f:
        for d in ex.map(play, jobs):
            f.write(json.dumps(d) + "\n")
            f.flush()
            print(json.dumps({k: d.get(k) for k in ("us", "opp", "seat", "seed", "us_w", "cond", "turns", "us_ti", "op_ti",
                                                    "mine_kills", "harv_lost", "osc", "mk", "tb", "tle", "pup_err")}),
                  flush=True)


if __name__ == "__main__":
    main()
