#!/usr/bin/env python3
"""Paired local games for v114 (copy of v103 run103.py, docs/build-v114-tf-sentinel-barriers-2026-12-01.md) with the
sentinel / barrier counts this build asks for.

Usage: python3 -I run114.py SCRATCH JOBS.txt OUT.jsonl [--par N]
JOBS.txt: one game per line `US OPP MAP SEAT SEED` (US: a folder name under SCRATCH/up; OPP: rusht|cutt|spiker|sentry
(SCRATCH/arch/<name>), mirror (SCRATCH/up/v75), or pup:<slug> (a puppet script, built on SCRATCH/up/v75 with the gauntlet's
pup_main.py; MAP and SEAT must be the puppet's)). A game already in OUT.jsonl is skipped (resume).
Per game (us terms): us_w, cond, turns, Ti collected us / them, Tracebacks and TLE turns of ours, puppet errors, and from the
replay: mines we placed, enemy builders our mines killed, our harvesters / conveyors (incl. splitters) destroyed, the
mines.react marks (lay / kill / gone). The replay is deleted after decoding."""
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
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
import decode as D  # noqa: E402
import mapcodec  # noqa: E402
from mapid_build import board  # noqa: E402

FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
PUPS = ["experiments/2026-12-01-v87-sognefjord-clankers/puppets", "experiments/2026-12-01-v93-fano/puppets",
        "experiments/2026-12-01-v91-claim/puppets", "experiments/2026-12-01-v88-hallands-b/puppets",
        "experiments/2026-12-01-v95-clankers-mines/puppets", "experiments/2026-11-30-gauntlet/puppets",
        "experiments/2026-12-01-v98-others-defence/puppets", "experiments/2026-12-01-v94-ring/puppets",
        "experiments/2026-12-01-v103-siege-rollout/puppets", "experiments/2026-12-01-v114-tf-sentinel-barriers/puppets"]


def build_puppet(sc, basedir, dst):
    """= experiments/2026-11-30-gauntlet/run.py build_puppet (that file runs its main on import)."""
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
                build_puppet(json.loads(gzip.open(p).read()), os.path.join(S, "up", "v75"), dst)
                break
    return dst


def counts(rep, us):
    rp = D.read_replay(rep)
    them = "B" if us == "A" else "A"
    ents, hp = {}, {}
    c = {"mines": 0, "mine_kills": 0, "harv_lost": 0, "conv_lost": 0}
    for turn in rp.get("turns", []):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                k = D._kind_of(e)
                t = D.team_name(e.get("team", 0))
                if e["id"] not in ents and k == "mine" and t == us:
                    c["mines"] += 1
                ents[e["id"]] = (t, k)
                hp[e["id"]] = e.get("hp", 0)
            elif "update_hp" in u:
                h = u["update_hp"]
                if h.get("id") in hp:
                    hp[h["id"]] += h.get("delta", 0)
            elif "mine_triggered" in u:
                m = u["mine_triggered"]
                if ents.get(m.get("mine_id"), ("",))[0] == us and ents.get(m.get("victim_id"), ("", ""))[:2] == (them, "builder_bot"):
                    c["mine_kills"] += 1
            elif "remove_entity" in u:
                i = u["remove_entity"].get("id", 0)
                e = ents.pop(i, None)
                if e and e[0] == us and hp.get(i, 1) <= 0:
                    if e[1] == "harvester":
                        c["harv_lost"] += 1
                    elif e[1] in ("conveyor", "splitter"):
                        c["conv_lost"] += 1
    return c


