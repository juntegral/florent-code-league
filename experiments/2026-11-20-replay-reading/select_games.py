#!/usr/bin/env python3
"""Step 1 of the replay-reading trial: choose the 8 games by a rule fixed BEFORE any of them is decoded.

Reads only ops/results.jsonl, ops/challenges.jsonl and tools/replay/holdout.py (no replay is opened here).

RULE (written before running; the rule sees win/loss and the map of a game, nothing from inside a replay):
  pool    games of our server version 5 whose match was sent as a challenge of the set "band" (ops/challenges.jsonl),
          not held out (tools/replay/holdout.py Holdout.why is None, scored_map false), map != oresund
          (oresund is the economy map: the strike GO -> PLACE -> FIRE is off there by design, bots/v4d/strike.py:27,
          so "did the plan work" has no meaning in this trial's sense).
  order   games sorted by (match completed_at, game number).
  slots   in this order: Pantheon loss, Pantheon loss, The Flotte Experience loss, The Flotte Experience loss,
          Lorem Ipsum loss, Big O loss, 5m win, Big O win.
  pick    each slot takes the FIRST game in the order with that opponent and outcome whose map no earlier slot OF THE
          SAME OUTCOME GROUP (losses / wins) has taken ("prefer different maps": six losses on six different combat
          maps; the two wins on two different maps). Maps may repeat between a loss and a win (six combat maps, eight games).
Usage: python3 -I experiments/2026-11-20-replay-reading/select_games.py   (writes selection.json next to this file)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import holdout  # noqa: E402

SLOTS = [("Pantheon", False), ("Pantheon", False), ("The Flotte Experience", False), ("The Flotte Experience", False),
         ("Lorem Ipsum", False), ("Big O", False), ("5m", True), ("Big O", True)]
VERSION = 5
SET = "band"
ECO_MAP = "oresund"


def read_jsonl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def pool():
    H = holdout.Holdout(ROOT)
    band = set(c["match_id"] for c in read_jsonl(os.path.join(ROOT, "ops", "challenges.jsonl"))
               if c.get("set") == SET and c.get("match_id"))
    rows, held = [], 0
    for r in read_jsonl(os.path.join(ROOT, "ops", "results.jsonl")):
        if r["match_id"] not in band or r.get("our_version") != VERSION:
            continue
        opp = r.get("opponent") or {}
        for g in r.get("games", []):
            why = H.why(r["match_id"], g["map"], opp.get("team_id"))
            if why or g.get("scored_map"):
                held += 1
                continue
            rows.append({"gid": "%s_%s" % (r["match_id"], g["n"]), "match_id": r["match_id"], "n": g["n"],
                         "map": g["map"], "opponent": opp.get("team_name"), "opp_id": opp.get("team_id"),
                         "us": g["our_side"], "won": bool(g.get("we_won")), "win_condition": g.get("win_condition"),
                         "rounds": g.get("rounds"), "seed": g.get("seed"), "completed_at": r.get("completed_at")})
    rows.sort(key=lambda x: (x["completed_at"], x["n"]))
    return rows, held


def main():
    rows, held = pool()
    print("pool: version %d, set %s: %d games not held out (%d held out and skipped), %d on %s (excluded from the pick)" % (
        VERSION, SET, len(rows), held, sum(1 for x in rows if x["map"] == ECO_MAP), ECO_MAP))
    taken = {True: set(), False: set()}
    used = set()
    out = []
    for k, (opp, won) in enumerate(SLOTS):
        pick = next((x for x in rows if x["opponent"] == opp and x["won"] == won and x["map"] != ECO_MAP
                     and x["map"] not in taken[won] and x["gid"] not in used), None)
        if pick is None:
            print("slot %d (%s, %s): no game" % (k + 1, opp, "win" if won else "loss"))
            continue
        taken[won].add(pick["map"])
        used.add(pick["gid"])
        pick = dict(pick, slot=k + 1, label="G%d" % (k + 1))
        out.append(pick)
        print("G%d %-22s %-4s %-8s seat %s  %-18s rounds %4d  match %s game %d  completed %s" % (
            k + 1, opp, "win" if won else "loss", pick["map"], pick["us"], pick["win_condition"], pick["rounds"],
            pick["match_id"][:8], pick["n"], pick["completed_at"]))
    with open(os.path.join(HERE, "selection.json"), "w") as fh:
        json.dump({"rule": __doc__, "games": out}, fh, indent=1, sort_keys=True)
    print("wrote selection.json (%d games)" % len(out))


if __name__ == "__main__":
    main()
