"""Shared helpers of the arg13 material (docs/selection-argument-13.md 7 as amended by 12, 13, 14): the server games of window v29 = PKG4
(10 dissect tickets, our_version_at_send 29, expect_path docs/selection-argument-13.md, 7 readable maps each = 70 games) and the fresh
scoring sample of 14.4 (the eight v20 dissect tickets listed there, 8 x 7 = 56 games). Seat, seed, replay path, holdout check on BOTH
team ids, forbidden maps (sealed five + verdict maps lofoten, samso, inari) asserted absent BEFORE anything is downloaded or decoded.
Never prints match_info objects (mapSeed is read inside the program only). Scratch: $FLORENT_SCRATCH (must be set); work dir
<scratchpad>/arg13mat."""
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
WORK13 = os.path.join(SCRATCH, "arg13mat")
UP13 = os.path.join(WORK13, "up")
SEEN_FORBID = set(c9.FORBID) | {"lofoten", "samso", "inari"}
PINNED = ("EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus")
OPP = ["EMPEROR", "Pantheon", "Torsko", "Cookie", "Erebus"]
short = lambda t: next(o for o in OPP if t.startswith(o))
# argument 13 14.4: the closed fresh scoring sample (v20 dissect tickets, pinned five, sent 2026-11-27 16:00Z .. before the first PKG4 ticket)
FRESH = {
    "2e768752-d357-49eb-9453-122fc875ef05": "Pantheon", "c3c5a9ab-f9f7-4c8a-9899-e4d253c511d8": "EMPEROR Tung",
    "bb152508-04b7-45f1-89d8-a2b857d967df": "Erebus", "262544b2-b1a0-4129-af9f-3f750696ec06": "Cookie SE",
    "79374a83-082c-4128-b18b-5727e625002f": "Torsko", "4c5a9596-c110-4a37-8059-e44e0b577396": "Pantheon",
    "ea974095-6a4a-4310-b799-9285643e2bb5": "EMPEROR Tung", "72d8c19f-bf39-490d-8cab-7233425fe05e": "Cookie SE"}


def _games(ids, arm, nexp):
    ops = challenge.Ops()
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
        g = dict(g, arm=arm, seed=seeds[(g["match_id"], g["game"])], opp_side="B" if g["seat"] == "A" else "A")
        g["gid"] = "%s_game_%s" % (g["match_id"], g["game"])
        g["path"] = os.path.join(REPLAYS, g["gid"] + ".replay26")
        g["holdout"] = H.why(g["match_id"], g["map"], g["team_id"]) or H.why(g["match_id"], g["map"], OUR_ID)
        out.append(g)
    return out, ops


def load13(which):
    """which = 'v29' (the 70 PKG4 server games) or 'fresh' (the 8 fresh v20 tickets of 14.4; games that finished)."""
    if which == "v29":
        ids = {}
        for l in open("ops/challenges.jsonl"):
            r = json.loads(l)
            if (r.get("expect_path") == "docs/selection-argument-13.md" and r.get("outcome") == "sent" and r.get("purpose") == "dissect"
                    and r.get("our_version_at_send") == 29):
                ids[r["match_id"]] = r["t"]
        assert len(ids) == 10, len(ids)
        out, ops = _games(ids, "pkg4", 70)
        assert len(out) == 70, len(out)
        return out, ops
    ids = dict(FRESH)
    for l in open("ops/challenges.jsonl"):
        r = json.loads(l)
        if r.get("match_id") in ids:
            assert r.get("outcome") == "sent" and r.get("purpose") == "dissect" and r.get("our_version_at_send") == 20, r.get("match_id")
    out, ops = _games(ids, "v20fresh", 56)
    return out, ops
