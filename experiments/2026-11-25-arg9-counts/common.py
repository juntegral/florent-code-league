"""Shared loader for the arg9 counts: server games of our versions 12-18 with a replay in scratch, minus held-out
(tools/replay/holdout.py, both team ids) and minus the eight forbidden maps (filtered by map name BEFORE any decode).
Standard library + repo tools. Never prints match_info contents (only single fields are read in code)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-25-arg8-cf"))
import holdout  # noqa: E402

FORBID = {"lofoten", "samso", "inari", "sognefjord", "aland", "andoya", "gotland", "varanger"}
VERSIONS = (12, 13, 14, 15, 16, 17, 18)
SCR = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent"
REPLAYS = os.path.join(SCR, "replays")
OUR_ID = json.load(open(os.path.join(ROOT, "ops", "config.json")))["our_team_id"]


def ladder_ranks():
    """team_id -> rank from the latest ladder snapshot (snapshot time, not game time)."""
    fs = sorted(f for f in os.listdir(os.path.join(ROOT, "loop", "ladder")) if f.endswith("-ladder.json"))
    d = json.load(open(os.path.join(ROOT, "loop", "ladder", fs[-1])))
    return {t["team_id"]: t["rank"] for t in d["teams"]}, fs[-1]


def band(rank):
    if rank is None:
        return "unranked"
    return "r1-8" if rank <= 8 else ("r9-25" if rank <= 25 else "r26+")


def load():
    H = holdout.Holdout()
    ranks, _ = ladder_ranks()
    out, drop = [], {"forbidden_map": 0, "holdout": 0, "no_replay": 0}
    for l in open(os.path.join(ROOT, "ops", "results.jsonl")):
        r = json.loads(l)
        if r["our_version"] not in VERSIONS:
            continue
        opp = r["opponent"]["team_id"]
        for g in r["games"]:
            if g["map"] in FORBID:           # filter by map name first
                drop["forbidden_map"] += 1
                continue
            if H.why(r["match_id"], g["map"], opp) or H.why(r["match_id"], g["map"], OUR_ID):
                drop["holdout"] += 1
                continue
            p = os.path.join(REPLAYS, "%s_game_%d.replay26" % (r["match_id"], g["n"]))
            if not os.path.exists(p):
                drop["no_replay"] += 1
                continue
            out.append({"gid": "%s_%d" % (r["match_id"], g["n"]), "path": p, "match_id": r["match_id"], "n": g["n"],
                        "version": r["our_version"], "kind": r["kind"], "map": g["map"], "seat": g["our_side"],
                        "opp": r["opponent"]["team_name"], "opp_id": opp, "opp_rank": ranks.get(opp),
                        "band": band(ranks.get(opp)), "rounds": g["rounds"], "we_won": g["we_won"],
                        "win_condition": g["win_condition"]})
    return out, drop
