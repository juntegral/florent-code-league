#!/usr/bin/env python3
"""v105 runner = v104 run104.py + land.ring marks (docs/build-v105-heimaey-orth-sogn-h-2026-12-01.md): rg_spike / rg_mine /
rg_rest counts and rg_sp_r (the rounds and tiles of our ring spikes / mines, from the uncapped stdout, decode.overlays).

Usage: python3 -I run105.py SCRATCH JOBS.txt OUT.jsonl [--par N]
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
PUPS = ["experiments/2026-12-01-v87-sognefjord-clankers/puppets", "experiments/2026-12-01-v93-fano/puppets",
        "experiments/2026-12-01-v91-claim/puppets", "experiments/2026-12-01-v88-hallands-b/puppets",
        "experiments/2026-12-01-v95-clankers-mines/puppets", "experiments/2026-12-01-v94-ring/puppets",
        "experiments/2026-12-01-v97-aland-senja/puppets", "experiments/2026-12-01-v98-others-defence/puppets",
        "experiments/2026-12-01-v89-dovre/puppets", "experiments/2026-12-01-v86-tf-rush/puppets",
        "experiments/2026-12-01-v82-sognefjord/puppets", "experiments/2026-11-30-gauntlet/puppets"]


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
    sp, go, hs, hg = [], 0, 0, 0
    kills = 0
    try:
        dd = D.decode(rep, with_entities=True)
        for e in dd["events"]:
            if e[1] == "tle" and e[3] == seat:
                tle += 1
            elif e[1] in ("stdout", "stdout_error"):
                if e[3] == seat:
                    d["tb"] += e[5].count("Traceback")
                    for ln in e[5].splitlines():
                        if ln.startswith("DL land.intercept spike"):
                            m2 = re.search(r"at=(\d+),(\d+)", ln)
                            if m2:
                                sp.append((e[0], int(m2.group(1)), int(m2.group(2))))
                            hs += " h=1" in ln
                        elif ln.startswith("DL land.intercept go"):
                            go += 1
                            hg += " h=1" in ln
                else:
                    pe += e[5].count("pup err")
        th = "B" if seat == "A" else "A"
        for e in dd["lifetimes"]:
            if e["team"] == th and e["kind"] == "builder_bot" and e["died"] is not None:
                x, y = e.get("last_x", e["x"]), e.get("last_y", e["y"])
                if any(r0 <= e["died"] <= r0 + 20 and max(abs(x - a), abs(y - b)) <= 1 for (r0, a, b) in sp):
                    kills += 1
        d.update(counts(rep, seat))
        ov = D.overlays(rep)
        rg = {"spike": 0, "mine": 0, "rest": 0}
        rgr = []
        for r0, uid, txt in ov["stdout"]:
            if ov["team"].get(uid) != seat:
                continue
            for ln in txt.splitlines():
                if ln.startswith("DL land.intercept "):    # uncapped (the ic_* counts above read decode()'s first 200 texts)
                    k = "icx_" + ln.split()[2]
                    d[k] = d.get(k, 0) + 1
                    d["icx_h"] = d.get("icx_h", 0) + (" h=1" in ln)
                if ln.startswith("DL land.ring "):
                    k = ln.split()[2]
                    if k in rg:
                        rg[k] += 1
                    if k in ("spike", "mine"):
                        m3 = re.search(r"at=(\d+),(\d+)", ln)
                        rgr.append("%d@%s" % (r0, m3.group(1) + "," + m3.group(2) if m3 else "?"))
        d.update({"rg_spike": rg["spike"], "rg_mine": rg["mine"], "rg_rest": rg["rest"], "rg_sp_r": rgr[:6]})
    except Exception as ex:  # noqa: BLE001
        d["decode"] = str(ex)[:80]
    d.update({"tle": tle, "pup_err": pe, "ic_spike": len(sp), "ic_heal": hs, "ic_go": go, "ic_hgo": hg,
              "ic_first": sp[0][0] if sp else None, "ic_kills": kills})
    try:
        if not os.path.exists(os.path.join(S, "KEEP_" + os.path.basename(rep))):   # touch SCRATCH/KEEP_<name> to keep one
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
