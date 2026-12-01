#!/usr/bin/env python3
"""Paired local games for v124 (docs/build-v124-clankers-crossing-mines-2026-12-01.md) = run120.py with the corridor tiles
per (map, seat) (CORR below: the tiles a v124 arm may mine, plus dovre B's v120 tiles). As run120.py: run117.py (v117) +
v120() counts (corridor mines and kills, enemy spikes by my core by r150, Ti r100 / r300). run117.py = run110.py with every experiments/*/puppets
dir (newest first; pup:DIR~slug picks one), zg_at (round, x, y of each guard spike / mine) and KEEP=regex (keep the replays whose name matches; KEEP=. keeps all).

Usage: python3 -I run110.py SCRATCH JOBS.txt OUT.jsonl [--par N]
The jobs file is re-read whenever a game ends (lines added while it runs are picked up, in file order); it exits when
nothing is left to run.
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
import re
from concurrent.futures import ThreadPoolExecutor, FIRST_COMPLETED, wait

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
import glob  # noqa: E402
PUPS = sorted((os.path.relpath(d, ROOT) for d in glob.glob(os.path.join(ROOT, "experiments", "*", "puppets"))),
              key=lambda d: d.split("/")[1], reverse=True)    # newest experiment first; "DIR~slug" picks one dir


def build_puppet(sc, basedir, dst):
    """= experiments/2026-11-30-gauntlet/run.py build_puppet (that file runs its main on import)."""
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(basedir, dst)
    os.rename(os.path.join(dst, "main.py"), os.path.join(dst, "real_main.py"))
    shutil.copy(os.path.join(ROOT, "experiments", "2026-11-30-gauntlet", "pup_main.py"), os.path.join(dst, "main.py"))
    w, h, rows, _ = board(mapcodec.read(os.path.join(MAPS, sc["map"] + ".map26")))
    walls = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (1, 5)]
    # v124 fix (as experiments/2026-11-30-gauntlet/run.py since 21:00 UTC): pass "mineaware" / "spikeaware" on to pup_main
    keep = {k: sc[k] for k in ("E", "own", "rounds", "bots", "throws", "react", "mineaware", "spikeaware") if k in sc}
    ores = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (2, 4)]
    json.dump({"w": w, "h": h, "walls": walls, "ores": ores, "script": keep}, open(os.path.join(dst, "pup_cfg.json"), "w"),
              separators=(",", ":"))


def pup_dir(S, slug):
    dst = os.path.join(S, "pup", slug)
    if not os.path.exists(os.path.join(dst, "pup_cfg.json")):
        dirs = PUPS
        if "~" in slug:
            dd, slug = slug.split("~")
            dirs = [d for d in PUPS if d.split("/")[1] == dd]
        for d in dirs:
            p = os.path.join(ROOT, d, slug + ".json.gz")
            if os.path.exists(p):
                build_puppet(json.loads(gzip.open(p).read()), os.path.join(S, "up", "v75"), dst)
                break
    return dst


def counts(rep, us):
    rp = D.read_replay(rep)
    them = "B" if us == "A" else "A"
    ents, hp = {}, {}
    c = {"mines": 0, "mine_kills": 0, "harv_lost": 0, "conv_lost": 0, "e_harm": 0}
    mine_at = {}        # v117: id -> tile of my standing harvester / conveyor / splitter
    for turn in rp.get("turns", []):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                k = D._kind_of(e)
                t = D.team_name(e.get("team", 0))
                if e["id"] not in ents and k == "mine" and t == us:
                    c["mines"] += 1
                if e["id"] not in ents:
                    xy = D._pos(e.get("position"))
                    if t == us and k in ("harvester", "conveyor", "splitter"):
                        mine_at[e["id"]] = xy
                    elif t == them and k in ("spike", "sentinel", "gunner", "launcher", "barrier") and \
                            any(max(abs(xy[0] - q[0]), abs(xy[1] - q[1])) <= 1 for q in mine_at.values()):
                        c["e_harm"] += 1    # an enemy harmful build beside my harvester / line (edge110's count)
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
                mine_at.pop(i, None)
                if e and e[0] == us and hp.get(i, 1) <= 0:
                    if e[1] == "harvester":
                        c["harv_lost"] += 1
                    elif e[1] in ("conveyor", "splitter"):
                        c["conv_lost"] += 1
    return c


CORR = {("dovre", "B"): ((18, 21), (19, 21), (20, 21)),          # v120
        ("dovre", "A"): ((13, 5), (14, 5), (15, 5), (16, 5), (17, 5), (17, 6), (17, 7), (17, 8)),   # v124 candidates
        ("tjorn", "B"): ((21, 2), (21, 3), (21, 4), (21, 5), (21, 6), (21, 9)),                      # v124 candidates
        ("samso", "A"): ((11, 2), (12, 2))}                                                            # v124 candidates


def v120(dd, us, mp=None):
    """v120 counts from the decoded replay (us terms): our mines on the corridor tiles (first round), enemy builders that
    died on a corridor tile (round), enemy spikes within Chebyshev 3 of my 2x2 core by r150 (the server loss signature),
    our Ti collected at r100 / r300, our harvester count at r300."""
    th = "B" if us == "A" else "A"
    c = [tuple(x["pos"]) for x in dd["header"]["cores"] if x["team"] == us][0]
    out = {"cm": None, "ck": [], "near150": 0}
    corr = CORR.get((mp, us), ())
    for e in dd["lifetimes"]:
        if e["team"] == us and e["kind"] == "mine" and (e["x"], e["y"]) in corr:
            out["cm"] = e["born"] if out["cm"] is None else min(out["cm"], e["born"])
        if e["team"] == th and e["kind"] == "builder_bot" and e["died"] is not None and \
                (e.get("last_x", e["x"]), e.get("last_y", e["y"])) in corr:
            out["ck"].append(e["died"])
        if e["team"] == th and e["kind"] == "spike" and e["born"] <= 150:
            dx = 0 if c[0] <= e["x"] <= c[0] + 1 else min(abs(e["x"] - c[0]), abs(e["x"] - c[0] - 1))
            dy = 0 if c[1] <= e["y"] <= c[1] + 1 else min(abs(e["y"] - c[1]), abs(e["y"] - c[1] - 1))
            if max(dx, dy) <= 3:
                out["near150"] += 1
    R = dd["rounds"]
    out["ti100"] = R[min(100, len(R) - 1)][us]["titanium_collected"]
    out["ti150"] = R[min(150, len(R) - 1)][us]["titanium_collected"]
    out["th150"] = R[min(150, len(R) - 1)][th]["titanium_collected"]
    out["ti300"] = R[min(300, len(R) - 1)][us]["titanium_collected"]
    out["h300"] = R[min(300, len(R) - 1)][us]["kinds"].get("harvester", 0)
    out["ck"].sort()
    return out


def play(job):
    S, (us, opp, m, seat, seed) = job
    usdir = os.path.join(S, "up", us)
    if opp.startswith("pup:"):
        od = pup_dir(S, opp[4:])
    elif opp == "mirror":
        od = os.path.join(S, "up", os.environ.get("MIRROR", "v75"))   # MIRROR: the base folder the mirror plays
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
    g = {"spike": [], "mine": [], "go": 0, "hold": 0, "line": 0}
    kills = kill_side = 0
    try:
        dd = D.decode(rep, with_entities=True)
        for e in dd["events"]:
            if e[1] == "tle" and e[3] == seat:
                tle += 1
            elif e[1] in ("stdout", "stdout_error"):
                if e[3] == seat:
                    d["tb"] += e[5].count("Traceback")
                    for ln in e[5].splitlines():
                        if ln.startswith("DL guard.zone "):
                            k = ln.split()[2]
                            m2 = re.search(r"at=(\d+),(\d+)", ln)
                            if k in ("spike", "mine") and m2:
                                g[k].append((e[0], int(m2.group(1)), int(m2.group(2))))
                            elif k in ("go", "hold", "line"):
                                g[k] += 1
                else:
                    pe += e[5].count("pup err")
        th = "B" if seat == "A" else "A"
        sp = g["spike"] + g["mine"]
        for e in dd["lifetimes"]:
            if e["team"] == th and e["kind"] == "builder_bot" and e["died"] is not None:
                kills += 1
                x, y = e.get("last_x", e["x"]), e.get("last_y", e["y"])
                if any(r0 <= e["died"] <= r0 + 20 and max(abs(x - a), abs(y - b)) <= 1 for (r0, a, b) in sp):
                    kill_side += 1
        d.update(counts(rep, seat))
        d.update(v120(dd, seat, m))
    except Exception as ex:  # noqa: BLE001
        d["decode"] = str(ex)[:80]
    d.update({"tle": tle, "pup_err": pe, "zg_spike": len(g["spike"]), "zg_mine": len(g["mine"]), "zg_go": g["go"],
              "zg_hold": g["hold"], "zg_line": g["line"], "zg_first": min([x[0] for x in sp]) if sp else None,
              "zg_kills": kill_side, "e_builders_died": kills})
    d["zg_at"] = [list(x) for x in sorted(g["spike"] + g["mine"])]
    if os.environ.get("KEEP") and re.search(os.environ["KEEP"], os.path.basename(rep)):
        return d                    # KEEP=regex (e.g. 1 or .): the replays whose file name matches stay (diagnosis)
    try:
        os.remove(rep)
    except OSError:
        pass
    return d


def pending(S, jobs_f, out, taken):
    done = set()
    if os.path.exists(out):
        for line in open(out):
            o = json.loads(line)
            done.add((o["us"], o["opp"], o["map"], o["seat"], int(o["seed"])))
    jobs = []
    for line in open(jobs_f):
        f = line.split()
        if len(f) == 5 and not line.startswith("#"):
            k = (f[0], f[1], f[2], f[3], int(f[4]))
            if k not in done and k not in taken:
                jobs.append(k)
    return jobs


def main():
    S, jobs_f, out = sys.argv[1], sys.argv[2], sys.argv[3]
    par = int(sys.argv[sys.argv.index("--par") + 1]) if "--par" in sys.argv else 4
    taken = set()
    run = {}
    with ThreadPoolExecutor(par) as ex, open(out, "a") as f:
        while True:
            for k in pending(S, jobs_f, out, taken)[:max(0, par - len(run))]:
                if k[1].startswith("pup:"):
                    pup_dir(S, k[1][4:])
                taken.add(k)
                run[ex.submit(play, (S, k))] = k
            if not run:
                break
            fin, _ = wait(list(run), return_when=FIRST_COMPLETED)
            for fu in fin:
                run.pop(fu)
                f.write(json.dumps(fu.result()) + "\n")
                f.flush()


if __name__ == "__main__":
    main()
