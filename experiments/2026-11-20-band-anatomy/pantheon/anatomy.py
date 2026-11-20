#!/usr/bin/env python3
"""Event-level anatomy of every v4d-vs-Pantheon game in games.json (raw turns via tools/replay/decode.read_replay).
Counts only. Definitions (choices of this script, not rules):
  our half       tile strictly closer (Manhattan, to core-block centre) to our core than to theirs.
  spike reach    Chebyshev <= 1 from a live enemy spike (R-SPK-01: a spike hits its 8 neighbours).
  touching chain enemy spike placed at Chebyshev <= 1 of one of our live conveyors / harvesters / splitters.
  attribution    each negative update_hp goes to the latest fire_turret / builder_attack of the same round that covers
                 the entity's tile (spike: Chebyshev 1 of `from`; gunner/sentinel/launcher: `to` on the entity's tiles;
                 builder attack: target on the entity's tiles). Unattributed -> "unknown".
Writes anatomy.json; prints one block per game."""
import json, os, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode  # noqa: E402

CHAIN = ("conveyor", "harvester", "splitter")
TURRET = ("gunner", "sentinel", "spike", "launcher")


def pos(p):
    p = p or {}
    return p.get("x", 0), p.get("y", 0)


def tiles_of(e):
    if e["kind"] == "core":
        return [(e["x"] + dx, e["y"] + dy) for dx in (0, 1) for dy in (0, 1)]
    return [(e["x"], e["y"])]


def run(path, us):
    rp = decode.read_replay(path)
    mp = rp["map"]
    them = "B" if us == "A" else "A"
    ents = {}
    for c in mp.get("cores", []):
        t = decode.team_name(c.get("team", 0)); x, y = pos(c.get("position"))
        ents[c.get("id", 0)] = dict(team=t, kind="core", x=x, y=y, hp=500)
    cc = {e["team"]: (e["x"] + 0.5, e["y"] + 0.5) for e in ents.values()}

    def our_half(x, y):
        du = abs(x - cc[us][0]) + abs(y - cc[us][1]); dt = abs(x - cc[them][0]) + abs(y - cc[them][1])
        return du < dt

    def cheb(a, b):
        return max(abs(a[0] - b[0]), abs(a[1] - b[1]))

    def live(team, kinds):
        return [(e["x"], e["y"]) for e in ents.values() if e["team"] == team and e["kind"] in kinds]

    out = dict(spikes_them=[], barriers_them_our_half=[], them_builder_in_our_half=None, our_builder_spike_deaths=[],
               our_chain_place=0, our_chain_place_in_reach=0, our_chain_place_in_reach_first=None,
               our_builder_rounds_in_reach=0, our_attacks=0, our_attacks_on_spike=0, our_attacks_on_builder=0,
               our_attacks_other={}, enemy_spikes_killed=0, enemy_spike_kill_by={}, our_turrets=[], our_fire={},
               our_fire_on_spike=0, core_dmg={}, core_first={}, enemy_turrets_our_half={},
               them_attacks_on_us={}, them_attacks_first=None, our_kills_by_src={}, our_chain_lost_by_src={})
    turns = rp.get("turns", [])
    for r, turn in enumerate(turns):
        acts = []   # (kind, team, from, to) in order
        dmg_round = {}  # id -> list of src
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                kind = decode._kind_of(e)
                if kind is None: continue
                x, y = pos(e.get("position")); t = decode.team_name(e.get("team", 0)); i = e.get("id", 0)
                new = i not in ents
                if new and t == them and kind == "spike":
                    ch = live(us, CHAIN)
                    d = min((cheb((x, y), c) for c in ch), default=None)
                    out["spikes_them"].append([r, x, y, our_half(x, y), d])
                if new and t == them and kind == "barrier" and our_half(x, y):
                    out["barriers_them_our_half"].append([r, x, y])
                if new and t == them and kind in TURRET and our_half(x, y):
                    out["enemy_turrets_our_half"][kind] = out["enemy_turrets_our_half"].get(kind, 0) + 1
                if new and t == us and kind in CHAIN:
                    out["our_chain_place"] += 1
                    if any(cheb((x, y), s) <= 1 for s in live(them, ("spike",))):
                        out["our_chain_place_in_reach"] += 1
                        if out["our_chain_place_in_reach_first"] is None: out["our_chain_place_in_reach_first"] = r
                if new and t == us and kind in TURRET:
                    out["our_turrets"].append([r, kind, x, y])
                ents[i] = dict(team=t, kind=kind, x=x, y=y, hp=e.get("hp", 0))
            elif "move_builder_bot" in u:
                m = u["move_builder_bot"]; i = m.get("id", 0)
                if i in ents:
                    ents[i]["x"], ents[i]["y"] = pos(m.get("to"))
                    e = ents[i]
                    if e["team"] == them and out["them_builder_in_our_half"] is None and our_half(e["x"], e["y"]):
                        out["them_builder_in_our_half"] = r
            elif "fire_turret" in u:
                f = u["fire_turret"]; fr = pos(f.get("from")); to = pos(f.get("to"))
                sh = next((e for e in ents.values() if (e["x"], e["y"]) == fr and e["kind"] in TURRET), None)
                tm = sh["team"] if sh else None; k = sh["kind"] if sh else None
                acts.append((k, tm, fr, to))
                if tm == us:
                    out["our_fire"][k] = out["our_fire"].get(k, 0) + 1
                    if k != "spike":
                        tgt = next((e for e in ents.values() if (e["x"], e["y"]) == to and e["team"] == them), None)
                        if tgt and tgt["kind"] == "spike": out["our_fire_on_spike"] += 1
            elif "builder_attack" in u:
                a = u["builder_attack"]; i = a.get("id", 0); to = pos(a.get("target"))
                e = ents.get(i); tm = e["team"] if e else None
                acts.append(("builder", tm, (e["x"], e["y"]) if e else None, to))
                if tm == us:
                    out["our_attacks"] += 1
                    tg = [x for x in ents.values() if x["team"] == them and to in tiles_of(x)]
                    kinds = sorted(set(x["kind"] for x in tg))
                    if "spike" in kinds: out["our_attacks_on_spike"] += 1
                    elif "builder_bot" in kinds: out["our_attacks_on_builder"] += 1
                    else:
                        key = ",".join(kinds) or "none"
                        out["our_attacks_other"][key] = out["our_attacks_other"].get(key, 0) + 1
                elif tm == them:
                    tg = [x for x in ents.values() if x["team"] == us and to in tiles_of(x)]
                    key = ",".join(sorted(set(x["kind"] for x in tg))) or "none"
                    out["them_attacks_on_us"][key] = out["them_attacks_on_us"].get(key, 0) + 1
                    if out["them_attacks_first"] is None and tg: out["them_attacks_first"] = r
            elif "update_hp" in u:
                h = u["update_hp"]; i = h.get("id", 0); d = h.get("delta", 0)
                e = ents.get(i)
                if not e: continue
                e["hp"] += d
                if d < 0:
                    tl = tiles_of(e); src = "unknown"
                    for (k, tm, fr, to) in reversed(acts):
                        if tm is None or tm == e["team"]: continue
                        if k == "spike" and fr and any(cheb(fr, t) <= 1 for t in tl): src = "spike"; break
                        if k in ("gunner", "sentinel", "launcher") and to in tl: src = k; break
                        if k == "builder" and to in tl: src = "builder"; break
                    dmg_round.setdefault(i, []).append(src)
                    if e["team"] == us and e["kind"] == "core":
                        out["core_dmg"][src] = out["core_dmg"].get(src, 0) - d
                        out["core_first"].setdefault(src, r)
            elif "remove_entity" in u:
                i = u["remove_entity"].get("id", 0); e = ents.pop(i, None)
                if not e: continue
                if e["hp"] <= 0:
                    src = (dmg_round.get(i) or ["none"])[-1]
                    if e["team"] == us:
                        key = e["kind"]
                        out["our_kills_by_src"].setdefault(key, {})
                        out["our_kills_by_src"][key][src] = out["our_kills_by_src"][key].get(src, 0) + 1
                        if key == "builder_bot" and src == "spike": out["our_builder_spike_deaths"].append(r)
                    elif e["kind"] == "spike":
                        out["enemy_spikes_killed"] += 1
                        out["enemy_spike_kill_by"][src] = out["enemy_spike_kill_by"].get(src, 0) + 1
        # builder-rounds in enemy spike reach (end of round)
        sp = live(them, ("spike",))
        if sp:
            for e in ents.values():
                if e["team"] == us and e["kind"] == "builder_bot" and any(cheb((e["x"], e["y"]), s) <= 1 for s in sp):
                    out["our_builder_rounds_in_reach"] += 1
    out["turns"] = len(turns)
    return out


