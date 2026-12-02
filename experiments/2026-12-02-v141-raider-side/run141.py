#!/usr/bin/env python3
"""Paired local games for v141 (docs/build-v141-raider-side-2026-12-02.md); run132.py with the v141 numbers.

  python3 -I run141.py SCRATCH JOBS.txt OUT.jsonl [--par 2] [--keep]
JOBS.txt: `US OPP MAP SEAT SEED` per line. US: a folder under SCRATCH/up. OPP: rusht | cutt | spiker | sentry
(SCRATCH/arch/<opp>), mirror (SCRATCH/up/v75), or pup:<slug> (a server puppet built on SCRATCH/up/v75 under
SCRATCH/pup141/<slug>; v126's fixed mains with "lsd" / "mineaware" / "spikeaware" passed on, as run132).
Per game: our W/L (our seat), condition, turns, Ti collected us / them, tracebacks, our TLE turns, puppet errors,
the DL throw.raid side marks (take / build / end why) and their outcome (side_out: per build, rounds until the healer B
died or left that tile, until S died, how long T lived), our enemy-side spikes (srv132.game: built, alive r300 / r500,
enemy Ti collected r300 / r500), the enemy counter-spikes (an enemy spike within r2 2 of one of those spikes, born
after it): count, lifetimes, the enemy heals on them, and v122's back-and-forth count (osc)."""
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
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-02-v132-raider-heal"))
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
    dst = os.path.join(S, "pup141", slug)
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
    shutil.copytree(os.path.join(S, "up", "v75"), dst, ignore=shutil.ignore_patterns("__pycache__"))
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
    """v122 run122.osc (as run132)."""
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


def pos_at(l, r):
    """A unit's tile at round r (its birth tile, then its path moves), None outside its life."""
    if r < l["born"] or (l["died"] is not None and r > l["died"]):
        return None
    p = (l["x"], l["y"])
    for q in l.get("path", []):
        if q[0] > r:
            break
        p = (q[1], q[2])
    return p


def counters(dd, seat):
    """Enemy spikes within r2 2 of one of our enemy-side spikes, born after it: [(born, died or None, enemy heals)]."""
    T = dd["result"]["turns"]
    cores = {c["team"]: tuple(c["pos"]) for c in dd["header"]["cores"]}
    en = "B" if seat == "A" else "A"
    M, E = cores[seat], cores[en]
    life = dd["lifetimes"]
    ours = [l for l in life if l["team"] == seat and l["kind"] == "spike" and
            srv132.cheb_block(l["x"], l["y"], E) < srv132.cheb_block(l["x"], l["y"], M)]
    out = {}
    for x in life:
        if x["team"] != en or x["kind"] != "spike":
            continue
        t = (x["x"], x["y"])
        for s in ours:
            end = s["died"] if s["died"] is not None else T
            if srv132.d2(t, (s["x"], s["y"])) <= 2 and s["born"] <= x["born"] < end:
                out[x["id"]] = x
                break
    heals = {}
    for e in dd["events"]:
        if e[1] == "heal" and e[3] == en:
            heals[(e[6], e[7])] = heals.get((e[6], e[7]), []) + [e[0]]
    res = []
    for x in out.values():
        end = x["died"] if x["died"] is not None else T
        res.append((x["born"], x["died"], sum(1 for r in heals.get((x["x"], x["y"]), []) if x["born"] <= r <= end), T))
    return res


