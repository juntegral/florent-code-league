#!/usr/bin/env python3
"""Branches from real server games where our side was version 5 (= bots/v4d, experiments/2026-11-20-band-anatomy/plan.md
line 3), combat maps, from fidelity.jsonl. The opponent is always the puppet replaying its record (open loop).
  warm      our seat = bots/v4d/main.py from round 0 (not a puppet): does the local champion reproduce the server game?
  cold@R    our seat = puppet up to R, then bots/v4d/main.py with a fresh Player per unit (cold start), R = 50, 100
  lean@R    our seat = a copy of bots/v8 (lean off = v4d) whose switch strike.lean turns on after round R
            (R = our GO round on the server, from losstag; games with a GO only): a counterfactual
Per run: first divergence round from the server replay, opponent puppet failures after it (PUPPET_FAIL lines: recorded
actions that are no longer legal), winner and win condition, wall time. --tle 10 for every run.

  python3 -I experiments/2026-11-20-branch-feasibility/branch_demo.py > experiments/2026-11-20-branch-feasibility/branch_demo.txt
Only failed commands print an EXIT line."""
import json
import multiprocessing as mp
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402
import decode  # noqa: E402
import losstag  # noqa: E402

SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/"
REPLAYS = os.path.join(SCR, "florent", "replays")
WORK = os.path.join(SCR, "branch", "demo")
FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")

LEAN_MAIN = '''from botcore import make_player
from config import merged

CFG = merged({"lean": {"on": False}})
_Base = make_player(CFG)
R = %d


class Player(_Base):
    """bots/v8 with strike.lean off (= v4d) up to round R, on after it (branch_demo.py)."""

    def run(self, ct):
        if ct.get_current_round() > R:
            CFG["lean"]["on"] = True
        return _Base.run(self, ct)
'''


def seat_of(gid):
    for l in open(os.path.join(ROOT, "experiments", "2026-11-20-situations", "games.jsonl")):
        g = json.loads(l)
        if g["gid"] == gid:
            return g["seat"], g["opponent_id"]
    return None, None


def run(mode, g, ours, opp_dir, us):
    w = os.path.join(WORK, g["gid"], mode)
    os.makedirs(w, exist_ok=True)
    loc = os.path.join(w, "local.replay26")
    a, b = (ours, os.path.join(opp_dir, "main.py")) if us == "A" else (os.path.join(opp_dir, "main.py"), ours)
    cmd = [FCODE, "run", a, b, "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10", "--json", "--mark",
           "0", "--replay", loc]
    t = time.time()
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    dt = time.time() - t
    if p.returncode != 0:
        return {"mode": mode, "exit": p.returncode, "cmd": " ".join(cmd[1:])}
    rp = os.path.join(REPLAYS, "%s_game_%s.replay26" % tuple(g["gid"].rsplit("_", 1)))
    f = branch.fidelity(rp, loc)
    them = "B" if us == "A" else "A"
    fails = [e[0] for e in decode.decode(loc)["events"] if e[1] in ("stdout", "stdout_error") and e[3] == them
             and "PUPPET_FAIL" in e[5]]
    d = f["first_divergence"]
    return {"mode": mode, "exit": 0, "first_divergence": d, "opp_fails": len(fails),
            "opp_fail_first": min(fails) if fails else None,
            "opp_fails_50_after": sum(1 for r in fails if d is not None and r <= d + 50),
            "winner_local": f["result_local"]["winner"], "wc_local": f["result_local"]["win_condition"],
            "turns_local": f["result_local"]["turns"], "winner_server": f["result_server"]["winner"],
            "turns_server": f["result_server"]["turns"], "sec": round(dt, 1)}


def one(g):
    us, opp_id = seat_of(g["gid"])
    them = "B" if us == "A" else "A"
    rp = os.path.join(REPLAYS, "%s_game_%s.replay26" % tuple(g["gid"].rsplit("_", 1)))
    sc = branch.build_script(rp, g["map"], opp_id)
    base = os.path.join(WORK, g["gid"])
    opp = branch.write_puppet(sc, them, os.path.join(base, "opp"))
    out = [run("warm", g, os.path.join(ROOT, "bots", "v4d", "main.py"), opp, us)]
    for R in (50, 100):
        if R < g["rounds_server"] - 10:
            d = branch.write_puppet(sc, us, os.path.join(base, "cold%d_bot" % R), until=R,
                                    real=os.path.join(ROOT, "bots", "v4d"))
            out.append(run("cold@%d" % R, g, os.path.join(d, "main.py"), opp, us))
    go = (losstag.analyze(rp, us, "v3")["metrics"]["strike"] or {}).get("go")
    if go is not None:
        d = os.path.join(base, "lean_bot")
        if os.path.isdir(d):
            shutil.rmtree(d)
        shutil.copytree(os.path.join(ROOT, "bots", "v8"), d, ignore=shutil.ignore_patterns("__pycache__", "main*.py",
                                                                                          "c_*.py"))
        with open(os.path.join(d, "main.py"), "w") as fh:
            fh.write(LEAN_MAIN % go)
        out.append(run("lean@%d" % go, g, os.path.join(d, "main.py"), opp, us))
    return g, us, out


def main():
    gs = []
    for l in open(os.path.join(HERE, "fidelity.jsonl")):
        g = json.loads(l)
        if g["version"] == 5 and g["map"] not in ("oresund", "inari"):
            gs.append(g)
    print("$ python3 -I experiments/2026-11-20-branch-feasibility/branch_demo.py   (%d games)" % len(gs))
    rows = []
    with mp.Pool(4) as pool:
        for g, us, out in pool.imap_unordered(one, gs):
            rows.append((g, us, out))
    rows.sort(key=lambda x: (x[0]["map"], x[0]["gid"]))
    with open(os.path.join(HERE, "branch_demo.jsonl"), "w") as fh:
        for g, us, out in rows:
            print("%-9s %s us %s vs %-24s server: winner %s at %d" % (g["map"], g["gid"][:10], us, g["opponent"][:24],
                                                                       out[0].get("winner_server"),
                                                                       out[0].get("turns_server", 0)))
            for o in out:
                if o["exit"]:
                    print("EXIT %d %s" % (o["exit"], o["cmd"]))
                    continue
                print("   %-9s first divergence %5s | opponent puppet fails %4d (first r%s, within 50 rounds after "
                      "divergence %d) | local winner %s %s at %d | %.1fs" % (
                          o["mode"], o["first_divergence"], o["opp_fails"], o["opp_fail_first"],
                          o["opp_fails_50_after"], o["winner_local"], o["wc_local"], o["turns_local"], o["sec"]))
                fh.write(json.dumps({"gid": g["gid"], "map": g["map"], "us": us, "opponent": g["opponent"], **o},
                                    sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
