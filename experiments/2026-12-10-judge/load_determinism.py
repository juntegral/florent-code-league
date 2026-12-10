#!/usr/bin/env python3
"""Does the Florent engine play a different game under parallel load than alone? (2026-12-10, judge design input)

run:     python3 -I load_determinism.py run --par N --tag T --out DIR
         plays the fixed game list (MAPS x seats A/B, bots v16 vs v15, seed 1, --tle 10) with N games at once and writes
         DIR/T.jsonl: one row per game with winner, turns, condition, the per-turn state hash of the replay
         (tools/fastrun/statehash.py: every recorded change except the measured CPU time), TLE counts per side,
         wall seconds and the 1-minute load average before and after the game.
compare: python3 -I load_determinism.py compare DIR/X.jsonl DIR/Y.jsonl
         games whose final state hash differs, whose winner differs, and whether either run had a TLE.
Standard library only. Replays go to DIR and are deleted after hashing (never committed).
"""
import argparse
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "fastrun"))
import statehash  # noqa: E402

FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
# maps of every size class in maps/dev (the list harness/florent.json already uses, minus two of the same size)
MAPS = ["dev/gen_rot_8x8", "dev/gen_mx_12x12", "dev/dev_walls16", "dev/gen_rot_16x16", "dev/gen_my_24x14",
        "dev/gen_mx_20x20", "dev/gen_mx_24x24", "dev/gen_rot_30x20"]
US, OPP = "bots/v16", "bots/v15"


def games():
    out = []
    for m in MAPS:
        for seat in ("A", "B"):
            a, b = (US, OPP) if seat == "A" else (OPP, US)
            out.append({"map": m, "seat": seat, "a": a, "b": b})
    return out


def load1():
    with open("/proc/loadavg") as f:
        return float(f.read().split()[0])


def play(g, outdir, tag, i):
    rp = os.path.join(outdir, "%s_%02d.replay26" % (tag, i))
    cmd = [FCODE, "run", os.path.join(ROOT, g["a"]), os.path.join(ROOT, g["b"]),
           os.path.join(ROOT, "maps", g["map"] + ".map26"), "--seed", "1", "--tle", "10", "--json", "--mark", "0",
           "--replay", rp]
    env = dict(os.environ, FCODE_NO_UPDATE_CHECK="1")
    l0, t0 = load1(), time.time()
    p = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=outdir, stdin=subprocess.DEVNULL)
    wall, l1 = time.time() - t0, load1()
    row = dict(g, i=i, wall_s=round(wall, 2), load_before=l0, load_after=l1, exit=p.returncode)
    try:
        res = json.loads(p.stdout)
        with open(rp, "rb") as fh:
            s = statehash.summarize(fh.read())
        row.update(winner=res["winner"], turns=res["turns"], cond=res["win_condition"], final=s["final"][:16],
                   tle_a=s["tle"].get("A", 0), tle_b=s["tle"].get("B", 0), turn_hashes=s["turn_hashes"])
    except Exception as e:      # recorded, never skipped
        row["error"] = "%s: %s | %s" % (type(e).__name__, e, p.stderr[-300:])
    if os.path.exists(rp):
        os.remove(rp)
    return row


def cmd_run(a):
    os.makedirs(a.out, exist_ok=True)
    gl = games()
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=a.par) as ex:
        rows = list(ex.map(lambda ig: play(ig[1], a.out, a.tag, ig[0]), enumerate(gl)))
    with open(os.path.join(a.out, a.tag + ".jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    tle = sum(1 for r in rows if r.get("tle_a", 0) + r.get("tle_b", 0) > 0)
    print(json.dumps({"tag": a.tag, "par": a.par, "games": len(rows), "errors": sum(1 for r in rows if "error" in r),
                      "games_with_tle": tle, "wall_s": round(time.time() - t0, 1),
                      "mean_game_wall_s": round(sum(r["wall_s"] for r in rows) / len(rows), 2)}))


def cmd_compare(a):
    def rd(p):
        with open(p) as f:
            return {r["i"]: r for r in map(json.loads, f)}
    x, y = rd(a.x), rd(a.y)
    diff = winner = diff_no_tle = 0
    for i in sorted(x):
        r, s = x[i], y[i]
        if "error" in r or "error" in s:
            print("ERROR in game", i)
            continue
        if r["final"] != s["final"]:
            diff += 1
            tle = (r["tle_a"] + r["tle_b"], s["tle_a"] + s["tle_b"])
            ft = statehash.first_diff(r["turn_hashes"], s["turn_hashes"])
            if tle == (0, 0):
                diff_no_tle += 1
            if r["winner"] != s["winner"]:
                winner += 1
            print("DIFF %-20s seat %s  winner %s/%s  turns %d/%d  cond %s/%s  tle %s  first_diff_turn %s"
                  % (r["map"], r["seat"], r["winner"], s["winner"], r["turns"], s["turns"], r["cond"], s["cond"],
                     tle, ft))
    print(json.dumps({"x": os.path.basename(a.x), "y": os.path.basename(a.y), "compared": len(x), "differ": diff,
                      "differ_without_tle": diff_no_tle, "winner_differs": winner}))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--par", type=int, required=True)
    r.add_argument("--tag", required=True)
    r.add_argument("--out", required=True)
    c = sub.add_parser("compare")
    c.add_argument("x")
    c.add_argument("y")
    a = ap.parse_args()
    {"run": cmd_run, "compare": cmd_compare}[a.cmd](a)


if __name__ == "__main__":
    main()
