"""Shared helpers for the arg9b material: the 105 server games of the three arms of docs/selection-argument-9.md 16 (windows 23 = RING20,
24 = FOLD20, 25 = RELAY20; 5 pinned opponents x 7 maps), plus the comparison base games of the previous batch (v20 "holdn" window and the
v19 "base" window of experiments/2026-11-25-arg9-material, same opponent submissions). Seat, seed, replay path, holdout check on BOTH team ids.
Never prints match_info objects (mapSeed is read inside the program only)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-material"))
import common9 as c9  # noqa: E402  (chdir ROOT, sys.path ops/tools, FORBID, REPLAYS, FCODE, OUR_ID ...)
from common9 import *  # noqa: F401,F403,E402
import challenge, holdout  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = c9.SCRATCH
UP10 = os.path.join(SCRATCH, "up10")
UPLOG = os.path.join(SCRATCH, "arg9bmat", "up")          # diagnostic copies (stderr lines), built by mklogcopies10.py
WORK10 = os.path.join(SCRATCH, "arg9bmat")
VER10 = {23: "ring", 24: "fold", 25: "relay"}
SEEN_FORBID = set(c9.FORBID) | {"lofoten", "samso", "inari"}


def load10():
    """The 105 arm games: dicts with arm in ring | fold | relay."""
    ops = challenge.Ops()
    ids = {}
    for l in open("ops/challenges.jsonl"):
        r = json.loads(l)
        if (r.get("expect_path") == "docs/selection-argument-9.md" and r.get("outcome") == "sent" and r.get("purpose") == "dissect"
                and r.get("our_version_at_send") in VER10 and r["t"] >= "2026-11-25T13"):
            ids[r["match_id"]] = r["t"]
    assert len(ids) == 15, len(ids)
    gs = [g for g in ops.games() if g["match_id"] in ids]
    seeds = {}
    for m in ids:
        info = json.load(open(ops.info_path(m)))
        for g in info["games"]:
            seeds[(m, g["gameNumber"])] = g["mapSeed"]
    H = holdout.Holdout()
    out = []
    for g in gs:
        assert g["map"] not in SEEN_FORBID, g["map"]
        arm = VER10[g["version"]]
        g = dict(g, arm=arm, seed=seeds[(g["match_id"], g["game"])], opp_side="B" if g["seat"] == "A" else "A")
        g["gid"] = "%s_game_%s" % (g["match_id"], g["game"])
        g["path"] = os.path.join(REPLAYS, g["gid"] + ".replay26")
        g["holdout"] = H.why(g["match_id"], g["map"], g["team_id"]) or H.why(g["match_id"], g["map"], OUR_ID)
        out.append(g)
    assert len(out) == 105, len(out)
    return out, ops


def load_base():
    """previous batch games: arm 'holdn' (v20, window 20 = the same-seat comparison base), 'base' (v19), 'ring' (v21), 'fold' (v22)."""
    gs, ops = c9.load9()
    return gs
