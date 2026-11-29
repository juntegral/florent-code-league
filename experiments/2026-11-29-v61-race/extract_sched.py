#!/usr/bin/env python3
"""Extract one team's whole observed build order from a replay (v61 race schedules, docs/build-v61-race-2026-11-29.md).
Generalises experiments/2026-11-20-v4b-local/extract.py: every map, every build kind, the core's spawns.
Ops per builder (engine coordinates): ("m", r, x, y) step onto (x, y); ("b", r, kind, x, y, dir) build; ("d", r, x, y) destroy.
  python3 -I extract_sched.py REPLAY TEAM OUT.json"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

f, team, outp = sys.argv[1:4]
out = decode.decode(f, with_entities=True)
ev = out["events"]
life = {lf["id"]: lf for lf in out["lifetimes"]}
core = [lf for lf in out["lifetimes"] if lf["team"] == team and lf["kind"] == "core"][0]
bots = sorted([lf for lf in out["lifetimes"] if lf["team"] == team and lf["kind"] == "builder_bot"],
              key=lambda l: (l["born"], l["id"]))
bid_index = {b["id"]: k for k, b in enumerate(bots)}
sched = {k: [] for k in range(len(bots))}
spawns = [(b["born"], b["x"], b["y"]) for b in bots]
deaths = [b["died"] for b in bots]
for k, b in enumerate(bots):
    for r, x, y in b.get("path", []):
        sched[k].append((r, "m", x, y))
placed = {}
for e in ev:
    if e[1] == "place" and e[3] == team and e[4] not in ("builder_bot", "core"):
        placed.setdefault((e[0], e[5], e[6]), []).append(e)
other = {}
for e in ev:
    if len(e) > 3 and e[3] == team and e[1] in ("attack", "heal", "fire"):
        other[e[1]] = other.get(e[1], 0) + 1
    if e[1] == "build_action" and e[3] == team:
        r, bid, tx, ty = e[0], e[2], e[6], e[7]
        pl = placed.get((r, tx, ty))
        kind = pl[0][4] if pl else "?"
        d = None
        if pl:
            lf = life.get(pl[0][2])
            d = lf.get("dir") if lf else None
        if bid in bid_index:
            sched[bid_index[bid]].append((r, "b", kind, tx, ty, d))
dmg = set((e[0], e[2]) for e in ev if e[1] == "damage")
for e in ev:
    if e[1] == "remove" and e[3] == team and e[4] not in ("builder_bot", "core") and (e[0], e[2]) not in dmg:
        r, x, y = e[0], e[5], e[6]
        who = None
        # a builder that builds on the tile in the same round destroyed it (a pulse): the destroy must come in its own
        # turn, before its build (a neighbour later in the turn order would leave the tile taken at the build)
        for k in sched:
            if any(a[1] == "b" and a[0] == r and (a[3], a[4]) == (x, y) for a in sched[k]):
                who = k
        for k, b in enumerate(bots):
            if who is not None:
                break
            if b["born"] is None or b["born"] > r or (b["died"] is not None and b["died"] < r):
                continue
            pos = (b["x"], b["y"])
            for pr, px, py in b.get("path", []):
                if pr <= r:
                    pos = (px, py)
            if abs(pos[0] - x) + abs(pos[1] - y) <= 1:
                who = k
        if who is None:
            other["destroy_unattributed"] = other.get("destroy_unattributed", 0) + 1
            continue
        sched[who].append((r, "d", x, y))
for k in sched:
    sched[k].sort(key=lambda a: (a[0], {"d": 0, "b": 1, "m": 2}[a[1]]))
kinds = {}
for k in sched:
    for a in sched[k]:
        if a[1] == "b":
            kinds[a[2]] = kinds.get(a[2], 0) + 1
last = out["rounds"][-1][team]
res = {"replay": f.split("/")[-1], "team": team, "core": [core["x"], core["y"]], "W": out.get("width"), "H": out.get("height"),
       "spawns": spawns, "deaths": deaths, "sched": sched, "kinds": kinds, "other": other,
       "final": {"collected": last["titanium_collected"], "titanium": last["titanium"]},
       "curve": {r: out["rounds"][r][team]["titanium_collected"] for r in (50, 100, 200, 500) if r < len(out["rounds"])}}
json.dump(res, open(outp, "w"))
print(os.path.basename(f), team, "core", res["core"], "WxH", res["W"], res["H"], "builders", len(bots), "spawns", spawns,
      "deaths", deaths, "kinds", kinds, "other", other, "final", res["final"], "curve", res["curve"])
