"""Replay decoder (docs/operations-v1.md card K2): .replay26 (uncompressed protobuf) -> per-round game state.

Usage: python3 -I tools/replay/decode.py REPLAY --out OUT.json [--entities]
Field numbers and meanings: tools/replay/schema.md. The schema below is the one embedded in the installed
visualiser (see schema.md), transcribed by hand; nothing here is guessed. Standard library only.

Output JSON: {"header", "result", "rounds", "events", "lifetimes"?, ...}.
  header    map size, tile rows, cores, game mode, pit.
  result    winner ("A"/"B"/null), win_condition, resign_message, number of turns, final team numbers (the numbers
            the game's own result JSON also gives: titanium, titanium_collected, units, buildings).
  rounds    one row per round: per team (a, b) titanium, resources_collected, titanium_collected, voltium, ammo,
            units, buildings, builder_bots, harvesters, turrets by kind, core_hp, damage taken/dealt, shots, ...
  events    significant events as compact rows [round, kind, ...] (place/remove/damage/fire/attack/heal/mine/fall).
  lifetimes (only with --entities) one row per entity ever placed, with birth/death round and positions.
"""
import argparse
import json
import sys

# ---------------------------------------------------------------- protobuf wire reading

def _varint(b, i):
    r = 0
    s = 0
    while True:
        c = b[i]
        i += 1
        r |= (c & 0x7F) << s
        if c < 0x80:
            return r, i
        s += 7


def _signed(v):
    """int32/int64 varints: negatives are sent as 64-bit two's complement."""
    if v >= 1 << 63:
        v -= 1 << 64
    return v


