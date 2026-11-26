#!/usr/bin/env python3
"""arg11 count, step 0: the two server windows of pinned top opponents (v20 'holdn' window of argument 9, 35 games;
v26 PKG1 window of argument 10, 35 games), from the loaders of the material folders (they read match_info inside the
program only; nothing of it is printed). Held-out games (holdout.py, both team ids) and the sealed / verdict maps are
dropped BEFORE any decode. Writes windows.json (path, map, match, game, our seat, opponent name, window). Decodes nothing.
Usage: python3 -I experiments/2026-11-26-arg11-count/windows.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-26-arg10-material"))
import common26  # noqa: E402  (chdir ROOT)
import common10  # noqa: E402

FORBID = {"sognefjord", "aland", "andoya", "gotland", "varanger", "lofoten", "samso", "inari"}


def main():
    out, skip = [], {}
    g26, _ = common26.load26()
    base = [g for g in common10.load_base() if g["arm"] == "holdn"]
    for win, gs in (("v26", g26), ("v20holdn", base)):
        for g in gs:
            if g["map"] in FORBID:
                skip["forbid"] = skip.get("forbid", 0) + 1
                continue
            if g.get("holdout"):
                skip["holdout"] = skip.get("holdout", 0) + 1
                continue
            if not os.path.isfile(g["path"]):
                skip["no_replay"] = skip.get("no_replay", 0) + 1
                continue
            out.append({"window": win, "path": g["path"], "map": g["map"], "match_id": g["match_id"], "game": g["game"],
                        "seat": g["seat"], "opp_name": g["team"], "opp_id": g["team_id"], "version": g["version"]})
    json.dump(out, open(os.path.join(HERE, "windows.json"), "w"), indent=0)
    print("windows:", {w: sum(1 for o in out if o["window"] == w) for w in ("v26", "v20holdn")}, "skipped:", skip)


if __name__ == "__main__":
    main()
