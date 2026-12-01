"""Game list of the server v31/v32 study: all finished server games of v31 (5 tickets) and v32 (5 tickets) and, against the same
opponents, v20, v29 (PKG4) and v30 games of the 7 readable maps. Holdout check on both team ids; forbidden maps asserted absent
BEFORE any download. match_info is read inside the program only, never printed. Scratch: $FLORENT_SCRATCH/replays."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "ops")); sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
os.chdir(ROOT)
SCR = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent"
REPLAYS = os.path.join(SCR, "replays")
MAPS = ["senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey"]
FORBID = {"lofoten", "samso", "inari", "sognefjord", "aland", "andoya", "gotland", "varanger"}
import challenge, holdout  # noqa: E402
OUR_ID = json.load(open(os.path.join(ROOT, "ops", "config.json")))["our_team_id"]
ARMS = (20, 29, 30, 31, 32)


def load():
    ops = challenge.Ops()
    ids = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "challenges.jsonl"))]
    for r in ids:   # refresh info of the new tickets (info only; no replay)
        if r.get("our_version_at_send") in (30, 31, 32) and r.get("match_id"):
            p = ops.info_path(r["match_id"])
            if not os.path.isfile(p) or json.load(open(p)).get("match", {}).get("status") != "complete":
                challenge.write_json(p, ops.fc.json(["match", "info", r["match_id"]]))
    gs = ops.games()
    opp = {g["team_id"] for g in gs if g["version"] in (31, 32)}
    H = holdout.Holdout()
    out = []
    for g in gs:
        v = g["version"]
        if v not in ARMS or g["map"] not in MAPS:
            continue
        if v in (20, 29) and g["team_id"] not in opp:
            continue
        assert g["map"] not in FORBID
        seeds = {}
        info = json.load(open(ops.info_path(g["match_id"])))
        sd = {x["gameNumber"]: x.get("mapSeed") for x in info["games"]}
        g = dict(g, seed=sd.get(g["game"]), opp_seat="B" if g["seat"] == "A" else "A")
        g["gid"] = "%s_game_%s" % (g["match_id"], g["game"])
        g["path"] = os.path.join(REPLAYS, g["gid"] + ".replay26")
        g["holdout"] = H.why(g["match_id"], g["map"], g["team_id"]) or H.why(g["match_id"], g["map"], OUR_ID)
        out.append(g)
    return out, ops
