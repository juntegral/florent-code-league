"""At the any_cut_spike round of each SS loss: are the top-3 cut tiles decided by a weight tie (3rd == 4th weight)?
And would top3 fire with a tie-aware rule (any spike-covered cut tile with weight >= 3rd weight)?"""
import json, os, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import graphfeat as G
H = "/home/user/florent-code-league/experiments/2026-11-20-graph-features"
gs = json.load(open(os.path.join(H, "games.json")))["games"]
n = tie = fire = fire_tie = 0
for g in gs:
    if g["ss_round"] is None: continue
    pg = json.load(open(os.path.join(H, "per_game", g["key"] + ".json")))
    a = pg["firsts"].get("any_cut_spike")
    if not a: continue
    R = a["round"]
    for st in G.iter_states(g["path"]):
        if st.r == R: break
    f = G.features(st, g["team"], top=10**6)
    cuts = f["cuts"]["top"]; cov = G.threat_cover(st, G.other(g["team"]))
    n += 1
    t = len(cuts) > 3 and cuts[2]["weight"] == cuts[3]["weight"]
    tie += t
    top3 = f["threat"]["top3_cut_under_spike"] > 0
    fire += top3
    w3 = cuts[min(2, len(cuts) - 1)]["weight"]
    tw = any(c["weight"] >= w3 and "spike" in cov.get((c["x"], c["y"]), ()) for c in cuts)
    fire_tie += tw
print("SS games at any_cut_spike round:", n, " 3rd==4th weight tie:", tie, " top3 fires:", fire, " tie-aware top3 fires:", fire_tie)
