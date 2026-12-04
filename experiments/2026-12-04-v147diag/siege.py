"""Per-round siege trace: our shots at the enemy core / other targets, our ammo and Voltium, enemy core hp, and enemy
builder heals on their core.  python3 -I siege.py REPLAY R0 R1 [STEP]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D
p = sys.argv[1]; us = os.path.basename(p)[:-4].split("_")[-1]; th = "B" if us == "A" else "A"
r0, r1 = int(sys.argv[2]), int(sys.argv[3]); st = int(sys.argv[4]) if len(sys.argv) > 4 else 1
d = D.decode(p); rp = D.read_replay(p)
ec = [D._pos(c["position"]) for c in rp["map"]["cores"] if D.team_name(c.get("team", 0)) == th][0]
ef = {(ec[0] + a, ec[1] + b) for a in (0, 1) for b in (0, 1)}
own = {}
for e in d["events"]:
    pass
tiles = {}  # tile -> team of turret (latest)
acc = [0, 0, 0]
for r, t in enumerate(rp["turns"]):
    for u in t.get("updates", []):
        if "place_entity" in u:
            e = u["place_entity"]["entity"]; k = D._kind_of(e)
            if k in ("sentinel", "gunner", "launcher", "spike"):
                tiles[D._pos(e.get("position"))] = D.team_name(e.get("team", 0))
        elif "fire_turret" in u:
            f = D._pos(u["fire_turret"].get("from")); to = D._pos(u["fire_turret"].get("to"))
            if tiles.get(f) == us:
                if to in ef: acc[0] += 1
                else: acc[1] += 1
    if r0 <= r <= r1 and (r - r0) % st == st - 1:
        x = d["rounds"][r]
        print("r%d core-shots %d other %d | our ammo %d V %d Ti %d | enemy core %d ammo %d" % (r, acc[0], acc[1], x[us]["ammo"], x[us]["voltium"], x[us]["titanium"], x[th]["core_hp"], x[th]["ammo"]))
        acc = [0, 0, 0]
