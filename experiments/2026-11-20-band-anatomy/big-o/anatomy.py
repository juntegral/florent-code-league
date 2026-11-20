#!/usr/bin/env python3
"""Event-level anatomy of every v4d-vs-Big O game in games.json (raw turns via tools/replay/decode.read_replay).
Counts only. Definitions (choices of this script, not rules):
  our half       tile strictly closer (Manhattan, to core-block centre) to our core than to theirs.
  dcore          Chebyshev distance from a tile to our 2x2 core block (0 = on it).
  attribution    each negative update_hp goes to the latest fire_turret / builder_attack of the same round from the other team
                 that covers the entity's tile (spike: Chebyshev 1 of `from`; gunner/sentinel/launcher: `to` on the entity's
                 tiles; builder attack: target on the entity's tiles). Unattributed -> "unknown".
  stock          our/their titanium, voltium, ammo from update_players at checkpoints.
Writes anatomy.json; prints one block per game."""
import json, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode  # noqa: E402

CHAIN = ("conveyor", "harvester", "splitter")
TURRET = ("gunner", "sentinel", "spike", "launcher")
CK = (50, 100, 150, 200, 300, 400, 500)


def pos(p):
    p = p or {}
    return p.get("x", 0), p.get("y", 0)


def tiles_of(e):
    if e["kind"] == "core":
        return [(e["x"] + dx, e["y"] + dy) for dx in (0, 1) for dy in (0, 1)]
    return [(e["x"], e["y"])]


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def run(path, us):
    rp = decode.read_replay(path)
    mp = rp["map"]
    them = "B" if us == "A" else "A"
    key = {"A": "a", "B": "b"}
    ents = {}
    for c in mp.get("cores", []):
        t = decode.team_name(c.get("team", 0)); x, y = pos(c.get("position"))
        ents[c.get("id", 0)] = dict(team=t, kind="core", x=x, y=y, hp=500)
    cores = {e["team"]: e for e in ents.values()}
    cc = {t: (e["x"] + 0.5, e["y"] + 0.5) for t, e in cores.items()}
    ourcore = tiles_of(cores[us]); theircore = tiles_of(cores[them])

    def our_half(x, y):
        du = abs(x - cc[us][0]) + abs(y - cc[us][1]); dt = abs(x - cc[them][0]) + abs(y - cc[them][1])
        return du < dt

    def dcore(p, ct=None):
        return min(cheb(p, t) for t in (ct or ourcore))

    def live(team, kinds):
        return [e for e in ents.values() if e["team"] == team and e["kind"] in kinds]

    out = dict(them_turrets=[], our_turrets=[], them_builder_in_our_half=None, them_builder_near_core=None,
               them_attacks=[], them_fire_on_us={}, them_fire_first=None, our_kills_by_src={}, our_kill_rounds={},
               core_dmg={}, core_first={}, core_hp={}, stock={}, live={}, our_heal_core=0, our_attacks={},
               our_fire={}, them_kills_by_src={}, them_harv_our_half=[], our_builders_placed=0,
               our_builder_deaths=[], turret_fire_targets_first={}, our_turrets_home=[], harv_place=[], harv_lost=[],
               them_builders_near_core_rounds=0, vcol_series={})
    turns = rp.get("turns", [])
    for r, turn in enumerate(turns):
        acts = []
        dmg_round = {}
        # pre-pass: every attack of this round (the hp update can come before the attack line in the same round)
        pre = []
        for u in turn.get("updates", []):
            if "fire_turret" in u:
                f = u["fire_turret"]; fr = pos(f.get("from")); to = pos(f.get("to"))
                sh = next((e for e in ents.values() if (e["x"], e["y"]) == fr and e["kind"] in TURRET), None)
                pre.append((sh["kind"] if sh else None, sh["team"] if sh else None, fr, to))
            elif "builder_attack" in u:
                a = u["builder_attack"]; e = ents.get(a.get("id", 0))
                pre.append(("builder", e["team"] if e else None, (e["x"], e["y"]) if e else None, pos(a.get("target"))))
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                kind = decode._kind_of(e)
                if kind is None: continue
                x, y = pos(e.get("position")); t = decode.team_name(e.get("team", 0)); i = e.get("id", 0)
                new = i not in ents
                if new and t == them and kind in TURRET:
                    dch = min((cheb((x, y), (c["x"], c["y"])) for c in live(us, CHAIN)), default=None)
                    out["them_turrets"].append([r, kind, x, y, our_half(x, y), dcore((x, y)), dch])
                if new and t == us and kind in TURRET:
                    out["our_turrets"].append([r, kind, x, y, dcore((x, y), theircore)])
                if new and t == them and kind == "harvester" and our_half(x, y):
                    out["them_harv_our_half"].append([r, x, y])
                if new and t == us and kind == "builder_bot":
                    out["our_builders_placed"] += 1
                rt = (e.get("harvester") or {}).get("resource_type", 0) if kind == "harvester" else 0
                if new and t == us and kind in TURRET:
                    out["our_turrets_home"].append([r, kind, x, y, dcore((x, y))])
                if new and kind == "harvester":
                    out["harv_place"].append([r, "us" if t == us else "them", "volt" if rt == 4 else "ti", x, y, our_half(x, y)])
                ents[i] = dict(team=t, kind=kind, x=x, y=y, hp=e.get("hp", 0), rt=rt)
            elif "move_builder_bot" in u:
                m = u["move_builder_bot"]; i = m.get("id", 0)
                if i in ents:
                    ents[i]["x"], ents[i]["y"] = pos(m.get("to"))
                    e = ents[i]
                    if e["team"] == them:
                        if out["them_builder_in_our_half"] is None and our_half(e["x"], e["y"]):
                            out["them_builder_in_our_half"] = r
                        if out["them_builder_near_core"] is None and dcore((e["x"], e["y"])) <= 3:
                            out["them_builder_near_core"] = r
            elif "fire_turret" in u:
                f = u["fire_turret"]; fr = pos(f.get("from")); to = pos(f.get("to"))
                sh = next((e for e in ents.values() if (e["x"], e["y"]) == fr and e["kind"] in TURRET), None)
                tm = sh["team"] if sh else None; k = sh["kind"] if sh else None
                acts.append((k, tm, fr, to))
                if tm == us:
                    out["our_fire"][k] = out["our_fire"].get(k, 0) + 1
                elif tm == them:
                    tg = [x for x in ents.values() if x["team"] == us and to in tiles_of(x)]
                    kk = ",".join(sorted(set(x["kind"] for x in tg))) or "none"
                    out["them_fire_on_us"].setdefault(k, {})
                    out["them_fire_on_us"][k][kk] = out["them_fire_on_us"][k].get(kk, 0) + 1
                    if tg and out["them_fire_first"] is None: out["them_fire_first"] = r
                    out["turret_fire_targets_first"].setdefault(kk, r)
            elif "builder_attack" in u:
                a = u["builder_attack"]; i = a.get("id", 0); to = pos(a.get("target"))
                e = ents.get(i); tm = e["team"] if e else None
                acts.append(("builder", tm, (e["x"], e["y"]) if e else None, to))
                if tm == us:
                    tg = [x for x in ents.values() if x["team"] == them and to in tiles_of(x)]
                    kk = ",".join(sorted(set(x["kind"] for x in tg))) or "none"
                    out["our_attacks"][kk] = out["our_attacks"].get(kk, 0) + 1
                elif tm == them:
                    tg = [x for x in ents.values() if x["team"] == us and to in tiles_of(x)]
                    kk = ",".join(sorted(set(x["kind"] for x in tg))) or "none"
                    out["them_attacks"].append([r, kk, to[0], to[1]])
            elif "builder_heal" in u:
                a = u["builder_heal"]; i = a.get("id", 0); to = pos(a.get("target"))
                e = ents.get(i)
                if e and e["team"] == us and to in ourcore: out["our_heal_core"] += 1
            elif "update_hp" in u:
                h = u["update_hp"]; i = h.get("id", 0); d = h.get("delta", 0)
                e = ents.get(i)
                if not e: continue
                e["hp"] += d
                if d < 0:
                    tl = tiles_of(e); src = "unknown"
                    for (k, tm, fr, to) in list(reversed(acts)) + pre:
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
                    tgt = out["our_kills_by_src"] if e["team"] == us else out["them_kills_by_src"]
                    tgt.setdefault(e["kind"], {})
                    tgt[e["kind"]][src] = tgt[e["kind"]].get(src, 0) + 1
                    if e["kind"] == "harvester":
                        out["harv_lost"].append([r, "us" if e["team"] == us else "them", "volt" if e.get("rt") == 4 else "ti", src, e["x"], e["y"]])
                    if e["team"] == us:
                        out["our_kill_rounds"].setdefault(e["kind"], []).append(r)
                        if e["kind"] == "builder_bot":
                            out["our_builder_deaths"].append([r, src, e["x"], e["y"], our_half(e["x"], e["y"]), dcore((e["x"], e["y"]))])
            elif "update_players" in u:
                pl = u["update_players"].get("players", {})
                for side, nm in ((us, "us"), (them, "them")):
                    p = pl.get(key[side])
                    if p:
                        out.setdefault("_cur", {})[nm] = (p.get("titanium", 0), p.get("voltium", 0), p.get("ammo", 0),
                                                          p.get("voltium_collected", 0))
        if any(e["team"] == them and e["kind"] == "builder_bot" and dcore((e["x"], e["y"])) <= 1 for e in ents.values()):
            out["them_builders_near_core_rounds"] += 1
        if "_cur" in out and "us" in out["_cur"]:
            out["vcol_series"][r] = out["_cur"]["us"][3]
        if r in CK or r == len(turns) - 1:
            out["stock"][r] = dict(out.get("_cur", {}))
            out["core_hp"][r] = cores[us]["hp"] if cores[us]["hp"] is not None else None
            lv = {}
            for side, nm in ((us, "us"), (them, "them")):
                for k in ("harvester", "builder_bot", "gunner", "sentinel", "spike"):
                    lv[f"{nm}_{k}"] = sum(1 for e in ents.values() if e["team"] == side and e["kind"] == k)
            lv["them_turrets_our_half"] = sum(1 for e in ents.values() if e["team"] == them and e["kind"] in TURRET and our_half(e["x"], e["y"]))
            lv["them_builders_our_half"] = sum(1 for e in ents.values() if e["team"] == them and e["kind"] == "builder_bot" and our_half(e["x"], e["y"]))
            out["live"][r] = lv
    out.pop("_cur", None)
    out["turns"] = len(turns)
    return out