# ---------------------------------------------------------------- schema (from the visualiser's embedded .proto)
# message -> {field number: (name, type, repeated)}; message types are written as the message name,
# enums as "enum". oneof members are ordinary optional fields here; presence is kept (key exists in the dict).
S = {
    "Replay": {1: ("map", "Map", 0), 3: ("turns", "Turn", 1), 4: ("winner", "enum", 0), 5: ("resign_message", "string", 0),
               6: ("win_condition", "string", 0)},
    "Map": {1: ("width", "int", 0), 2: ("height", "int", 0), 3: ("rows", "TileRow", 1), 4: ("cores", "CorePosition", 1),
            7: ("game_mode", "enum", 0), 8: ("pit", "Pit", 0)},
    "Pit": {1: ("axis", "enum", 0), 2: ("at", "int", 0), 3: ("width", "int", 0)},
    "TileRow": {1: ("tiles", "enum", 1)},
    "CorePosition": {1: ("id", "int", 0), 2: ("team", "enum", 0), 3: ("position", "Pos", 0)},
    "Pos": {1: ("x", "int", 0), 2: ("y", "int", 0)},
    "Players": {1: ("a", "Player", 0), 2: ("b", "Player", 0)},
    "Player": {1: ("titanium", "int", 0), 3: ("resources_collected", "int", 0), 4: ("titanium_collected", "int", 0),
               6: ("communication", "int", 1), 7: ("ammo", "int", 0), 8: ("voltium", "int", 0),
               9: ("voltium_collected", "int", 0)},
    "Turn": {1: ("updates", "Update", 1)},
    "Update": {1: ("place_entity", "PlaceEntity", 0), 2: ("move_builder_bot", "MoveBuilderBot", 0),
               3: ("remove_entity", "RemoveEntity", 0), 4: ("distribute_resources", "DistributeResources", 0),
               5: ("update_hp", "UpdateHp", 0), 6: ("update_players", "UpdatePlayers", 0),
               7: ("set_action_cooldown", "SetCooldown", 0), 8: ("set_move_cooldown", "SetCooldown", 0),
               9: ("bot_output", "BotOutput", 0), 10: ("indicator_line", "IndicatorLine", 0),
               11: ("indicator_dot", "IndicatorDot", 0), 12: ("fire_turret", "FireTurret", 0),
               13: ("builder_attack", "BuilderTarget", 0), 14: ("core_convert_ammo", "CoreConvertAmmo", 0),
               15: ("builder_heal", "BuilderTarget", 0), 16: ("builder_build", "BuilderTarget", 0),
               17: ("mine_triggered", "MineTriggered", 0), 18: ("bot_fell_into_pit", "BotFellIntoPit", 0)},
    "PlaceEntity": {1: ("entity", "Entity", 0)},
    "MoveBuilderBot": {1: ("id", "int", 0), 2: ("to", "Pos", 0)},
    "RemoveEntity": {1: ("id", "int", 0)},
    "DistributeResources": {1: ("moves", "ResourceMove", 1)},
    "ResourceMove": {1: ("from", "Pos", 0), 2: ("to", "Pos", 0), 3: ("resource_id", "int", 0)},
    "UpdateHp": {1: ("id", "int", 0), 2: ("delta", "int", 0)},
    "UpdatePlayers": {1: ("players", "Players", 0)},
    "SetCooldown": {1: ("id", "int", 0), 2: ("value", "int", 0)},
    "BotOutput": {1: ("id", "int", 0), 2: ("stdout", "string", 0), 3: ("exec_time_us", "int", 0), 4: ("tled", "int", 0)},
    "IndicatorLine": {1: ("id", "int", 0), 2: ("pos_a", "Pos", 0), 3: ("pos_b", "Pos", 0), 4: ("r", "int", 0),
                      5: ("g", "int", 0), 6: ("b", "int", 0)},
    "IndicatorDot": {1: ("id", "int", 0), 2: ("pos", "Pos", 0), 3: ("r", "int", 0), 4: ("g", "int", 0), 5: ("b", "int", 0)},
    "FireTurret": {1: ("from", "Pos", 0), 2: ("to", "Pos", 0)},
    "BuilderTarget": {1: ("id", "int", 0), 2: ("target", "Pos", 0)},
    "CoreConvertAmmo": {1: ("team", "enum", 0), 2: ("amount", "int", 0)},
    "MineTriggered": {1: ("mine_id", "int", 0), 2: ("victim_id", "int", 0), 3: ("pos", "Pos", 0)},
    "BotFellIntoPit": {1: ("id", "int", 0), 2: ("from", "Pos", 0), 3: ("to", "Pos", 0)},
    "Entity": {1: ("id", "int", 0), 2: ("team", "enum", 0), 3: ("position", "Pos", 0), 4: ("hp", "int", 0),
               5: ("max_hp", "int", 0), 10: ("builder_bot", "BuilderBot", 0), 11: ("conveyor", "Belt", 0),
               12: ("splitter", "Belt", 0), 15: ("harvester", "Harvester", 0), 18: ("barrier", "Empty", 0),
               20: ("core", "Core", 0), 21: ("gunner", "Turret", 0), 22: ("sentinel", "Turret", 0),
               24: ("launcher", "Turret", 0), 25: ("spike", "Empty", 0), 27: ("mine", "Empty", 0)},
    "BuilderBot": {1: ("action_cooldown", "int", 0), 2: ("move_cooldown", "int", 0)},
    "Belt": {1: ("direction", "enum", 0), 2: ("stored", "enum", 0)},
    "Harvester": {1: ("cooldown", "int", 0), 2: ("resource_type", "enum", 0)},
    "Core": {1: ("action_cooldown", "int", 0)},
    "Turret": {1: ("direction", "enum", 0), 2: ("ammo_type", "enum", 0), 3: ("ammo_amount", "int", 0)},
    "Empty": {},
}
ENTITY_KINDS = {10: "builder_bot", 11: "conveyor", 12: "splitter", 15: "harvester", 18: "barrier", 20: "core",
                21: "gunner", 22: "sentinel", 24: "launcher", 25: "spike", 27: "mine"}
