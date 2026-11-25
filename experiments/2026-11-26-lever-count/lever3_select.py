#!/usr/bin/env python3
"""Lever count 3, step 1: choose the replays to decode. Filters BEFORE any decode (holdout.py with both team ids,
verdict maps, graphfeat.refuse_holdout). Writes the selected list; decodes nothing."""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from holdout import Holdout  # noqa: E402
import graphfeat  # noqa: E402

VERDICT_MAPS = {"lofoten", "samso", "inari"}
SEALED_NAMES = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
TOP_N = 10
SCRATCH = os.environ.get("FLORENT_SCRATCH") or sorted(glob.glob("/tmp/claude-0/-home-user/*/scratchpad/florent"))[0]
RDIR = os.path.join(SCRATCH, "replays")


def main():
    lad = sorted(glob.glob(os.path.join(ROOT, "loop", "ladder", "*-ladder.json")))[-1]
    top = {t["team_id"] for t in json.load(open(lad))["teams"] if t["rank"] <= TOP_N}
    us = json.load(open(os.path.join(ROOT, "ops", "config.json")))["our_team_id"]
    ho = Holdout(ROOT)
    sk = {}
    sel = []

    def skip(why):
        sk[why] = sk.get(why, 0) + 1
    for f in sorted(glob.glob(os.path.join(ROOT, "ops", "features", "*.json"))):
        d = json.load(open(f))
        mid, gn = d["match_id"], d["game"]
        ids = {s: d["teams"][s]["team_id"] for s in ("A", "B")}
        if d["map"] in VERDICT_MAPS:
            skip("verdict_map"); continue
        if d["map"] in SEALED_NAMES:
            skip("sealed_map"); continue
        if any(ho.why(mid, d["map"], ids[s]) for s in ("A", "B")):
            skip("holdout"); continue
        if d.get("winner_side") not in ("A", "B"):
            skip("draw"); continue
        if ids["A"] in top and ids["B"] in top:
            grp = "b"
        elif us in ids.values() and (set(ids.values()) - {us}) <= top:
            grp = "a"
        else:
            skip("not_top10_pair"); continue
        rp = os.path.join(RDIR, "%s_game_%d.replay26" % (mid, gn))
        if not os.path.isfile(rp):
            skip("replay_not_local"); continue
        try:
            for s in ("A", "B"):
                graphfeat.refuse_holdout(rp, d["map"], ids[s])
        except SystemExit as e:
            skip("refuse_holdout"); continue
        assert d["map"] not in VERDICT_MAPS | SEALED_NAMES
        sel.append({"group": grp, "path": rp, "feat": f, "map": d["map"], "match_id": mid, "game": gn})
    json.dump(sel, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lever3_selected.json"), "w"))
    print("ladder snapshot:", os.path.basename(lad), "top_n:", TOP_N)
    print("skipped:", sk)
    print("selected:", {g: sum(1 for s in sel if s["group"] == g) for g in "ab"})


if __name__ == "__main__":
    main()
