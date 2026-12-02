#!/usr/bin/env python3
"""Paired local games for v125 (docs/build-v125-hallands-b-opening-2026-12-01.md): run111.py's game and economy numbers
(connected harvesters r60 / r100 = trunk lines.py conn, Ti collected r100 / r200 / end, first harvester) plus harvesters
alive r60 / r100 and every harvester built by r100, with run122.py's puppet build (v122 launcher self-destructs "lsd";
here the v108 "mineaware" flag is kept too - run122 / run103 left it out of pup_cfg).
  python3 -I run125.py SCRATCH JOBS.txt OUT.jsonl [--par N]
JOBS.txt: `US OPP MAP SEAT SEED` per line. US: a folder under SCRATCH/up; OPP: rusht|cutt|spiker|sentry (SCRATCH/arch),
mirror (SCRATCH/up/v75 = the base), or pup:<slug> (this folder's puppets/ first, then run103.PUPS + v106's puppets).
Marks kept: "race ... core ..." (src), "race-alt", "race-drop", the first "race-adopt", "DL throw.raid" count. The replay is
deleted after decoding."""
import gzip
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-01-v103-siege-rollout"))
import decode as D  # noqa: E402
import graphfeat as G  # noqa: E402
import run103 as R  # noqa: E402

R.PUPS[:0] = ["experiments/2026-12-01-v125-hallands-b-opening/puppets", "experiments/2026-12-01-v106-trunk-defence/puppets"]
PM122 = os.path.join(ROOT, "experiments", "2026-12-01-v122-sognefjord-tf", "pup_main122.py")
PM = os.path.join(ROOT, "experiments", "2026-11-30-gauntlet", "pup_main.py")


def build_puppet(sc, basedir, dst):
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(basedir, dst)
    os.rename(os.path.join(dst, "main.py"), os.path.join(dst, "real_main.py"))
    shutil.copy(PM122 if "lsd" in sc else PM, os.path.join(dst, "main.py"))
    w, h, rows, _ = R.board(R.mapcodec.read(os.path.join(R.MAPS, sc["map"] + ".map26")))
    walls = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (1, 5)]
    keep = {k: sc[k] for k in ("E", "own", "rounds", "bots", "throws", "react", "lsd", "mineaware") if k in sc}
    ores = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (2, 4)]
    json.dump({"w": w, "h": h, "walls": walls, "ores": ores, "script": keep}, open(os.path.join(dst, "pup_cfg.json"), "w"),
              separators=(",", ":"))


R.build_puppet = build_puppet


def conn(st, X):
    g = G.flow_graph(st, X)
    reach = G._reach_core(g)
    h = [p for p, k in g["nodes"].items() if k == "harvester"]
    return sum(1 for p in h if p in reach), len(h)


def econ(rep, seat):
    o = "B" if seat == "A" else "A"
    out = {}
    for st in G.iter_states(rep):
        if st.r in (60, 100):
            out["c%d" % st.r], out["h%d" % st.r] = conn(st, seat)
            out["oc%d" % st.r] = conn(st, o)[0]
        if st.r >= 100:
            break
    d = D.decode(rep, with_entities=True)
    T = d["result"]["turns"]
    out["ti"] = [d["rounds"][min(r, T - 1)][seat]["titanium_collected"] for r in (100, 200, T - 1)]
    out["oti"] = [d["rounds"][min(r, T - 1)][o]["titanium_collected"] for r in (100, 200, T - 1)]
    fh = sorted(l["born"] for l in d["lifetimes"] if l["team"] == seat and l["kind"] == "harvester")
    out["h1"] = fh[0] if fh else None
    out["hb"] = [b for b in fh if b <= 100]
    return out


def play(job):
    S, (us, opp, m, seat, seed) = job
    usdir = os.path.join(S, "up", us)
    if opp.startswith("pup:"):
        od = R.pup_dir(S, opp[4:])
    elif opp == "mirror":
        od = os.path.join(S, "up", "v75")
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
    tle, marks, adopt, raid = 0, [], 0, 0
    try:
        for e in D.decode(rep, with_entities=False)["events"]:
            if e[1] == "tle" and e[3] == seat:
                tle += 1
            elif e[1] in ("stdout", "stdout_error") and e[3] == seat:
                d["tb"] += e[5].count("Traceback")
                for ln in e[5].splitlines():
                    if ln.startswith("race-drop") or ln.startswith("race-alt") or (ln.startswith("race ") and " core " in ln):
                        marks.append(ln[:100])
                    elif ln.startswith("race-adopt"):
                        adopt += 1
                        if adopt == 1:
                            marks.append(ln[:100])
                    elif ln.startswith("DL throw.raid"):
                        raid += 1
        d.update(econ(rep, seat))
    except Exception as ex:  # noqa: BLE001
        d["decode"] = str(ex)[:160]
    d.update({"tle": tle, "marks": marks[:14], "adopt": adopt, "raidmarks": raid})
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
            print(d["us"], d["opp"], d["map"], d["seat"], d["seed"], "W" if d.get("us_w") else "L", d.get("turns"),
                  "c60/100", d.get("c60"), d.get("c100"), "ti", d.get("ti"), "tle", d.get("tle"), "tb", d.get("tb"),
                  flush=True)


if __name__ == "__main__":
    main()