if __name__ == "__main__":
    G = json.load(open("games.json"))
    res = {}
    for g in G:
        k = f"{g['match_id'][:8]}_{g['game']}"
        a = run(g["replay"], g["seat"])
        res[k] = a
        tt = a["them_turrets"]
        oh = [x for x in tt if x[4]]
        print(f"== {k} {g['map']} {'WIN' if g['we_won'] else 'loss'} r{a['turns']} ({g['src']})")
        print(f"  them turrets placed {len(tt)}; in our half {len(oh)}; first 5 in our half [r,kind,x,y,half,dcore,d_ourchain]: {oh[:5]}")
        print(f"  them turrets first 5 overall: {tt[:5]}")
        print(f"  them builder first in our half r{a['them_builder_in_our_half']}, first within 3 of our core r{a['them_builder_near_core']}")
        ta = a["them_attacks"]
        by = {}
        for x in ta: by[x[1]] = by.get(x[1], 0) + 1
        fc = [x for x in ta if x[1] == "core"]
        print(f"  them builder attacks on our tiles {by}; first {ta[:1]}; first on core {fc[:1]}")
        print(f"  them turret fire on us {a['them_fire_on_us']} first r{a['them_fire_first']}; first by target {a['turret_fire_targets_first']}")
        print(f"  our losses by source {a['our_kills_by_src']}")
        bd = a["our_builder_deaths"]
        print(f"  our builder deaths {len(bd)} first5 [r,src,x,y,our_half,dcore]: {bd[:5]}; our builders placed {a['our_builders_placed']}")
        print(f"  their losses by source {a['them_kills_by_src']}")
        print(f"  our turrets placed {len(a['our_turrets'])} first [r,kind,x,y,d_theircore]: {a['our_turrets'][:6]}; our fire {a['our_fire']}; our builder attacks {a['our_attacks']}")
        print(f"  our core damage by source {a['core_dmg']} first {a['core_first']}; our heals on core {a['our_heal_core']}")
        print(f"  them harvesters placed in our half {len(a['them_harv_our_half'])} first {a['them_harv_our_half'][:3]}")
        for r in sorted(a["stock"]):
            s = a["stock"][r]; lv = a["live"][r]
            print(f"   r{r:4d} us(ti,volt,ammo,vcol) {s.get('us')} them {s.get('them')} hp {a['core_hp'][r]} | harv {lv['us_harvester']}/{lv['them_harvester']} "
                  f"bld {lv['us_builder_bot']}/{lv['them_builder_bot']} gun {lv['us_gunner']}/{lv['them_gunner']} sen {lv['us_sentinel']}/{lv['them_sentinel']} "
                  f"spk {lv['us_spike']}/{lv['them_spike']} them_tur_ourhalf {lv['them_turrets_our_half']} them_bld_ourhalf {lv['them_builders_our_half']}")
    json.dump(res, open("anatomy.json", "w"), indent=1)