def side_out(dd, seat, lines):
    """Per `DL throw.raid side build` line: B's builder (on B at that round): rounds until it died or left B; S's enemy
    spike: rounds until it died; T (our spike): rounds it lived (None = alive at the end)."""
    en = "B" if seat == "A" else "A"
    life = dd["lifetimes"]
    T_end = dd["result"]["turns"]
    out = []
    for ln in lines:
        f = ln.split()
        try:
            r = int(f[3][1:])
            kv = dict(x.split("=") for x in f[8:] if "=" in x)
            Tt = tuple(int(v) for v in kv["T"].split(","))
            St = tuple(int(v) for v in kv["S"].split(","))
            Bt = tuple(int(v) for v in kv["B"].split(","))
        except (ValueError, KeyError, IndexError):
            continue
        o = {"r": r, "T": Tt, "S": St, "B": Bt}
        for l in life:
            if l["team"] == en and l["kind"] == "builder_bot" and pos_at(l, r) == Bt:
                o["b_died"] = None if l["died"] is None else l["died"] - r
                left = None
                for q in l.get("path", []):
                    if q[0] > r and (q[1], q[2]) != Bt:
                        left = q[0] - r
                        break
                o["b_left"] = left
            elif l["team"] == en and l["kind"] == "spike" and (l["x"], l["y"]) == St and l["born"] <= r and \
                    (l["died"] is None or l["died"] >= r):
                o["s_died"] = None if l["died"] is None else l["died"] - r
            elif l["team"] == seat and l["kind"] == "spike" and (l["x"], l["y"]) == Tt and r <= l["born"] <= r + 2:
                o["t_life"] = None if l["died"] is None else l["died"] - l["born"]
        o["end"] = T_end - r
        out.append(o)
    return out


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
        lines = []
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
                    if len(f) > 7 and ln.startswith("DL throw.raid side"):
                        k = f[7] + ("_" + f[8].split("=")[1] if f[7] == "end" and len(f) > 8 else "")
                        mk[k] = mk.get(k, 0) + 1
                        lines.append(ln)
                    elif len(f) > 7 and ln.startswith("DL throw.raid broke"):
                        mk["broke"] = mk.get("broke", 0) + 1
        d["tle"] = tle
        d["pup_err"] = pe
        d["mk"] = mk
        d["side_lines"] = lines[:40]
        d["side_out"] = side_out(dd, seat, [ln for ln in lines if ln.split()[7] == "build"])
        sp, ti, alive, _ = srv132.game(rep, seat, dd)
        d["sp_n"] = len(sp)
        d["sp_alive"] = alive
        d["en_ti"] = ti
        d["sp_life"] = sum(x["life"] for x in sp)
        cs = counters(dd, seat)
        d["cs_n"] = len(cs)
        d["cs_life"] = [((x[1] if x[1] is not None else x[3]) - x[0]) for x in cs]
        d["cs_dead"] = sum(1 for x in cs if x[1] is not None)
        d["cs_heals"] = sum(x[2] for x in cs)
        d["osc"] = osc(dd, seat)
        rd = dd["rounds"]
        for R in (100, 200, 300, 500):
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
    import time
    from concurrent.futures import FIRST_COMPLETED, wait
    dead = time.time() + float(sys.argv[sys.argv.index("--deadline") + 1]) if "--deadline" in sys.argv else None

    def results():
        """Finished games in completion order; no new game starts after the deadline (in-flight ones finish)."""
        it = iter(jobs)
        with ThreadPoolExecutor(par) as ex:
            run = set()
            for j in it:
                run.add(ex.submit(play, j))
                if len(run) >= par:
                    break
            while run:
                fin, run = wait(run, return_when=FIRST_COMPLETED)
                for x in fin:
                    yield x.result()
                    if dead is None or time.time() < dead:
                        j = next(it, None)
                        if j is not None:
                            run.add(ex.submit(play, j))
    with open(out, "a") as f:
        for d in results():
            f.write(json.dumps(d) + "\n")
            f.flush()
            print(json.dumps({k: d.get(k) for k in ("us", "opp", "map", "seat", "seed", "us_w", "cond", "turns", "us_ti",
                                                    "sp_n", "sp_alive", "en_ti", "cs_n", "osc", "mk", "tb", "tle",
                                                    "pup_err", "decode")}),
                  flush=True)


if __name__ == "__main__":
    main()
