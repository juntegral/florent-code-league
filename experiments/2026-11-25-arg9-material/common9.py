"""Shared helpers for arg9 material: the 140 server games of argument 9 (4 windows x 5 pinned opponents x 7 maps), seat, seed,
replay path, holdout check on both team ids, uploaded folders (scratch up9). Reuses arg8 common (game list of argument 8 for the
v15 base cells). Never prints match_info objects."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-material"))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-cf"))
import common as c8  # noqa: E402  (chdir ROOT, sys.path ops/tools)
from common import *  # noqa: F401,F403,E402
import challenge, holdout  # noqa: E402

HERE8 = os.path.join(os.path.dirname(HERE), "2026-11-25-arg8-material")
HERE = os.path.dirname(os.path.abspath(__file__))   # after the star import (arg8 common also defines HERE)
SCRATCH = os.path.dirname(c8.SCR)
UP9 = os.path.join(SCRATCH, "up9")
WORK9 = os.path.join(SCRATCH, "arg9mat")
VER = {19: "base", 20: "holdn", 21: "ring", 22: "fold"}
UPDIR9 = {"base": "base", "holdn": "holdn", "ring": "ring", "fold": "fold"}
PARAMS9 = {k: os.path.join(UP9, k, "params.py") for k in UPDIR9}


def load9():
    ops = challenge.Ops()
    ids, order = set(), {}
    for l in open("ops/challenges.jsonl"):
        r = json.loads(l)
        if r.get("expect_path") == "docs/selection-argument-9.md" and r.get("outcome") == "sent" and r.get("our_version_at_send") in VER:
            ids.add(r["match_id"]); order[r["match_id"]] = r["t"]
    assert len(ids) == 20, len(ids)
    gs = [g for g in ops.games() if g["match_id"] in ids]
    seeds = {}
    for m in ids:
        info = json.load(open(ops.info_path(m)))
        for g in info["games"]:
            seeds[(m, g["gameNumber"])] = g["mapSeed"]
    H = holdout.Holdout()
    out = []
    for g in gs:
        assert g["map"] not in FORBID, g["map"]
        arm = VER[g["version"]]
        g = dict(g, arm=arm, seed=seeds[(g["match_id"], g["game"])], opp_side="B" if g["seat"] == "A" else "A")
        g["gid"] = "%s_game_%s" % (g["match_id"], g["game"])
        g["path"] = os.path.join(REPLAYS, g["gid"] + ".replay26")
        g["holdout"] = H.why(g["match_id"], g["map"], g["team_id"]) or H.why(g["match_id"], g["map"], OUR_ID)
        out.append(g)
    return out, ops


def games8():
    gs, ops = c8.load()
    return gs
