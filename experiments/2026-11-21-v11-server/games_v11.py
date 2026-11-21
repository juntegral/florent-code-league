#!/usr/bin/env python3
"""Game lists for the v11 server verdict (v11 = server submission version 10, bots/v11, entry SHIP).
  version 10  the candidate games of ops/deep_queue.jsonl (reason candidate, our_version 10): one band pass, 42 games
  version 9   v10's band games (ops/challenges.jsonl set band) against the same opponent submissions (baseline only:
              read for docs/selection-argument-2.md, so never an evaluation)
  version 5   v4d's band games against the same opponent submissions (baseline only, as in the v10 verdict)
Rows have the fields of experiments/2026-11-21-v10-server/scene_server.games(), so that module's one()/extras() run on
them unchanged (scene_server.games is replaced by games() below in every script of this folder). Held-out games are
dropped here and refused again by rr.open_game; sealed maps are refused by scene_server.one()."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-20-replay-reading"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-21-v10-server"))
import rr  # noqa: E402

SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
NAME = {10: "v11", 9: "v10", 5: "v4d"}
_CACHE = []


def read_jsonl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def games():
    if _CACHE:
        return [dict(g) for g in _CACHE[0]]
    res = {r["match_id"]: r for r in read_jsonl(os.path.join(ROOT, "ops", "results.jsonl"))}
    ver = {m: (r.get("opponent") or {}).get("version") for m, r in res.items()}
    opp = {}
    out = []
    for q in read_jsonl(os.path.join(ROOT, "ops", "deep_queue.jsonl")):
        if q.get("reason") != "candidate" or q.get("our_version") != 10:
            continue
        r = res[q["match_id"]]
        g = next(x for x in r["games"] if x["n"] == q["game"])
        opp[q["opp_team"]] = q["opp_version"]
        out.append({"gid": "%s_%s" % (q["match_id"], q["game"]), "match_id": q["match_id"], "n": q["game"], "map": q["map"],
                    "opponent": q["opp_team"], "opp_id": q["opp_team_id"], "opp_version": q["opp_version"],
                    "us": g["our_side"], "won": bool(g["we_won"]), "win_condition": g.get("win_condition"),
                    "rounds": g.get("rounds"), "completed_at": q["completed_at"], "kind": q["kind"], "version": 10})
    for v in (9, 5):
        for g in rr.band_games(version=v):
            if g["held_out"] or g["map"] in SEALED or opp.get(g["opponent"]) != ver.get(g["match_id"]):
                continue
            g = dict(g)
            g.update({"opp_version": ver.get(g["match_id"]), "kind": "band", "version": v})
            out.append(g)
    out.sort(key=lambda x: (-x["version"], x["completed_at"], x["n"]))
    _CACHE.append(out)
    return [dict(g) for g in out]


if __name__ == "__main__":
    import collections
    G = games()
    print(collections.Counter((NAME[g["version"]], g["opponent"]) for g in G))
