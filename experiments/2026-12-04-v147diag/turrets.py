"""Our turret lifetimes and shots, and enemy core hp curve (server replay NAME_map_SIDE.r26, SIDE ours).
  python3 -I turrets.py REPLAY"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D
p = sys.argv[1]; us = os.path.basename(p)[:-4].split("_")[-1]; th = "B" if us == "A" else "A"
d = D.decode(p, with_entities=True)
rp = D.read_replay(p)
ecore = [D._pos(c["position"]) for c in rp["map"]["cores"] if D.team_name(c.get("team", 0)) == th][0]
efoot = {(ecore[0] + a, ecore[1] + b) for a in (0, 1) for b in (0, 1)}
shots = {}
for r, t in enumerate(rp["turns"]):
    for u in t.get("updates", []):
        if "fire_turret" in u:
            f = D._pos(u["fire_turret"].get("from")); to = D._pos(u["fire_turret"].get("to"))
            s = shots.setdefault(f, [0, 0, None, None]); s[0] += 1; s[1] += to in efoot
            s[2] = s[2] if s[2] is not None else r; s[3] = r
for L in d["lifetimes"]:
    if L["team"] == us and L["kind"] in ("sentinel", "gunner", "launcher"):
        s = shots.get((L["x"], L["y"]), [0, 0, None, None])
        print("%s (%d,%d) born %d died %s  shots %d at core %d (r%s-%s)" % (L["kind"], L["x"], L["y"], L["born"], L["died"], s[0], s[1], s[2], s[3]))
hp = [(row["r"], row[th]["core_hp"]) for row in d["rounds"]]
print("enemy core hp:", " ".join("r%d:%d" % x for x in hp[::25]))
hp = [(row["r"], row[us]["core_hp"]) for row in d["rounds"]]
print("our core hp:", " ".join("r%d:%d" % x for x in hp[::25] if x[1] < 500))
