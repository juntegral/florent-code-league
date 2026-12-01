#!/usr/bin/env python3
"""Paired local games for v106 (docs/build-v106-trunk-defence-2026-12-01.md), run103.py's runner with the trunk numbers.

Usage: python3 -I run106.py SCRATCH JOBS.txt OUT.jsonl [--par N] [--max N] [--keep]
JOBS.txt: `US OPP MAP SEAT SEED` per line. US: a folder under SCRATCH/up. OPP: rusht|cutt|spiker|sentry (SCRATCH/arch),
mirror (SCRATCH/up/B0 = the base), or pup:<slug> (puppet script built on SCRATCH/up/B0 with the gauntlet's pup_main.py).
Per game (us terms): us_w, cond, turns, Ti collected, Tracebacks / TLE of ours, puppet errors, and the trunk numbers of
experiments/2026-12-01-trunk (killers.py's definitions): our belts destroyed before r400 within Chebyshev 4 of our core
(near), how many beside an enemy spike, the killer's stay (median, 999 = to the end), rounds to re-lay the tile
(median of re-laid), share never re-laid, enemy spikes placed within Chebyshev 4 of our core before r400 and their median
life, Ti collected at r200 and at the end, and the DL marks (unspike trunk / take_*, chain.shield take). Replay deleted."""
import gzip
import json
import os
import shutil
import statistics as st
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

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
PUPS = ["experiments/2026-12-01-v87-sognefjord-clankers/puppets", "experiments/2026-12-01-v93-fano/puppets",
        "experiments/2026-12-01-v88-hallands-b/puppets", "experiments/2026-12-01-v95-clankers-mines/puppets",
        "experiments/2026-11-30-gauntlet/puppets", "experiments/2026-12-01-v98-others-defence/puppets",
        "experiments/2026-12-01-v94-ring/puppets", "experiments/2026-12-01-v103-siege-rollout/puppets",
        "experiments/2026-12-01-v106-trunk-defence/puppets"]
MARKS = (("spike.unspike", "trunk", "take"), ("spike.unspike", "trunk", "healer"), ("spike.unspike", "relay", "conv"), ("spike.unspike", "on", "take_zone"),
         ("spike.unspike", "on", "take_job"), ("spike.unspike", "on", "take_ld"), ("spike.unspike", "on", "build"),
         ("chain.shield", "take", None), ("line.relink", "build", "conv"))


def build_puppet(sc, basedir, dst):
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(basedir, dst)
    os.rename(os.path.join(dst, "main.py"), os.path.join(dst, "real_main.py"))
    shutil.copy(os.path.join(ROOT, "experiments", "2026-11-30-gauntlet", "pup_main.py"), os.path.join(dst, "main.py"))
    w, h, rows, _ = board(mapcodec.read(os.path.join(MAPS, sc["map"] + ".map26")))
    walls = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (1, 5)]
    keep = {k: sc[k] for k in ("E", "own", "rounds", "bots", "throws", "react") if k in sc}
    ores = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (2, 4)]
    json.dump({"w": w, "h": h, "walls": walls, "ores": ores, "script": keep}, open(os.path.join(dst, "pup_cfg.json"), "w"),
              separators=(",", ":"))


def pup_dir(S, slug):
    dst = os.path.join(S, "pup", slug)
    if not os.path.exists(os.path.join(dst, "pup_cfg.json")):
        for d in PUPS:
            p = os.path.join(ROOT, d, slug + ".json.gz")
            if os.path.exists(p):
                build_puppet(json.loads(gzip.open(p).read()), os.path.join(S, "up", "B0"), dst)
                break
    return dst


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def med(a):
    return st.median(a) if a else None


def trunk(rep, X):
    d = D.decode(rep, with_entities=True)
    Y = "B" if X == "A" else "A"
    T = d["result"]["turns"]
    L = d["lifetimes"]
    cx, cy = [c["pos"] for c in d["header"]["cores"] if c["team"] == X][0]
    fp = [(cx + a, cy + b) for a in (0, 1) for b in (0, 1)]
    esp = [l for l in L if l["team"] == Y and l["kind"] == "spike"]
    belts = [l for l in L if l["team"] == X and l["kind"] in ("conveyor", "splitter")]
    near = []
    for l in belts:
        dr = l["died"]
        if dr is None or dr >= min(400, T - 1) or l["hp_last"] > 0:
            continue
        p = (l["x"], l["y"])
        if min(cheb(p, f) for f in fp) > 4:
            continue
        sp = [s for s in esp if s["born"] <= dr and (s["died"] is None or s["died"] >= dr) and cheb(p, (s["x"], s["y"])) <= 1]
        stay = None
        if sp:
            ends = [s["died"] for s in sp]
            stay = 999 if any(e is None for e in ends) else max(ends) - dr
        nxt = [b["born"] - dr for b in belts if (b["x"], b["y"]) == p and b["born"] >= dr]
        near.append([dr, stay, min(nxt) if nxt else None])
    nsp = [s for s in esp if s["born"] < 400 and min(cheb((s["x"], s["y"]), f) for f in fp) <= 4]
    life = [((s["died"] if s["died"] is not None else T) - s["born"]) for s in nsp]
    tc = [d["rounds"][min(r, T - 1)][X]["titanium_collected"] for r in (200, T - 1)]
    rel = [k[2] for k in near if k[2] is not None]
    return {"max_exec_us": d["result"].get("max_exec_us", {}).get(X), "slow": None, "near": len(near), "near_sp": sum(1 for k in near if k[1] is not None),
            "stay": med([k[1] for k in near if k[1] is not None]), "relaid": med(rel),
            "never": round(sum(1 for k in near if k[2] is None) / len(near), 2) if near else None,
            "esp": len(nsp), "elife": med(life), "tc200": tc[0], "tcend": tc[1]}


