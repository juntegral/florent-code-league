#!/usr/bin/env python3
"""Review O7 (gate.clock, docs/selection-argument-5.md 5.3): what the formula does on the departures that S5 counted as
under fire, plus every departure of the won games (could it block a winning departure?).
Games: S5/scan5.py's list and filters (scan5.game_list, scan5.refuse) with scan5.VERDICT_MAPS excluded before decoding;
only rows of S5/scan5_games.jsonl that have a departure (gos) are opened. One process. ops/cache/match_info not read.
Per departure round g (PREP -> GO, scan5's definition) and each round t of the 40 rounds before it the formula is
evaluated as the argument writes it (5.3): window = the 20 rounds up to t (alarm_hold), two readings of "rho":
  rho_drop = sum of the HP decreases in the window / 20 (heals ignored)      [5.3 item 1 read literally]
  rho_net  = max(0, HP(t-20) - HP(t)) / 20                                  [net of heals]
  D        = max(5, Manhattan(core, enemy core) - 7)  (bots/v12/strike.py:95-100 with the true enemy core)
  block    = rho > 0 and D + 500/36 >= HP(t) / rho
Prints, per departure: HP, D, both rho, block at g, and the number of the 40 rounds before g that would have blocked.
  python3 -I experiments/2026-11-22-selection-5/review/clock_check.py > experiments/2026-11-22-selection-5/review/clock_check.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
S5 = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, S5)
import scan5  # noqa: E402

rr = scan5.rr
T4 = 500.0 / 36


def main():
    rows = {json.loads(l)["gid"]: json.loads(l) for l in open(os.path.join(S5, "scan5_games.jsonl"))}
    H, games = scan5.game_list()
    print("$ python3 -I experiments/2026-11-22-selection-5/review/clock_check.py")
    seen = set()
    n_open = 0
    for g in games:
        row = rows.get(g["gid"])
        if row is None or g["gid"] in seen or not row["gos"]:
            continue
        uf = any(x["under_fire"] for x in row["gos"])
        if not (uf or row["won"]):
            continue
        if g["map"] in scan5.VERDICT_MAPS or scan5.refuse(H, g):
            continue
        seen.add(g["gid"])
        n_open += 1
        D_ = rr.decode.decode(rr.replay_path(g), with_entities=False)
        us = g["us"]
        them = "B" if us == "A" else "A"
        c = next(tuple(x["pos"]) for x in D_["header"]["cores"] if x["team"] == us)
        e = next(tuple(x["pos"]) for x in D_["header"]["cores"] if x["team"] == them)
        D = max(5, abs(c[0] - e[0]) + abs(c[1] - e[1]) - 7)
        hp = [rr_["%s" % us]["core_hp"] for rr_ in D_["rounds"]]
        for x in row["gos"]:
            gr = x["r"]

            def ev(t):
                lo = max(1, t - 19)
                drop = sum(max(0, hp[q - 1] - hp[q]) for q in range(lo, t + 1)) / 20.0
                net = max(0, hp[max(0, t - 20)] - hp[t]) / 20.0
                b1 = drop > 0 and D + T4 >= hp[t] / drop
                b2 = net > 0 and D + T4 >= hp[t] / net
                return drop, net, b1, b2
            d, n, b1, b2 = ev(gr)
            pre = [ev(t) for t in range(max(1, gr - 40), gr + 1)]
            print("%-5s %-4s %-22s %-9s won=%-5s go r%-4d uf=%-5s hp %3d D %2d | rho_drop %5.2f rho_net %5.2f | block drop %-5s net %-5s"
                  " | rounds of 41 before go blocking: drop %2d net %2d | end r%d" % (
                      row["pop"], row["tag"], row["opp"][:22], row["map"], row["won"], gr, x["under_fire"], hp[gr], D, d, n,
                      b1, b2, sum(1 for p in pre if p[2]), sum(1 for p in pre if p[3]), len(hp) - 1))
    print("departure games opened: %d" % n_open)
    print("EXIT lines: none")


if __name__ == "__main__":
    main()
