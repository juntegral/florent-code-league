"""Shared helpers of the arg11 material: the 35 server games of window v27 = PKG2 (docs/selection-argument-11.md 9, 14), 5 dissect
tickets (our_version_at_send 27, expect_path docs/selection-argument-11.md) x 7 maps. Seat, seed, replay path, holdout check on BOTH team
ids, forbidden maps asserted absent (sealed five + verdict maps lofoten, samso, inari). Never prints match_info objects (mapSeed is read
inside the program only). Also loads the v20 holdn window (argument 9) for the (ㄱ) frame and the lever narrative.
Scratch: $FLORENT_SCRATCH (must be set)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-material"))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-26-arg9b-material"))
assert os.environ.get("FLORENT_SCRATCH"), "set FLORENT_SCRATCH"
import common9 as c9  # noqa: E402  (chdir ROOT, sys.path ops/tools, FORBID, REPLAYS, FCODE, OUR_ID ...)
from common9 import *  # noqa: F401,F403,E402
import challenge, holdout  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = c9.SCRATCH
WORK27 = os.path.join(SCRATCH, "arg11mat")
UP27 = os.path.join(WORK27, "up")
SEEN_FORBID = set(c9.FORBID) | {"lofoten", "samso", "inari"}


def load27():
    ops = challenge.Ops()
    ids = {}
    for l in open("ops/challenges.jsonl"):
        r = json.loads(l)
        if (r.get("expect_path") == "docs/selection-argument-11.md" and r.get("outcome") == "sent" and r.get("purpose") == "dissect"
                and r.get("our_version_at_send") == 27):
            ids[r["match_id"]] = r["t"]
    assert len(ids) == 5, len(ids)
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
        g = dict(g, arm="pkg2", seed=seeds[(g["match_id"], g["game"])], opp_side="B" if g["seat"] == "A" else "A")
        g["gid"] = "%s_game_%s" % (g["match_id"], g["game"])
        g["path"] = os.path.join(REPLAYS, g["gid"] + ".replay26")
        g["holdout"] = H.why(g["match_id"], g["map"], g["team_id"]) or H.why(g["match_id"], g["map"], OUR_ID)
        out.append(g)
    assert len(out) == 35, len(out)
    return out, ops