def marks(rep, X):
    rp = D.read_replay(rep)
    team = {}
    c = dict((k, 0) for k in MARKS)
    tle = tb = 0
    for turn in rp.get("turns", []):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                team[e.get("id")] = D.team_name(e.get("team", 0))
            elif "bot_output" in u:
                bo = u["bot_output"]
                if team.get(bo.get("id", 0)) != X:
                    continue
                so = bo.get("stdout", "") or ""
                tb += so.count("Traceback")
                if bo.get("tled"):
                    tle += 1
                if "DL " not in so:
                    continue
                for ln in so.splitlines():
                    f = ln.split()
                    if len(f) < 3 or f[0] != "DL":
                        continue
                    for k in MARKS:
                        if f[1] == k[0] and f[2] == k[1] and (k[2] is None or f[-1] == k[2]):
                            c[k] += 1
    return {"%s.%s.%s" % k: v for k, v in c.items()}, tle, tb


def play(job):
    S, (us, opp, m, seat, seed) = job
    usdir = os.path.join(S, "up", us)
    if opp.startswith("pup:"):
        od = pup_dir(S, opp[4:])
    elif opp == "mirror":
        od = os.path.join(S, "up", "B0")
    else:
        od = os.path.join(S, "arch", opp)
    a, b = (usdir, od) if seat == "A" else (od, usdir)
    rep = os.path.join(S, "rep", "%s_%s_%s_%s_%d.replay26" % (us, opp.replace(":", "_"), m, seat, seed))
    os.makedirs(os.path.dirname(rep), exist_ok=True)
    p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10", "--json",
                        "--replay", rep], capture_output=True, text=True, timeout=5400)
    d = {"us": us, "opp": opp, "map": m, "seat": seat, "seed": seed}
    if us.endswith("log"):                 # LOG folders: keep the stderr (DL pkg4 lines) for diagnosis
        os.makedirs(os.path.join(S, "logs"), exist_ok=True)
        open(os.path.join(S, "logs", os.path.basename(rep)[:-9] + ".err"), "w").write(p.stderr)
    try:
        res = json.loads(p.stdout)
    except ValueError:
        d.update({"fail": True, "out": (p.stdout + p.stderr)[-300:]})
        return d
    o = "B" if seat == "A" else "A"
    d.update({"us_w": res.get("winner") == seat, "cond": res.get("win_condition"), "turns": res.get("turns"),
              "us_ti": res.get(seat.lower() + "_titanium_collected"), "op_ti": res.get(o.lower() + "_titanium_collected"),
              "tb_err": p.stderr.count("Traceback")})
    try:
        d.update(trunk(rep, seat))
        mk, tle, tb = marks(rep, seat)
        d.update({"marks": mk, "tle": tle, "tb": tb})
        if opp.startswith("pup:"):
            d["pup_err"] = sum(e[5].count("pup err") for e in D.decode(rep)["events"]
                               if e[1] in ("stdout", "stdout_error") and e[3] != seat)
    except Exception as ex:  # noqa: BLE001
        d["decode"] = repr(ex)[:120]
    if "--keep" not in sys.argv and not d.get("tle"):     # a game with TLE turns keeps its replay (diagnosis)
        try:
            os.remove(rep)
        except OSError:
            pass
    return d


def main():
    S, jobs_f, out = sys.argv[1], sys.argv[2], sys.argv[3]
    par = int(sys.argv[sys.argv.index("--par") + 1]) if "--par" in sys.argv else 3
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
            pup_dir(S, j[1][1][4:])
    print("games", len(jobs), flush=True)
    with ThreadPoolExecutor(par) as ex, open(out, "a") as f:
        for d in ex.map(play, jobs):
            f.write(json.dumps(d) + "\n")
            f.flush()


if __name__ == "__main__":
    main()
