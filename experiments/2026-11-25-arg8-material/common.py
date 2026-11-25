"""Shared helpers for arg8 material: the 175 server games with arm label, seat, seed, replay path, holdout check.
Standard library + repo tools. Never prints match_info objects."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "ops"))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
os.chdir(ROOT)
import challenge  # noqa: E402
import holdout  # noqa: E402

FORBID = {"lofoten", "samso", "inari", "sognefjord", "aland", "andoya", "gotland", "varanger"}
MAPS = ["senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey"]
SCR = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent"
REPLAYS = os.path.join(SCR, "replays")
WORK = os.path.join(os.path.dirname(SCR), "arg8work")
UP = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/up15"
UPDIR = {"hold": "ship3d_hold", "ring": "ship3d_ring", "risk": "ship3d_risk", "base1": "ship3d", "base5": "ship3d"}
FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
OUR_ID = json.load(open(os.path.join(ROOT, "ops", "config.json")))["our_team_id"]


def load():
    ops = challenge.Ops()
    ids, order = set(), {}
    for l in open("ops/challenges.jsonl"):
        r = json.loads(l)
        if r.get("expect_path") == "docs/selection-argument-8.md" and r.get("outcome") == "sent" and r.get("our_version_at_send") in (15, 16, 17, 18):
            ids.add(r["match_id"]); order[r["match_id"]] = r["t"]
    gs = [g for g in ops.games() if g["match_id"] in ids]
    v15 = sorted([m for m in ids if any(g["match_id"] == m and g["version"] == 15 for g in gs)], key=lambda m: order[m])
    first5 = set(v15[:5])
    seeds = {}
    for m in ids:
        info = json.load(open(ops.info_path(m)))
        for g in info["games"]:
            seeds[(m, g["gameNumber"])] = g["mapSeed"]
    H = holdout.Holdout()
    out = []
    for g in gs:
        assert g["map"] not in FORBID, g["map"]
        arm = ("base1" if g["match_id"] in first5 else "base5") if g["version"] == 15 else {16: "hold", 17: "ring", 18: "risk"}[g["version"]]
        g = dict(g, arm=arm, seed=seeds[(g["match_id"], g["game"])], opp_side="B" if g["seat"] == "A" else "A")
        g["gid"] = "%s_game_%s" % (g["match_id"], g["game"])
        g["path"] = os.path.join(REPLAYS, g["gid"] + ".replay26")
        g["holdout"] = H.why(g["match_id"], g["map"], g["team_id"]) or H.why(g["match_id"], g["map"], OUR_ID)
        out.append(g)
    return out, ops


def cell(g):
    return (g["team"], g["map"])