def sentstats(rep, us):
    """v114: the enemy sentinels that shot my core (born round, tile, shots), my core's death round, my barriers laid by
    land.mines (marks "k=b": round, tile) and the enemy sentinels within Chebyshev 6 of my core (born, tile)."""
    dd = D.decode(rep, with_entities=True)
    them = "B" if us == "A" else "A"
    cp = [c["pos"] for c in dd["header"]["cores"] if c["team"] == us][0]
    foot = {(cp[0] + i, cp[1] + j) for i in (0, 1) for j in (0, 1)}
    sh, bar = {}, []
    for ev in dd["events"]:
        if ev[1] == "fire" and ev[2] == them and ev[3] == "sentinel" and (ev[6], ev[7]) in foot:
            sh[(ev[4], ev[5])] = sh.get((ev[4], ev[5]), 0) + 1
    ov = D.overlays(rep)
    for r, uid, txt in ov["stdout"]:
        if ov["team"].get(uid) == us and "land.mines mine" in txt:
            for ln in txt.splitlines():
                if "DL land.mines mine" in ln and "k=b" in ln:
                    bar.append((r, ln.split("at=")[1].split()[0]))
    sents, near = [], []
    core_died = None
    for e in dd["lifetimes"]:
        if e["kind"] == "core" and e["team"] == us:
            core_died = e["died"]
        if e["team"] == them and e["kind"] == "sentinel":
            if (e["x"], e["y"]) in sh:
                sents.append((e["born"], "%d,%d" % (e["x"], e["y"]), sh[(e["x"], e["y"])]))
            if max(abs(e["x"] - cp[0] - 0.5), abs(e["y"] - cp[1] - 0.5)) <= 6.5:
                near.append((e["born"], "%d,%d" % (e["x"], e["y"])))
    return {"core_died": core_died, "core_shots": sum(sh.values()), "sents": sorted(sents), "near_sents": sorted(near),
            "barriers": bar}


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
    p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10", "--json",
                        "--replay", rep], capture_output=True, text=True, timeout=3600)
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
    mk = {"lay": 0, "kill": 0, "gone": 0}
    sg = {}
    try:
        for e in D.decode(rep, with_entities=False)["events"]:
            if e[1] == "tle" and e[3] == seat:
                tle += 1
            elif e[1] in ("stdout", "stdout_error"):
                if e[3] == seat:
                    d["tb"] += e[5].count("Traceback")
                    for k in mk:
                        mk[k] += e[5].count("mines.react " + k)
                    for k in ("throw.raid walk", "throw.raid throw", "throw.siege spike", "throw.siege barrier"):
                        sg[k] = sg.get(k, 0) + e[5].count("DL " + k)
                        if ("DL " + k) in e[5] and k + "_r" not in sg:
                            sg[k + "_r"] = e[0]
                else:
                    pe += e[5].count("pup err")
        d.update(counts(rep, seat))
    except Exception as ex:  # noqa: BLE001
        d["decode"] = str(ex)[:80]
    d["siege"] = sg
    try:
        d.update(sentstats(rep, seat))
    except Exception as ex:  # noqa: BLE001
        d["sdecode"] = str(ex)[:80]
    d.update({"tle": tle, "pup_err": pe, "rm_lay": mk["lay"], "rm_kill": mk["kill"], "rm_gone": mk["gone"]})
    if not os.environ.get("KEEPREP"):     # KEEPREP=1 keeps the replay (scratch only, never committed)
        try:
            os.remove(rep)
        except OSError:
            pass
    return d


def main():
    S, jobs_f, out = sys.argv[1], sys.argv[2], sys.argv[3]
    par = int(sys.argv[sys.argv.index("--par") + 1]) if "--par" in sys.argv else 4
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
    if "--max" in sys.argv:              # v103: only the first N pending games (foreground chunks)
        jobs = jobs[:int(sys.argv[sys.argv.index("--max") + 1])]
    for j in jobs:                       # build the puppet folders before the parallel games
        if j[1][1].startswith("pup:"):
            pup_dir(S, j[1][1][4:])
    print("games", len(jobs), flush=True)
    with ThreadPoolExecutor(par) as ex, open(out, "a") as f:
        for d in ex.map(play, jobs):
            f.write(json.dumps(d) + "\n")
            f.flush()


if __name__ == "__main__":
    main()
