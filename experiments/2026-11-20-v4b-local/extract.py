"""Extract one team's per-builder action schedule from an oresund replay.
usage: extract.py REPLAY TEAM OUT.json"""
import json, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode
f, team, outp = sys.argv[1:4]
out = decode.decode(f, with_entities=True)
ev = out["events"]
life = {lf["id"]: lf for lf in out["lifetimes"]}
bots = sorted([lf for lf in out["lifetimes"] if lf["team"] == team and lf["kind"] == "builder_bot"], key=lambda l: (l["born"], l["id"]))
bid_index = {b["id"]: k for k, b in enumerate(bots)}
sched = {k: [] for k in range(len(bots))}
spawns = [(b["born"], b["x"], b["y"]) for b in bots]
deaths = [b["died"] for b in bots]
# moves
for k, b in enumerate(bots):
    for r, x, y in b.get("path", []):
        sched[k].append((r, "m", x, y))
# builds: build_action events (r, 'build_action', id, team, bx, by, tx, ty); the placed entity at (tx,ty) that round
placed = {}
for e in ev:
    if e[1] == "place" and e[3] == team and e[4] not in ("builder_bot", "core"):
        placed.setdefault((e[0], e[5], e[6]), []).append(e)
for e in ev:
    if e[1] == "build_action" and e[3] == team:
        r, bid, tx, ty = e[0], e[2], e[6], e[7]
        pl = placed.get((r, tx, ty))
        kind = pl[0][4] if pl else "?"
        d = None
        if pl:
            lf = life.get(pl[0][2])
            d = lf.get("dir") if lf else None
        sched[bid_index[bid]].append((r, "b", kind, tx, ty, d))
# removals of own buildings not caused by damage in that round (destroys)
dmg = set((e[0], e[2]) for e in ev if e[1] == "damage")
for e in ev:
    if e[1] == "remove" and e[3] == team and e[4] not in ("builder_bot", "core") and (e[0], e[2]) not in dmg:
        # attribute to the nearest own builder adjacent at that round (destroys are orthogonally adjacent)
        r, x, y = e[0], e[5], e[6]
        who = None
        for k, b in enumerate(bots):
            if b["born"] is None or b["born"] > r or (b["died"] is not None and b["died"] < r):
                continue
            pos = (b["x"], b["y"])
            for pr, px, py in b.get("path", []):
                if pr <= r:
                    pos = (px, py)
            if abs(pos[0] - x) + abs(pos[1] - y) == 1:
                who = k
        sched[who if who is not None else -1 if -1 in sched else 0].append((r, "d", x, y))
for k in sched:
    sched[k].sort(key=lambda a: (a[0], {"d": 0, "b": 1, "m": 2}[a[1]]))
res = {"replay": f.split("/")[-1], "team": team, "spawns": spawns, "deaths": deaths, "sched": sched,
       "final": {t: {"collected": out["rounds"][-1][t]["titanium_collected"], "titanium": out["rounds"][-1][t]["titanium"],
                     "harvesters": out["rounds"][-1][t]["kinds"].get("harvester")} for t in "AB"},
       "collected_curve": [out["rounds"][r][team]["titanium_collected"] for r in range(len(out["rounds"]))]}
json.dump(res, open(outp, "w"))
print("builders", len(bots), "spawns", spawns, "deaths", deaths, "actions", {k: len(v) for k, v in sched.items()})
for k in sched:
    print(k, [a for a in sched[k] if a[1] != "m"][:14])