TURRETS = ("gunner", "sentinel", "launcher", "spike")
# What the game's own result JSON counts (found by comparison, see experiments/2026-11-19-replay/decode_check.txt; this is
# NOT the definition in docs/florent-docs.md:854-862, which also counts the core as a unit and turrets as buildings):
#   units     = builder bots + turrets (the core is not counted)
#   buildings = the core + conveyors, splitters, harvesters, barriers, mines (turrets are not counted)
UNIT_KINDS = ("builder_bot",) + TURRETS
BUILDING_KINDS = ("core", "conveyor", "splitter", "harvester", "barrier", "mine")
DIRS = ["centre", "north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"]
RES = {0: None, 1: "titanium", 4: "voltium"}
ENV = {0: "empty", 1: "wall", 2: "ore_titanium", 4: "ore_voltium", 5: "void"}


def parse(b, lo, hi, msg):
    """Decode one message. Absent scalar fields are absent from the dict (proto3 default 0 applies to the reader)."""
    sch = S[msg]
    out = {}
    i = lo
    while i < hi:
        k, i = _varint(b, i)
        f, wt = k >> 3, k & 7
        spec = sch.get(f)
        if wt == 0:
            v, i = _varint(b, i)
            if spec is None:
                out.setdefault("_unknown", []).append((f, v))
                continue
            name, typ, rep = spec
            v = _signed(v) if typ == "int" else v
            if rep:
                out.setdefault(name, []).append(v)
            else:
                out[name] = v
        elif wt == 2:
            n, i = _varint(b, i)
            a, z = i, i + n
            i = z
            if spec is None:
                out.setdefault("_unknown", []).append((f, "len%d" % n))
                continue
            name, typ, rep = spec
            if typ == "string":
                v = b[a:z].decode("utf-8", "replace")
            elif typ in ("int", "enum"):  # packed repeated scalars
                v = []
                j = a
                while j < z:
                    x, j = _varint(b, j)
                    v.append(_signed(x) if typ == "int" else x)
                out.setdefault(name, []).extend(v)
                continue
            else:
                v = parse(b, a, z, typ)
            if rep:
                out.setdefault(name, []).append(v)
            else:
                out[name] = v
        elif wt == 5:
            i += 4
            out.setdefault("_unknown", []).append((f, "fixed32"))
        elif wt == 1:
            i += 8
            out.setdefault("_unknown", []).append((f, "fixed64"))
        else:
            raise ValueError("bad wire type %d at %d" % (wt, i))
    if i != hi:
        raise ValueError("message overran its length")
    return out


def read_replay(path):
    with open(path, "rb") as f:
        b = f.read()
    return parse(b, 0, len(b), "Replay")


# ---------------------------------------------------------------- state reconstruction

def _kind_of(ent):
    for f, nm in ENTITY_KINDS.items():
        if nm in ent:
            return nm
    return None


def _pos(p):
    p = p or {}
    return p.get("x", 0), p.get("y", 0)


STDOUT_CAP = 200      # at most this many bot_output stdout texts are kept as events
START_TITANIUM = 500  # visualiser initial state (main-*.js `Ir`); docs/florent-docs.md:1683
CORE_HP = 500         # visualiser creates cores with hp 500


def team_name(t):
    return "B" if t else "A"


def zero_team():
    return {"titanium": 0, "resources_collected": 0, "titanium_collected": 0, "voltium": 0, "voltium_collected": 0, "ammo": 0}


