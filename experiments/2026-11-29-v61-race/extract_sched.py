#!/usr/bin/env python3
"""Extract one team's whole observed build order from a replay (v61 race schedules, docs/build-v61-race-2026-11-29.md).
Generalises experiments/2026-11-20-v4b-local/extract.py: every map, every build kind, the core's spawns.
Ops per builder (engine coordinates): ("m", r, x, y) step onto (x, y); ("b", r, kind, x, y, dir) build; ("d", r, x, y) destroy.

v105 (docs/build-v105-extractor-audit-2026-12-01.md): attribution by the replay's turn brackets. Inside a round the
replay lists each unit's updates in the order they happened and closes them with that unit's bot_output (checked on
server match b2425190: spawn / move / builder_build + place_entity / remove_entity, then bot_output). So every update
between two bot_outputs belongs to the unit of the second one, in the order it made them:
  - place_entity of a builder_bot in its own core's bracket: a spawn;
  - move_builder_bot / builder_build: carry the unit id (the built kind and direction: the place_entity of that tile);
  - remove_entity of one of the team's buildings in one of its builders' brackets, with no hp drop of that building in
    that bracket: that builder's destroy (the old extractor guessed the builder from its tile after the round's step and
    lost destroys made before a step: inari 6 of TF's 11 conveyor removals r983-992, mk93.py / ev100t.py add_removes);
  - remove_entity of the builder itself in its own bracket: its self-destruct (death round).
A team building removed after an hp drop or a mine_triggered in the same bracket counts as "building_killed", one removed
in its own turn (a launcher / spike) as "self_remove_<kind>" (no builder op); on the 29 server replays of the audit nothing of
the team was left as "destroy_unattributed" (experiments/2026-12-01-v105-extractor-audit).
Ops keep the replay's order inside a round (the old sort destroy < build < step put a step after a removal made from
the step's tile: varanger r986-988, ev100t.py fix_order). Anything of the team not attributed is counted in "other".
  python3 -I extract_sched.py REPLAY TEAM OUT.json"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

NOT_BUILT = ("builder_bot", "core")


def _team(t):
    return decode.team_name(t or 0)


def extract(path, team, log=None):
    """the dict extract_sched.py writes (see the module text), for `team` ("A" / "B") of the replay at `path`"""
    rp = decode.read_replay(path)
    mp = rp.get("map", {})
    ents = {}                                   # id -> {"kind", "team", "x", "y", "dir"}
    core = None
    for c in mp.get("cores", []):
        x, y = decode._pos(c.get("position"))
        ents[c.get("id", 0)] = {"kind": "core", "team": _team(c.get("team")), "x": x, "y": y, "dir": None}
        if _team(c.get("team")) == team:
            core = (c.get("id", 0), x, y)
    bid_index = {}                              # builder id -> k (spawn order)
    spawns, deaths, sched = [], [], {}
    other = {}

    def note(k, *why):
        if log is not None and why:
            log.append((r, k) + why)
        other[k] = other.get(k, 0) + 1

    for r, turn in enumerate(rp.get("turns", [])):
        brk = []                                # this unit's updates so far: (kind, info)
        for u in turn.get("updates", []):
            k = next(iter(u))
            v = u[k]
            if k == "bot_output":
                actor = v.get("id", 0)
                hurt = {i for kk, i in brk if kk == "hurt"}
                pend = []                       # builder_build targets waiting for their place_entity
                for kk, info in brk:
                    if kk == "spawn":
                        if core and actor == core[0]:
                            bid_index[info["id"]] = len(spawns)
                            spawns.append((r, info["x"], info["y"]))
                            deaths.append(None)
                            sched[bid_index[info["id"]]] = []
                        else:
                            note("spawn_unattributed")
                    elif kk == "move":
                        if info["id"] in bid_index:
                            sched[bid_index[info["id"]]].append((r, "m", info["x"], info["y"]))
                    elif kk == "build":
                        if info["id"] in bid_index:
                            pend.append(info)
                    elif kk == "place":
                        b = next((p for p in pend if (p["x"], p["y"]) == (info["x"], info["y"])), None)
                        if b is None:
                            note("place_unattributed")
                            continue
                        pend.remove(b)
                        sched[bid_index[b["id"]]].append((r, "b", info["kind"], info["x"], info["y"], info["dir"]))
                    elif kk == "remove":
                        if info["kind"] == "builder_bot":
                            if info["id"] in bid_index:
                                deaths[bid_index[info["id"]]] = r
                                if info["id"] != actor:
                                    note("builder_killed")
                        elif info["id"] in hurt:
                            note("building_killed")      # hp drop or a mine that fired, in this bracket
                        elif info["id"] == actor:
                            note("self_remove_" + info["kind"])    # a turret gone in its own turn (launcher, spike)
                        elif actor in bid_index:
                            sched[bid_index[actor]].append((r, "d", info["x"], info["y"]))
                        else:
                            note("destroy_unattributed", info, actor, ents.get(actor))
                for b in pend:
                    note("build_without_place")
                    sched[bid_index[b["id"]]].append((r, "b", "?", b["x"], b["y"], None))
                if actor in ents and ents[actor]["team"] == team and ents[actor]["kind"] == "builder_bot" \
                        and actor not in bid_index:
                    note("builder_unknown")
                brk = []
            elif k == "place_entity":
                e = v.get("entity", {})
                kind = decode._kind_of(e)
                x, y = decode._pos(e.get("position"))
                sub = e.get(kind, {}) if kind else {}
                d = decode.DIRS[sub.get("direction", 0)] if "direction" in sub else None
                i = e.get("id", 0)
                known = i in ents
                ents[i] = {"kind": kind, "team": _team(e.get("team")), "x": x, "y": y, "dir": d}
                if known or ents[i]["team"] != team:
                    continue
                if kind == "builder_bot":
                    brk.append(("spawn", {"id": i, "x": x, "y": y}))
                elif kind != "core":
                    brk.append(("place", {"id": i, "kind": kind, "x": x, "y": y, "dir": d}))
            elif k == "move_builder_bot":
                i = v.get("id", 0)
                x, y = decode._pos(v.get("to"))
                if i in ents:
                    ents[i]["x"], ents[i]["y"] = x, y
                if i in bid_index:
                    brk.append(("move", {"id": i, "x": x, "y": y}))
            elif k == "builder_build":
                i = v.get("id", 0)
                x, y = decode._pos(v.get("target"))
                if i in bid_index:
                    brk.append(("build", {"id": i, "x": x, "y": y}))
            elif k == "mine_triggered":
                brk.append(("hurt", v.get("mine_id", 0)))
            elif k == "update_hp":
                if v.get("delta", 0) < 0:
                    brk.append(("hurt", v.get("id", 0)))
            elif k == "remove_entity":
                i = v.get("id", 0)
                e = ents.pop(i, None)
                if e and e["team"] == team and e["kind"] != "core":
                    brk.append(("remove", dict(e, id=i)))
            elif k in ("builder_attack", "builder_heal", "fire_turret") and v.get("id", 0) in bid_index:
                note(k)
        # updates after the last bot_output of a round (resource moves, player numbers) are no unit's actions
        for kk, info in brk:
            if kk in ("spawn", "move", "build", "place", "remove"):
                note("after_last_turn_" + kk)
    dd = decode.decode(path)
    kinds = {}
    for k in sched:
        for a in sched[k]:
            if a[1] == "b":
                kinds[a[2]] = kinds.get(a[2], 0) + 1
    rounds = dd["rounds"]
    last = rounds[-1][team]
    return {"replay": os.path.basename(path), "team": team, "core": [core[1], core[2]],
            "W": mp.get("width", 0), "H": mp.get("height", 0),
            "spawns": spawns, "deaths": deaths, "sched": sched, "kinds": kinds, "other": other,
            "final": {"collected": last["titanium_collected"], "titanium": last["titanium"],
                      "harvesters": last["kinds"].get("harvester", 0)},
            "curve": {r: rounds[r][team]["titanium_collected"] for r in (50, 100, 200, 500) if r < len(rounds)}}


def main():
    f, team, outp = sys.argv[1:4]
    res = extract(f, team)
    json.dump(res, open(outp, "w"))
    print(res["replay"], team, "core", res["core"], "WxH", res["W"], res["H"], "builders", len(res["spawns"]),
          "spawns", res["spawns"], "deaths", res["deaths"], "kinds", res["kinds"], "other", res["other"],
          "final", res["final"], "curve", res["curve"])


if __name__ == "__main__":
    main()
