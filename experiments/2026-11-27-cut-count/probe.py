"""probe: look at spike fire events and damage events in one sample game (assert map/holdout first)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
MAT = os.path.join(HERE, "..", "2026-11-27-arg11-material")
sys.path.insert(0, MAT)
import common27 as common
sys.path.insert(0, os.path.join(common.ROOT, "tools", "replay"))
import graphfeat as GF, decode
gs, _ = common.load27()
for g in gs:
    if g["map"] in common.SEEN_FORBID or g["holdout"] or g["map"] == "oresund":
        continue
    GF.refuse_holdout(g["path"], g["map"], g["team_id"])
    D = decode.decode(g["path"], True)
    sp = [e for e in D["events"] if e[1] == "fire" and e[3] == "spike"][:4]
    print(g["gid"], g["map"], sp)
    if sp:
        print([(l["x"], l["y"], l["team"], l["born"], l["died"]) for l in D["lifetimes"] if l["kind"] == "spike"][:6])
        print([e for e in D["events"] if e[1] == "damage" and e[0] == sp[0][0]][:8])
        break