G = json.load(open("games.json"))
res = {}
for g in G:
    k = f"{g['match_id'][:8]}_{g['game']}"
    a = run(g["replay"], g["seat"])
    res[k] = a
    s = a["spikes_them"]
    oh = [x for x in s if x[3]]
    touch = [x for x in s if x[4] is not None and x[4] <= 1]
    print(f"== {k} {g['map']} {'WIN' if g['we_won'] else 'loss'} r{a['turns']}")
    print(f"  them spikes placed {len(s)}, in our half {len(oh)} (first r{oh[0][0] if oh else None}), touching our chain at placement {len(touch)} (first r{touch[0][0] if touch else None})")
    print(f"  first 6 them spikes [r,x,y,our_half,cheb_to_our_chain]: {s[:6]}")
    print(f"  them builder first in our half r{a['them_builder_in_our_half']}; them barriers in our half {len(a['barriers_them_our_half'])} first {a['barriers_them_our_half'][:1]}; them turrets in our half {a['enemy_turrets_our_half']}")
    print(f"  them builder attacks on our tiles {a['them_attacks_on_us']} first r{a['them_attacks_first']}")
    print(f"  our chain placements {a['our_chain_place']}, of which in enemy spike reach {a['our_chain_place_in_reach']} (first r{a['our_chain_place_in_reach_first']})")
    print(f"  our builder-rounds in enemy spike reach {a['our_builder_rounds_in_reach']}; our builder deaths by spike {len(a['our_builder_spike_deaths'])} first {a['our_builder_spike_deaths'][:5]}")
    print(f"  our kills by source {a['our_kills_by_src']}")
    print(f"  our builder attacks {a['our_attacks']}: on spike {a['our_attacks_on_spike']}, on builder {a['our_attacks_on_builder']}, other {a['our_attacks_other']}")
    print(f"  enemy spikes killed {a['enemy_spikes_killed']} by {a['enemy_spike_kill_by']}; our turrets placed {len(a['our_turrets'])} first {a['our_turrets'][:4]}; our fire {a['our_fire']} on enemy spikes {a['our_fire_on_spike']}")
    print(f"  our core damage by source {a['core_dmg']} first {a['core_first']}")
json.dump(res, open("anatomy.json", "w"), indent=1)
