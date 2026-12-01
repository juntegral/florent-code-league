import json, os, sys
sys.path.insert(0, "/home/user/florent-code-league/experiments/2026-11-29-server-v31v32")
import common
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode, graphfeat as G
H = common.holdout.Holdout()
L = json.load(open("/home/user/florent-code-league/experiments/2026-11-29-v35-losses/losses.json"))
rows = {json.loads(l)["gid"]: json.loads(l) for l in open(os.path.join(common.ROOT, "ops", "scoreboard_rows.jsonl"))}
for g in L:
    if g["map"] != sys.argv[1]: continue
    r = rows[g["gid"]]; assert r["map"] not in common.FORBID and not H.why(r["match_id"], r["map"], common.OUR_ID)
    D = decode.decode(os.path.join(common.REPLAYS, g["gid"] + ".replay26"), True); S = r["seat"]
    h = D["header"]; rows_ = h["rows"]
    core = [l for l in D["lifetimes"] if l["kind"] == "core"]
    vt = [(x, y) for y, row in enumerate(rows_) for x, c in enumerate(row) if c == G.ORE_V]
    print(g["opp"], "seat", S, "W,H", h["width"], h["height"], "cores", [(c["team"], c["x"], c["y"]) for c in core], "volt?", vt[:12])
    for l in D["lifetimes"]:
        if l["kind"] in ("harvester",) and (l["x"], l["y"]) in vt or (l["kind"] in ("sentinel","gunner","spike","launcher") and l["team"] != S and l["born"] < 60):
            print("   ", l["team"], l["kind"], (l["x"], l["y"]), l["born"], l.get("died"))
