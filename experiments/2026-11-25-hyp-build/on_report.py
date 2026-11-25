#!/usr/bin/env python3
"""Switch-on games against their SHIP3D twins (experiments/2026-11-25-hyp-build): pairs each game of the ON entry with
the game of the base entry (bots/v15 at a4dc908, SHIP3D + MARK + REPORT, the same cpu.soft_us 10^9 and --tle 10) of the
same seat, opponent, map and seed. Per game: the DL lines of the switch's decision/method (how often it fired), the round
of the first one, the first round where the two games differ (tools/replay/branch.py fidelity: entities, team numbers,
store) and what differs there. OK when the games do not differ, or differ first at or after the first DL line's round
(a leak = a difference before the switch said it acted). Plus the safety counts of the ON games (failed runs,
tracebacks, caught exceptions of our units, timed-out turns, the max unit-turn time of our side).
  python3 -I on_report.py ON_ROWS --on id_X.py --base id_bmark.py --dl DEC/METH[,DEC/METH] BASE_ROWS..."""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402
import dl_decode  # noqa: E402

PARAMS = os.path.join(ROOT, "bots", "v15", "params.py")


def arg(name):
    return sys.argv[sys.argv.index(name) + 1]


def load(paths, ent):
    out = {}
    for p in paths:
        for ln in open(p):
            r = json.loads(ln)
            for seat, me, opp in (("A", r["a"], r["b"]), ("B", r["b"], r["a"])):
                if me.endswith("/" + ent):
                    out[(seat, opp.split("/")[-1], r["map"], r["seed"])] = (seat, r)
    return out


def main():
    on = load([sys.argv[1]], arg("--on"))
    rest = [a for i, a in enumerate(sys.argv[2:], 2) if not a.startswith("--") and sys.argv[i - 1] not in
            ("--on", "--base", "--dl")]
    base = load(rest, arg("--base"))
    want = [tuple(x.split("/", 1)) for x in arg("--dl").split(",")]
    tot = collections.Counter()
    chosen = collections.Counter()
    mx = (0, None)
    for k in sorted(on):
        seat, r = on[k]
        rp = r.get("replay") or {}
        tot["games"] += 1
        tot["fail"] += r["exit"] != 0 or bool(r.get("stderr_tb")) or bool(rp.get("stdout_errors"))
        tot["caught"] += (r.get("caught_errors") or {}).get(seat, 0)
        tot["tle"] += sum((rp.get("tle_turns") or {}).values())
        us = (rp.get("max_exec_us") or {}).get(seat, 0)
        if us > mx[0]:
            mx = (us, "%s %s seat %s" % (k[1], k[2], seat))
        out = dl_decode.read(r["replay_path"], PARAMS, seat)
        fire = [x for x in out["lines"] if (x["decision"], x["method"]) in want and x["chosen"] != "capped"]
        for x in fire:
            chosen[x["chosen"]] += 1
        f0 = min((x["round"] for x in fire), default=None)
        tot["fired_games"] += bool(fire)
        tot["dl_lines"] += len(fire)
        b = base.get(k)
        if b is None:
            tot["unpaired"] += 1
            print("seat %s %-20s %-22s fired %3d first_DL %-5s (no base twin)" % (seat, k[1], k[2], len(fire), f0))
            continue
        fid = branch.fidelity(b[1]["replay_path"], r["replay_path"])
        d = fid["first_divergence"]
        good = d is None or (f0 is not None and d >= f0)
        tot["pairs"] += 1
        tot["ok"] += good
        tot["same"] += d is None
        what = "" if d is None else "; ".join(fid["diff"] or [])[:150]
        print("seat %s %-20s %-22s fired %3d first_DL %-5s first_div %-5s %s win on=%s base=%s %s" % (
            seat, k[1], k[2], len(fire), f0, d, "OK" if good else "LEAK", (r["res"] or {}).get("winner"),
            (b[1]["res"] or {}).get("winner"), what))
    print()
    print("games %d, fired in %d (DL lines %d: %s); pairs %d: no divergence %d, OK %d, leaks %d, unpaired %d" % (
        tot["games"], tot["fired_games"], tot["dl_lines"], dict(chosen), tot["pairs"], tot["same"], tot["ok"],
        tot["pairs"] - tot["ok"], tot["unpaired"]))
    print("safety (ON games, --tle 10): failed runs %d, caught exceptions %d, timed-out turns %d, max unit turn %d us (%s)"
          % (tot["fail"], tot["caught"], tot["tle"], mx[0], mx[1]))


if __name__ == "__main__":
    main()
