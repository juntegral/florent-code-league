#!/usr/bin/env python3
"""The six games of the two Big O dissect tickets (ops/deep_queue.jsonl, reason dissect, expect_path
experiments/2026-11-21-v11-server/bigo_expectation.md, committed before they were played: expect_commit in the queue rows).
Labels D1-D6 in finishing order (match completed_at, game number); fixed here before any of these replays was read.
Rows have the fields of games_v11.games(), so the one() functions of scene_server.py, switch_scenes.py, tied.py and
bigo_prep.py run on them unchanged. Held-out games are refused again by rr.open_game (none expected: band maps only).
  python3 -I experiments/2026-11-21-v11-server/dissect_games.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
EXPECT = "experiments/2026-11-21-v11-server/bigo_expectation.md"
SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}


def read_jsonl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def games():
    res = {r["match_id"]: r for r in read_jsonl(os.path.join(ROOT, "ops", "results.jsonl"))}
    out = []
    for q in read_jsonl(os.path.join(ROOT, "ops", "deep_queue.jsonl")):
        if q.get("reason") != "dissect" or q.get("expect_path") != EXPECT or q["map"] in SEALED:
            continue
        r = res[q["match_id"]]
        g = next(x for x in r["games"] if x["n"] == q["game"])
        out.append({"gid": "%s_%s" % (q["match_id"], q["game"]), "match_id": q["match_id"], "n": q["game"], "map": q["map"],
                    "opponent": q["opp_team"], "opp_id": q["opp_team_id"], "opp_version": (r.get("opponent") or {}).get("version"),
                    "us": g["our_side"], "won": bool(g["we_won"]), "win_condition": g.get("win_condition"),
                    "rounds": g.get("rounds"), "completed_at": q["completed_at"], "kind": q["kind"], "version": q["our_version"]})
    out.sort(key=lambda x: (x["completed_at"], x["n"]))
    for i, g in enumerate(out):
        g["label"] = "D%d" % (i + 1)
    return out


if __name__ == "__main__":
    for g in games():
        print(g["label"], g["gid"], g["map"], "seat", g["us"], "W" if g["won"] else "L", g["win_condition"], g["rounds"],
              "opp_version", g["opp_version"], "our_version", g["version"])
