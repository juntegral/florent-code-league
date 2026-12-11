#!/usr/bin/env python3
"""Run pre-registered server scenes (scenes.json from scenes.py) with a bot of ours taking over at round R.

  python3 -I experiments/2026-12-11-exp-a/scene_run.py SCENES.json REPDIR BOTDIR OUTDIR [--seeds srv,1,2] [-P 4]
  python3 -I experiments/2026-12-11-exp-a/scene_run.py SCENES.json REPDIR prefix OUTDIR      (fidelity: both sides puppets)

Per scene: the map is rebuilt from the replay header (widened board, no pit field), the opponent is the react puppet of
tools/replay/branch.py (record up to R, then reactive), our side replays our record up to R and then every unit runs
BOTDIR's Player (cold start). Env PUPPET_REACT_FROM=R. Game: fcode run A B MAP --seed S --tle 10 --json --replay.
One JSON line per game in OUTDIR/res.jsonl: scene key, seed, winner, cond, turns, our core HP at R and at the server
death round T, death round of our core (None if alive at the end), survival = min(death, T) - R, alive_at_T.
Replays stay in OUTDIR (scratch)."""
import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
import branch  # noqa: E402
import decode  # noqa: E402
import mapcodec  # noqa: E402

FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")


def key(s):
    return "%s_%d_%s_%s" % (s["match"][:8], s["game"], s["map"], s["seat"])


def prep(s, rep, out):
    d = os.path.join(out, "scn", key(s))
    os.makedirs(d, exist_ok=True)
    mp = os.path.join(d, "map.map26")
    sp = os.path.join(d, "script.json")
    if not os.path.exists(sp):
        H = decode.decode(rep)["header"]
        cores = [(0 if c["team"] == "A" else 1, c["pos"][0], c["pos"][1]) for c in sorted(H["cores"], key=lambda c: c["team"])]
        m = {"width": H["width"], "height": H["height"], "rows": [[int(c) for c in row] for row in H["rows"]], "cores": cores, "symmetry": 0,
             "game_mode": H.get("game_mode") or 0, "pit": None}
        mapcodec.write(mp, m)
        sc = branch.build_script(rep, check_holdout=False)
        json.dump(sc, open(sp, "w"))
    return d, mp, json.load(open(sp))


def play(job):
    s, rep, bot, out, seed = job
    d, mp, sc = prep(s, rep, out)
    us = s["seat"]
    them = "B" if us == "A" else "A"
    tag = "%s_%s_s%s" % (key(s), os.path.basename(bot.rstrip("/")) if bot != "prefix" else "prefix", seed)
    g = os.path.join(out, "g", tag)
    R = s["R"]
    branch.write_puppet(sc, them, os.path.join(g, them), mode="react")
    if bot == "prefix":
        branch.write_puppet(sc, us, os.path.join(g, us), mode="record")
    else:
        branch.write_puppet(sc, us, os.path.join(g, us), until=R, real=os.path.abspath(bot), mode="record")
    rp = os.path.join(out, "rep", tag + ".replay26")
    os.makedirs(os.path.dirname(rp), exist_ok=True)
    srv_seed = s["seed"] if seed == "srv" else int(seed)
    env = dict(os.environ, FCODE_NO_UPDATE_CHECK="1", PUPPET_REACT_FROM=str(R))
    r = subprocess.run([FCODE, "run", os.path.join(g, "A", "main.py"), os.path.join(g, "B", "main.py"), mp,
                        "--seed", str(srv_seed), "--tle", "10", "--json", "--mark", "0", "--replay", rp],
                       capture_output=True, text=True, env=env, cwd=g, timeout=3000)
    row = {"scene": key(s), "opp": s["opp"], "bot": bot, "seed": seed, "R": R, "T": s["turns"]}
    try:
        res = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        row["error"] = (r.stderr or r.stdout)[-300:]
        return row
    D = decode.decode(rp)
    hp = [rw[us.lower()]["core_hp"] if us.lower() in rw else rw[us]["core_hp"] for rw in D["rounds"]]
    death = None
    if res.get("win_condition") == "core_destroyed" and res.get("winner") == them:
        death = res.get("turns")
    T = s["turns"]
    row.update({"winner": res.get("winner"), "cond": res.get("win_condition"), "turns": res.get("turns"),
                "hp_R": hp[R] if R < len(hp) else None, "hp_T": hp[T - 1] if T - 1 < len(hp) else hp[-1],
                "death": death, "survival": (min(death, T) if death else T) - R, "alive_at_T": death is None or death > T,
                "tb": len([e for e in D["events"] if e[1] == "stdout_error" and e[3] == us]),
                "tle": D["result"]["tle_turns"].get(us, 0)})
    if bot == "prefix":
        row["fidelity"] = branch.fidelity(rep, rp)["first_divergence"]
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes")
    ap.add_argument("rep")
    ap.add_argument("bot")
    ap.add_argument("out")
    ap.add_argument("--seeds", default="srv,1,2")
    ap.add_argument("-P", type=int, default=4)
    ap.add_argument("--only")
    a = ap.parse_args()
    sc = [s for s in json.load(open(a.scenes)) if s["keep"]]
    if a.only:
        sc = [s for s in sc if key(s) in a.only.split(",")]
    os.makedirs(a.out, exist_ok=True)
    jobs = [(s, os.path.join(a.rep, "%s_%d.replay26" % (s["match"][:8], s["game"])), a.bot, a.out, seed)
            for s in sc for seed in a.seeds.split(",")]
    for s in sc:                                   # build maps / scripts once, serially
        prep(s, os.path.join(a.rep, "%s_%d.replay26" % (s["match"][:8], s["game"])), a.out)
    with open(os.path.join(a.out, "res.jsonl"), "a") as fh, ThreadPoolExecutor(a.P) as ex:
        for row in ex.map(play, jobs):
            fh.write(json.dumps(row) + "\n")
            fh.flush()
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