def decode(path, with_entities=False):
    rp = read_replay(path)
    mp = rp.get("map", {})
    header = {"width": mp.get("width", 0), "height": mp.get("height", 0),
              "rows": ["".join(str(t) for t in r.get("tiles", [])) for r in mp.get("rows", [])],
              "cores": [{"id": c.get("id", 0), "team": team_name(c.get("team", 0)), "pos": list(_pos(c.get("position")))}
                        for c in mp.get("cores", [])],
              "game_mode": mp.get("game_mode", 0), "pit": mp.get("pit")}
    turns = rp.get("turns", [])
    ents = {}       # id -> live entity dict
    life = {}       # id -> lifetime row
    players = {"A": zero_team(), "B": zero_team()}
    for tm in players:
        players[tm]["titanium"] = START_TITANIUM
    rounds = []
    events = []
    cum_dmg_taken = {"A": 0, "B": 0}
    cum_shots = {"A": 0, "B": 0}
    cum_attacks = {"A": 0, "B": 0}
    tled = {"A": 0, "B": 0}
    slow = {"A": 0, "B": 0}   # turns whose recorded CPU time was >= 5000 us
    max_exec = {"A": 0, "B": 0}
    cum_built = {"A": {}, "B": {}}
    cum_lost = {"A": {}, "B": {}}
    comm = {"A": [], "B": []}
    n_stdout = 0
    tile_owner = {}   # (x, y) -> team of the non-core, non-builder building standing there (for resource flows)
    flow_cross = {"A": 0, "B": 0}  # moves that ended in a building of this team but started in the other team's building
    flow_moves = {"A": 0, "B": 0}  # all moves that started in a building of this team (to a non-core building)
    # the visualiser creates the cores from the map header (hp 500) before round 0; they are never a PlaceEntity
    for c in mp.get("cores", []):
        x, y = _pos(c.get("position"))
        t = team_name(c.get("team", 0))
        ents[c.get("id", 0)] = {"id": c.get("id", 0), "team": t, "kind": "core", "x": x, "y": y, "hp": CORE_HP,
                                "max_hp": CORE_HP, "dir": None}
        life[c.get("id", 0)] = {"id": c.get("id", 0), "team": t, "kind": "core", "born": -1, "died": None, "x": x, "y": y,
                                "max_hp": CORE_HP, "hp0": CORE_HP, "hp_min": CORE_HP, "hp_last": CORE_HP, "dir": None,
                                "last_x": x, "last_y": y}
        cum_built[t]["core"] = 1
    for r, turn in enumerate(turns):
        dmg = {"A": 0, "B": 0}
        shots = {"A": 0, "B": 0}
        attacks = {"A": 0, "B": 0}
        heals = {"A": 0, "B": 0}
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                kind = _kind_of(e)
                if kind is None:
                    events.append([r, "unknown_entity", e.get("id", 0)])
                    continue
                x, y = _pos(e.get("position"))
                t = team_name(e.get("team", 0))
                row = {"id": e.get("id", 0), "team": t, "kind": kind, "x": x, "y": y, "hp": e.get("hp", 0),
                       "max_hp": e.get("max_hp", 0), "dir": DIRS[e.get(kind, {}).get("direction", 0)] if "direction" in e.get(kind, {}) else None}
                if row["id"] not in ents:
                    cum_built[t][kind] = cum_built[t].get(kind, 0) + 1
                    life[row["id"]] = {"id": row["id"], "team": t, "kind": kind, "born": r, "died": None, "x": x, "y": y,
                                       "max_hp": row["max_hp"], "hp0": row["hp"], "hp_min": row["hp"], "hp_last": row["hp"],
                                       "dir": row["dir"], "last_x": x, "last_y": y}
                    events.append([r, "place", row["id"], t, kind, x, y, row["hp"]])
                ents[row["id"]] = row
                if kind not in ("builder_bot", "core"):
                    tile_owner[(x, y)] = t
            elif "move_builder_bot" in u:
                m = u["move_builder_bot"]
                e = ents.get(m.get("id", 0))
                if e:
                    e["x"], e["y"] = _pos(m.get("to"))
                    lf = life[e["id"]]
                    lf["last_x"], lf["last_y"] = e["x"], e["y"]
                    if with_entities:
                        lf.setdefault("path", []).append([r, e["x"], e["y"]])
            elif "remove_entity" in u:
                i = u["remove_entity"].get("id", 0)
                e = ents.pop(i, None)
                if e:
                    life[i]["died"] = r
                    cum_lost[e["team"]][e["kind"]] = cum_lost[e["team"]].get(e["kind"], 0) + 1
                    events.append([r, "remove", i, e["team"], e["kind"], e["x"], e["y"]])
                    if e["kind"] not in ("builder_bot", "core") and tile_owner.get((e["x"], e["y"])) == e["team"]:
                        del tile_owner[(e["x"], e["y"])]
            elif "update_hp" in u:
                h = u["update_hp"]
                e = ents.get(h.get("id", 0))
                d = h.get("delta", 0)
                if e:
                    e["hp"] += d
                    lf = life[e["id"]]
                    lf["hp_last"] = e["hp"]
                    lf["hp_min"] = min(lf["hp_min"], e["hp"])
                    if d < 0:
                        dmg[e["team"]] += -d
                        cum_dmg_taken[e["team"]] += -d
                        events.append([r, "damage", e["id"], e["team"], e["kind"], e["x"], e["y"], d, e["hp"]])
            elif "update_players" in u:
                pl = u["update_players"].get("players", {})
                for key, tm in (("a", "A"), ("b", "B")):
                    if key in pl:
                        p = pl[key]
                        players[tm] = {n: p.get(n, 0) for n in zero_team()}
                        if "communication" in p:
                            comm[tm] = p["communication"]
            elif "fire_turret" in u:
                ft = u["fire_turret"]
                fx, fy = _pos(ft.get("from"))
                shooter = next((e for e in ents.values() if (e["x"], e["y"]) == (fx, fy) and e["kind"] in TURRETS), None)
                tm = shooter["team"] if shooter else None
                if tm:
                    shots[tm] += 1
                    cum_shots[tm] += 1
                events.append([r, "fire", tm, shooter["kind"] if shooter else None, fx, fy] + list(_pos(ft.get("to"))))
            elif "builder_attack" in u:
                ba = u["builder_attack"]
                e = ents.get(ba.get("id", 0))
                if e:
                    attacks[e["team"]] += 1
                    cum_attacks[e["team"]] += 1
                    events.append([r, "attack", e["id"], e["team"], e["x"], e["y"]] + list(_pos(ba.get("target"))))
            elif "builder_heal" in u:
                ba = u["builder_heal"]
                e = ents.get(ba.get("id", 0))
                if e:
                    heals[e["team"]] += 1
                    events.append([r, "heal", e["id"], e["team"], e["x"], e["y"]] + list(_pos(ba.get("target"))))
            elif "builder_build" in u:
                ba = u["builder_build"]
                e = ents.get(ba.get("id", 0))
                if e:
                    events.append([r, "build_action", e["id"], e["team"], e["x"], e["y"]] + list(_pos(ba.get("target"))))
            elif "mine_triggered" in u:
                mt = u["mine_triggered"]
                events.append([r, "mine", mt.get("mine_id", 0), mt.get("victim_id", 0)] + list(_pos(mt.get("pos"))))
            elif "bot_fell_into_pit" in u:
                events.append([r, "pit_fall", u["bot_fell_into_pit"].get("id", 0)])
            elif "distribute_resources" in u:
                for mv in u["distribute_resources"].get("moves", []):
                    ta = tile_owner.get(_pos(mv.get("from")))
                    tb = tile_owner.get(_pos(mv.get("to")))
                    if ta and tb:
                        flow_moves[ta] += 1
                        if ta != tb:
                            flow_cross[tb] += 1
            elif "bot_output" in u:
                bo = u["bot_output"]
                e = ents.get(bo.get("id", 0))
                so = bo.get("stdout", "")
                if e and so and ("Traceback" in so or "Error" in so):
                    events.append([r, "stdout_error", e["id"], e["team"], e["kind"], so[:160]])
                elif e and so and n_stdout < STDOUT_CAP:
                    n_stdout += 1
                    events.append([r, "stdout", e["id"], e["team"], e["kind"], so[:160]])
                if e:
                    us = bo.get("exec_time_us", 0)
                    if bo.get("tled"):
                        tled[e["team"]] += 1
                        events.append([r, "tle", e["id"], e["team"], e["kind"], us])
                    max_exec[e["team"]] = max(max_exec[e["team"]], us)
                    if us >= 5000:
                        slow[e["team"]] += 1
            # distribute_resources, cooldowns, indicators (read by overlays()), core_convert_ammo: no effect on the
            # numbers recorded here
        row = {"r": r}
        for tm in ("A", "B"):
            mine = [e for e in ents.values() if e["team"] == tm]
            kc = {}
            for e in mine:
                kc[e["kind"]] = kc.get(e["kind"], 0) + 1
            core = [e for e in mine if e["kind"] == "core"]
            p = players[tm]
            row[tm] = {"titanium": p["titanium"], "resources_collected": p["resources_collected"],
                       "titanium_collected": p["titanium_collected"], "voltium": p["voltium"],
                       "voltium_collected": p["voltium_collected"], "ammo": p["ammo"],
                       "units": sum(v for k, v in kc.items() if k in UNIT_KINDS),
                       "buildings": sum(v for k, v in kc.items() if k in BUILDING_KINDS),
                       "kinds": kc, "core_hp": sum(e["hp"] for e in core) if core else 0,
                       "dmg_taken": dmg[tm], "shots": shots[tm], "attacks": attacks[tm], "heals": heals[tm],
                       "flow_in_cross_total": flow_cross[tm], "flow_moves_total": flow_moves[tm]}
        rounds.append(row)
    result = {"winner": team_name(rp["winner"]) if "winner" in rp else None, "win_condition": rp.get("win_condition"),
              "resign_message": rp.get("resign_message"), "turns": len(turns)}
    last = rounds[-1] if rounds else None
    if last:
        for tm in ("A", "B"):
            lw = tm.lower()
            result[lw + "_titanium"] = last[tm]["titanium"]
            result[lw + "_titanium_collected"] = last[tm]["titanium_collected"]
            result[lw + "_units"] = last[tm]["units"]
            result[lw + "_buildings"] = last[tm]["buildings"]
    result["tle_turns"] = tled
    result["max_exec_us"] = max_exec
    result["slow_turns_5ms"] = slow
    result["built"] = cum_built
    result["lost"] = cum_lost
    result["communication_last"] = comm
    out = {"header": header, "result": result, "rounds": rounds, "events": events}
    if with_entities:
        out["lifetimes"] = sorted(life.values(), key=lambda d: d["id"])
    return out


