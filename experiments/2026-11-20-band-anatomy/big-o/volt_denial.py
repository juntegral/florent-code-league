#!/usr/bin/env python3
"""Voltium field and barrier/harvester intrusion per game (games.json). Counts only.
  volt tiles      map tiles with env 4 (voltium ore, tools/replay/schema.md TileRow).
  held_by         at round R, which team's harvester stands on each voltium tile.
  guard           enemy gunner/sentinel placed by round R within Chebyshev 3 of a voltium tile (choice of this script).
  near_volt_half  voltium tiles strictly nearer (Manhattan to core-block centre) our core than theirs.
  intrusion       their barriers / harvesters standing in our half at R."""
import json, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode  # noqa: E402
CK = (100, 200, 300)


def pos(p):
    p = p or {}
    return p.get("x", 0), p.get("y", 0)


def run(path, us):
    rp = decode.read_replay(path); mp = rp["map"]; them = "B" if us == "A" else "A"
    vt = [(x, y) for y, row in enumerate(mp.get("rows", [])) for x, v in enumerate(row.get("tiles", [])) if v == 4]
    cc = {}
    for c in mp.get("cores", []):
        x, y = pos(c.get("position")); cc[decode.team_name(c.get("team", 0))] = (x + 0.5, y + 0.5)
    def our_half(x, y):
        return abs(x - cc[us][0]) + abs(y - cc[us][1]) < abs(x - cc[them][0]) + abs(y - cc[them][1])
    ents = {}; out = dict(volt_tiles=len(vt), volt_tiles_our_half=sum(our_half(*p) for p in vt), at={}, guard_first=None, guards=[])
    vs = set(vt)
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {}); k = decode._kind_of(e)
                if k is None: continue
                i = e.get("id", 0); t = decode.team_name(e.get("team", 0)); x, y = pos(e.get("position"))
                if i not in ents and t == them and k in ("gunner", "sentinel") and vt and min(max(abs(x - a), abs(y - b)) for a, b in vt) <= 3:
                    out["guards"].append([r, k, x, y])
                    if out["guard_first"] is None: out["guard_first"] = r
                ents[i] = dict(team=t, kind=k, x=x, y=y)
            elif "move_builder_bot" in u:
                m = u["move_builder_bot"]; i = m.get("id", 0)
                if i in ents: ents[i]["x"], ents[i]["y"] = pos(m.get("to"))
            elif "remove_entity" in u:
                ents.pop(u["remove_entity"].get("id", 0), None)
        if r in CK:
            hv = {(e["x"], e["y"]): e["team"] for e in ents.values() if e["kind"] == "harvester"}
            out["at"][r] = dict(volt_us=sum(hv.get(p) == us for p in vs), volt_them=sum(hv.get(p) == them for p in vs),
                                them_barriers_our_half=sum(1 for e in ents.values() if e["team"] == them and e["kind"] == "barrier" and our_half(e["x"], e["y"])),
                                them_harv_our_half=sum(1 for e in ents.values() if e["team"] == them and e["kind"] == "harvester" and our_half(e["x"], e["y"])),
                                guards_live=sum(1 for e in ents.values() if e["team"] == them and e["kind"] in ("gunner", "sentinel") and vt and min(max(abs(e["x"] - a), abs(e["y"] - b)) for a, b in vt) <= 3))
    return out


G = json.load(open("games.json")); res = {}
for g in G:
    k = f"{g['match_id'][:8]}_{g['game']}"; a = run(g["replay"], g["seat"]); res[k] = a
    print(f"== {k} {g['map']} {'WIN' if g['we_won'] else 'loss'} volt_tiles {a['volt_tiles']} (our half {a['volt_tiles_our_half']}) guard_first r{a['guard_first']} guards {len(a['guards'])} first3 {a['guards'][:3]}")
    for r, v in a["at"].items(): print(f"   r{r} {v}")
json.dump(res, open("volt_denial.json", "w"), indent=1)
