#!/usr/bin/env python3
"""Paired local games for v130 (docs/build-v130-side-spike-2026-12-02.md).

  python3 -I run130.py SCRATCH JOBS.txt OUT.jsonl [--par 2] [--keep]
JOBS.txt: `US OPP MAP SEAT SEED` per line. US: a folder under SCRATCH/up. OPP: rusht | cutt | spiker | sentry
(SCRATCH/arch/<opp>), mirror (SCRATCH/up/v75), or pup:<slug> (a server puppet built on SCRATCH/up/v75 under
SCRATCH/pup130/<slug>; the slug is looked up in every experiments/*/puppets folder, newest folder first).
Puppets: v126's fixed mains (pup_main126.py for a script with "lsd", else pup_main126g.py: a builder walks over its own
mines) and the script keys "mineaware" (v108) and "spikeaware" (v121) are passed on (run122 / run126 left them out).
Per game: our W/L (our seat), condition, turns, Ti collected us / them, tracebacks in our stdout, our TLE turns, puppet
errors, the DL side.spike marks (take / build / hit / end, first round of each), and the posted episodes on our side
(pattern.game: an enemy builder >= 5 rounds next to its own spike within Chebyshev 8 of my core, healing it at least
once): count, rounds held, enemy heals, how they ended, my spikes beside both, my heals, my buildings lost beside S."""
import glob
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
sys.path.insert(0, HERE)
import decode as D  # noqa: E402
import pattern  # noqa: E402

V126 = os.path.join(ROOT, "experiments", "2026-12-01-v126-fano-rush")
FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
PUPS = sorted(glob.glob(os.path.join(ROOT, "experiments", "*", "puppets")), reverse=True)
KEEP = "--keep" in sys.argv
KEYS = ("E", "own", "rounds", "bots", "throws", "react", "lsd", "mineaware", "spikeaware")


def board(path):
    sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-01-v103-siege-rollout"))
    import run103
    return run103.board(run103.mapcodec.read(path))


def pup_dir(S, slug):
    dst = os.path.join(S, "pup130", slug)
    if os.path.exists(os.path.join(dst, "pup_cfg.json")):
        return dst
    for d in PUPS:
        p = os.path.join(d, slug + ".json.gz")
        if os.path.exists(p):
            sc = json.loads(gzip.open(p).read())
            break
    else:
        raise SystemExit("no puppet " + slug)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(os.path.join(S, "up", "v75"), dst)
    os.rename(os.path.join(dst, "main.py"), os.path.join(dst, "real_main.py"))
    shutil.copy(os.path.join(V126, "pup_main126.py" if "lsd" in sc else "pup_main126g.py"), os.path.join(dst, "main.py"))
    w, h, rows, _ = board(os.path.join(MAPS, sc["map"] + ".map26"))
    walls = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (1, 5)]
    ores = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (2, 4)]
    keep = {k: sc[k] for k in KEYS if k in sc}
    json.dump({"w": w, "h": h, "walls": walls, "ores": ores, "script": keep}, open(os.path.join(dst, "pup_cfg.json"), "w"),
              separators=(",", ":"))
    return dst


MARKS = ("side.spike take", "side.spike build", "side.spike hit", "side.spike end")


def play(job):
    S, (us, opp, m, seat, seed) = job
    usdir = os.path.join(S, "up", us)
    if opp.startswith("pup:"):
        od = pup_dir(S, opp[4:])
    elif opp == "mirror":
        od = os.path.join(S, "up", "v75")
    else:
        od = os.path.join(S, "arch", opp)
    a, b = (usdir, od) if seat == "A" else (od, usdir)
    rep = os.path.join(S, "rep", "%s_%s_%s_%s_%d.replay26" % (us, opp.replace(":", "_"), m, seat, seed))
    os.makedirs(os.path.dirname(rep), exist_ok=True)
    p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10",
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
    try:
        dd = D.decode(rep, with_entities=True)
        tle = pe = 0
        mk = {}
        for e in dd["events"]:
            if e[1] == "tle" and e[3] == seat:
                tle += 1
            elif e[1] in ("stdout", "stdout_error"):
                if e[3] != seat:
                    pe += e[5].count("pup err")
                    continue
                d["tb"] += e[5].count("Traceback")
                for k in MARKS:
                    c = e[5].count("DL " + k)
                    if c:
                        mk[k] = mk.get(k, 0) + c
                        mk.setdefault(k + "_r", e[0])
        ov = D.overlays(rep)
        bl = [x[2] for x in ov["stdout"] if ov["team"].get(x[1]) == seat and "DL side.spike" in x[2]]
        d["ss_lines"] = [ln for t in bl for ln in t.splitlines() if "DL side.spike" in ln][:40]
        d["tle"] = tle
        d["pup_err"] = pe
        d["mk"] = mk
        eps = [e for e in pattern.game(rep, seat, dd) if e["cS"] <= 8 and e["heals"] >= 1]
        d["eps"] = [{k: e[k] for k in ("r0", "r1", "len", "S", "tiles", "heals", "our_spikes", "our_spikes_r", "our_heals",
                                       "lost", "end")} for e in eps]
        d["ep_n"] = len(eps)
        d["ep_len"] = sum(e["len"] for e in eps)
        d["ep_bdead"] = sum(1 for e in eps if e["end"] == "builder_dead")
        d["ep_sdead"] = sum(1 for e in eps if e["end"] == "spike_dead")
        d["ep_heals"] = sum(e["heals"] for e in eps)
        d["ep_oheals"] = sum(e["our_heals"] for e in eps)
        d["ep_osp"] = sum(sum(e["our_spikes"].values()) for e in eps)
        d["ep_lostc"] = sum(e["lost"].get("conveyor", 0) + e["lost"].get("harvester", 0) for e in eps)
        rd = dd["rounds"]
        for R in (100, 200, 300):
            if len(rd) > R:
                d["ti%d" % R] = rd[R][seat]["titanium_collected"]
    except Exception as ex:  # noqa: BLE001
        d["decode"] = str(ex)[:120]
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
            pup_dir(S, j[1][1][4:])
    print("games", len(jobs), flush=True)
    with ThreadPoolExecutor(par) as ex, open(out, "a") as f:
        for d in ex.map(play, jobs):
            f.write(json.dumps(d) + "\n")
            f.flush()
            print(json.dumps({k: d.get(k) for k in ("us", "opp", "map", "seat", "seed", "us_w", "cond", "turns", "us_ti",
                                                    "ep_n", "ep_len", "ep_bdead", "mk", "tb", "tle", "pup_err")}),
                  flush=True)


if __name__ == "__main__":
    main()