def overlays(path):
    """What the bots drew and printed, uncapped (decode() keeps at most STDOUT_CAP stdout texts and skips indicators):
    {"dots": [[r, id, x, y, red, green, blue]], "lines": [[r, id, xa, ya, xb, yb, red, green, blue]],
     "stdout": [[r, id, text]], "team": {id: "A" | "B"}}. r is the turn index as in decode(); id is the field 1 of
    IndicatorDot / IndicatorLine / BotOutput (the drawing unit, checked against our own DL lines:
    experiments/2026-11-22-v15-step12). Absent colour fields are 0 (proto3)."""
    rp = read_replay(path)
    team = {}
    for c in rp.get("map", {}).get("cores", []):
        team[c.get("id", 0)] = team_name(c.get("team", 0))
    dots, lines, outs = [], [], []
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                team[e.get("id", 0)] = team_name(e.get("team", 0))
            elif "indicator_dot" in u:
                d = u["indicator_dot"]
                dots.append([r, d.get("id", 0)] + list(_pos(d.get("pos"))) + [d.get("r", 0), d.get("g", 0), d.get("b", 0)])
            elif "indicator_line" in u:
                d = u["indicator_line"]
                lines.append([r, d.get("id", 0)] + list(_pos(d.get("pos_a"))) + list(_pos(d.get("pos_b")))
                             + [d.get("r", 0), d.get("g", 0), d.get("b", 0)])
            elif "bot_output" in u:
                bo = u["bot_output"]
                if bo.get("stdout"):
                    outs.append([r, bo.get("id", 0), bo["stdout"]])
    return {"dots": dots, "lines": lines, "stdout": outs, "team": team}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("replay")
    ap.add_argument("--out", required=True)
    ap.add_argument("--entities", action="store_true", help="also write entity lifetimes (with builder bot paths)")
    a = ap.parse_args()
    d = decode(a.replay, a.entities)
    with open(a.out, "w") as f:
        json.dump(d, f, separators=(",", ":"))
    r = d["result"]
    print("decoded %s: %d rounds, winner=%s win_condition=%s" % (a.replay, r["turns"], r["winner"], r["win_condition"]))


if __name__ == "__main__":
    main()
