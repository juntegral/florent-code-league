#!/usr/bin/env python3
"""siege-tle paired games: the active bot before (OLD) and after (NEW) the shared-BFS fix, game for game.
  python3 -I experiments/2026-12-01-siege-tle/runpair.py OLDUP NEWUP PUPDIR OUT.jsonl [--maps hallands ...] [--seeds 1 2 3]
          [--opps pup rusht cutt mirror] [--par 4]
OLDUP / NEWUP: mkup.py folders (bot v75; test opponents rusht / cutt are always taken from OLDUP, so the opponent is fixed).
Opponents: rusht, cutt, mirror (the arm against itself), pup (PUPDIR = gauntlet-built puppet folder clk78_hallands_B,
seat B only). Per game: result, our TLE turns, our Tracebacks, max exec us of our slowest unit, and a fingerprint of the
replay's events without stdout / tle (equal fingerprints = the same game move for move). Replays kept only when tle > 0."""
import argparse, hashlib, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")


def play(job):
    arm, up, oldup, pup, opp, seat, seed, scr, mp = job
    me = os.path.join(up, "v75")
    other = {"rusht": os.path.join(oldup, "rusht"), "cutt": os.path.join(oldup, "cutt"), "mirror": me, "pup": pup}[opp]
    a, b = (me, other) if seat == "A" else (other, me)
    rep = os.path.join(scr, "%s_%s_%s_%s_s%d.replay26" % (mp, arm, opp, seat, seed))
    p = subprocess.run([FCODE, "run", a, b, os.path.join(ROOT, "maps", mp + ".map26"), "--seed", str(seed), "--tle", "10", "--json", "--replay", rep],
                       capture_output=True, text=True, timeout=3600)
    out = {"map": mp, "arm": arm, "opp": opp, "seat": seat, "seed": seed}
    try:
        res = json.loads(p.stdout)
    except ValueError:
        out["exit"] = p.returncode
        out["err"] = (p.stdout + p.stderr)[-300:]
        return out
    th = "B" if seat == "A" else "A"
    out.update({"us_w": res.get("winner") == seat, "cond": res.get("win_condition"), "turns": res.get("turns"),
                "ti_us": res.get("%s_titanium_collected" % seat.lower()),
                "ti_them": res.get("%s_titanium_collected" % th.lower())})
    d = decode.decode(rep)
    ev = [e for e in d["events"] if e[1] not in ("stdout", "stdout_error", "tle")]
    out["fp"] = hashlib.sha1(json.dumps(ev).encode()).hexdigest()[:12]
    out["tle_us"] = sum(1 for e in d["events"] if e[1] == "tle" and e[3] == seat)
    out["tle_them"] = sum(1 for e in d["events"] if e[1] == "tle" and e[3] == th)
    out["tb_us"] = sum(1 for e in d["events"] if e[1] == "stdout_error" and e[3] == seat and "Traceback" in e[5])
    out["max_exec_us"] = d["result"]["max_exec_us"][seat]
    out["slow5_us"] = d["result"]["slow_turns_5ms"][seat]
    if out["tle_us"] == 0 and out["tle_them"] == 0:
        os.remove(rep)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("old"); ap.add_argument("new"); ap.add_argument("pup"); ap.add_argument("out")
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3]); ap.add_argument("--par", type=int, default=4)
    ap.add_argument("--opps", nargs="+", default=["pup", "rusht", "cutt", "mirror"])
    ap.add_argument("--maps", nargs="+", default=["hallands"])
    a = ap.parse_args()
    scr = os.path.join(os.path.dirname(os.path.abspath(a.out)), "rep_pair")
    os.makedirs(scr, exist_ok=True)
    jobs = []
    for mp in a.maps:
      for seed in a.seeds:
        for opp in a.opps:
            if opp == "pup" and mp != "hallands":
                continue
            for seat in (("B",) if opp == "pup" else ("A", "B")):
                for arm, up in (("old", a.old), ("new", a.new)):
                    jobs.append((arm, up, a.old, a.pup, opp, seat, seed, scr, mp))
    with ThreadPoolExecutor(a.par) as ex, open(a.out, "a") as f:
        for r in ex.map(play, jobs):
            f.write(json.dumps(r) + "\n"); f.flush()
            print(json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
