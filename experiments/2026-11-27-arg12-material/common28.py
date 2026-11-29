"""Shared helpers of the arg12 material: the server games of window v28 = PKG3 (docs/selection-argument-12.md 7, 12-14): the 10
dissect tickets (our_version_at_send 28, expect_path docs/selection-argument-12.md) x 7 readable maps = 70 games. Seat, seed, replay
path, holdout check on BOTH team ids, forbidden maps asserted absent (sealed five + verdict maps lofoten, samso, inari). Never prints
match_info objects (mapSeed is read inside the program only). Also loads the v20 holdn window (argument 9) for the (ㄱ) frame and the
lever narrative. Scratch: $FLORENT_SCRATCH (must be set)."""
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
WORK28 = os.path.join(SCRATCH, "arg12mat")
UP28 = os.path.join(WORK28, "up")
SEEN_FORBID = set(c9.FORBID) | {"lofoten", "samso", "inari"}
PINNED = ("EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus")
OTHERS = ("Merch Trader", "TF", "O(1)", "The Flotte Experience", "AlphaDuck")
TEN = PINNED + OTHERS


def load28():
    ops = challenge.Ops()
    ids = {}
    for l in open("ops/challenges.jsonl"):
        r = json.loads(l)
        if (r.get("expect_path") == "docs/selection-argument-12.md" and r.get("outcome") == "sent" and r.get("purpose") == "dissect"
                and r.get("our_version_at_send") == 28):
            ids[r["match_id"]] = r["t"]
    assert len(ids) == 10, len(ids)
    for m in ids:      # info only (no replay is fetched or decoded here)
        if not os.path.isfile(ops.info_path(m)):
            challenge.write_json(ops.info_path(m), ops.fc.json(["match", "info", m]))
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
        g = dict(g, arm="pkg3", seed=seeds[(g["match_id"], g["game"])], opp_side="B" if g["seat"] == "A" else "A")
        g["gid"] = "%s_game_%s" % (g["match_id"], g["game"])
        g["path"] = os.path.join(REPLAYS, g["gid"] + ".replay26")
        g["holdout"] = H.why(g["match_id"], g["map"], g["team_id"]) or H.why(g["match_id"], g["map"], OUR_ID)
        out.append(g)
    assert len(out) == 70, len(out)
    return out, ops
