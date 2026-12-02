#!/usr/bin/env python3
"""Paired local games for v132 (docs/build-v132-raider-heal-2026-12-02.md); run130.py with the v132 numbers.

  python3 -I run132.py SCRATCH JOBS.txt OUT.jsonl [--par 2] [--keep]
JOBS.txt: `US OPP MAP SEAT SEED` per line. US: a folder under SCRATCH/up. OPP: rusht | cutt | spiker | sentry
(SCRATCH/arch/<opp>), mirror (SCRATCH/up/v75), or pup:<slug> (a server puppet built on SCRATCH/up/v75 under
SCRATCH/pup132/<slug>; the slug is looked up in every experiments/*/puppets folder, newest folder first).
Puppets: v126's fixed mains (pup_main126.py for a script with "lsd", else pup_main126g.py: a builder walks over its own
mines) and the script keys "mineaware" (v108) and "spikeaware" (v121) are passed on (run122 / run126 left them out).
Per game: our W/L (our seat), condition, turns, Ti collected us / them, tracebacks in our stdout, our TLE turns, puppet
errors, the DL throw.raid heal marks (tend / act / drop / leave), and our enemy-side spikes (srv132.game): built, alive
at r300 / r500, killed by enemy spikes / builders, counter-spikes, our heals on them (= Ti spent on heals), the enemy's
Ti collected at r300 / r500, and v122's back-and-forth count (osc: rounds < 400 in which a builder of ours on the
enemy half moved back onto the tile it held two rounds before)."""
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
import srv132  # noqa: E402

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
    dst = os.path.join(S, "pup132", slug)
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




def osc(dd, seat):
    """v122 run122.osc on a decoded game; the enemy half by Chebyshev to the core blocks (hallands' cores are diagonal)."""
    cores = {c["team"]: tuple(c["pos"]) for c in dd["header"]["cores"]}
    E, M = cores["B" if seat == "A" else "A"], cores[seat]
    n = 0
    for l in dd["lifetimes"]:
        if l["team"] != seat or l["kind"] != "builder_bot":
            continue
        path = [(l["born"], l["x"], l["y"])] + [tuple(p) for p in l.get("path", [])]
        for (r0, x0, y0), (r1, x1, y1), (r2, x2, y2) in zip(path, path[1:], path[2:]):
            if r2 >= 400:
                break
            half = srv132.cheb_block(x2, y2, E) < srv132.cheb_block(x2, y2, M)
            if half and (x2, y2) == (x0, y0) and (x1, y1) != (x0, y0) and r2 - r0 <= 2:
                n += 1
    return n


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
                for ln in e[5].splitlines():
                    f = ln.split()
                    if len(f) > 7 and ln.startswith("DL throw.raid heal"):
                        k = f[7] + ("_" + f[9] if f[7] == "drop" and len(f) > 9 else "")
                        mk[k] = mk.get(k, 0) + 1
                        mk.setdefault(f[7] + "_r", e[0])
        ov = D.overlays(rep)
        bl = [x[2] for x in ov["stdout"] if ov["team"].get(x[1]) == seat and "DL throw.raid heal" in x[2]]
        d["hl_lines"] = [ln for t in bl for ln in t.splitlines() if "DL throw.raid heal" in ln][:60]
        d["tle"] = tle
        d["pup_err"] = pe
        d["mk"] = mk
        sp, ti, alive, _ = srv132.game(rep, seat, dd)
        d["sp_n"] = len(sp)
        d["sp_alive"] = alive
        d["en_ti"] = ti
        d["sp_heals"] = sum(x["our_heals"] for x in sp)
        d["sp_killed_spike"] = sum(1 for x in sp if x["died"] is not None and x["hits_spike"])
        d["sp_counter"] = sum(x["counter"] for x in sp)
        d["sp_max2"] = sum(1 for x in sp if x["max_hit"] >= 2)
        d["sp_life"] = sum(x["life"] for x in sp)
        d["osc"] = osc(dd, seat)
        d["heals_all"] = sum(1 for e in dd["events"] if e[1] == "heal" and e[3] == seat)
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
                                                    "sp_n", "sp_alive", "en_ti", "sp_heals", "osc", "mk", "tb", "tle",
                                                    "pup_err")}),
                  flush=True)


if __name__ == "__main__":
    main()
