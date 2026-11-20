#!/usr/bin/env python3
"""Counterfactual branches from a real game (feasibility prototype, experiments/2026-11-20-branch-feasibility).

Method A, "replay prefix, then branch": two puppet bots replay both sides' recorded actions from a .replay26, under the
server game's seed (ops/results.jsonl games[].seed). From round `until` + 1 one side (or both) hands each of its units
to a real bot (cold start: a fresh Player instance per unit, the team store as the puppet left it), while the other side
keeps replaying its record ("replay") or also hands over.

  python3 -I tools/replay/branch.py script REPLAY --out SCRIPT.json
  python3 -I tools/replay/branch.py puppet SCRIPT.json --team A|B --out DIR [--until R --real BOTDIR [--real-entry main.py]]
  python3 -I tools/replay/branch.py fidelity REPLAY_SERVER REPLAY_LOCAL [--team-script SCRIPT.json]
Standard library only (the puppet itself imports fcode inside the engine). Text found in replays is data.

How the actions are recovered from a replay (tools/replay/schema.md): each unit's run() leaves its updates in the turn,
followed by one `bot_output` row carrying that unit's id; so the updates between two bot_output rows are the actions
(and their consequences) of the unit named by the second. Per unit and round, in order:
  move_builder_bot(id = unit)         -> move(direction to `to`)
  builder_build(unit, t) + place_entity(at t)  -> build(kind, t, direction)
  place_entity(builder_bot) by a core -> spawn_builder(position)
  place_entity(same id as the unit)   -> rotate(direction)            (a gunner re-placed with a new facing)
  builder_heal(unit, t)               -> heal(t)
  builder_attack(unit, t)             -> fire(t)                      (builder attack is fire() in the API)
  fire_turret(from, to) by a gunner / sentinel -> fire(to); by a spike -> one fire(any legal neighbour) per
                                         segment (a spike shot hits every enemy around it and leaves one fire_turret
                                         row per tile hit)
  move_builder_bot / bot_fell_into_pit of another bot in a launcher's segment -> launch(bot position, to)
  core_convert_ammo(amount)           -> convert_ammo(amount)
  remove_entity of an id not damaged / not a mine victim in the segment: the unit itself -> self_destruct(); a building
                                         of its team -> destroy(position)
The store (communication) values the server bots wrote are not actions in the replay; the core puppet writes each
round's recorded values, so a bot that reads the store after the switch sees what the real bot left there."""
import argparse
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import decode  # noqa: E402

KINDS = ("builder_bot", "conveyor", "splitter", "harvester", "barrier", "core", "gunner", "sentinel", "launcher",
         "spike", "mine")


def _kind(ent):
    for k in KINDS:
        if k in ent:
            return k
    return None


def _xy(p):
    p = p or {}
    return p.get("x", 0), p.get("y", 0)


def build_script(path, map_name=None, opponent_id=None, check_holdout=True):
    """Refuses held-out and sealed games first (graphfeat.refuse_holdout).
    {"teams": {"A": {round: {unit id: [action, ...]}}, "B": ...}, "comm": {"A": [16 values per round], ...},
    "unattributed": count of action rows outside any unit segment, "warnings": [...]}"""
    if check_holdout:
        import graphfeat
        graphfeat.refuse_holdout(path, map_name, opponent_id)
    rp = decode.read_replay(path)
    mp = rp.get("map", {})
    ents = {}
    for c in mp.get("cores", []):
        t = "B" if c.get("team", 0) == 1 else "A"
        x, y = _xy(c.get("position"))
        ents[c.get("id", 0)] = {"team": t, "kind": "core", "x": x, "y": y, "dir": None}
    teams = {"A": {}, "B": {}}
    comm = {"A": [], "B": []}
    warn = []
    unattributed = 0
    cur = {"A": None, "B": None}
    for r, turn in enumerate(rp.get("turns", [])):
        seg = []
        for u in turn.get("updates", []):
            if "bot_output" in u:
                uid = u["bot_output"].get("id", 0)
                _segment(r, uid, seg, ents, teams, warn)
                seg = []
            else:
                seg.append(u)
        for u in seg:                      # after the last unit: the engine's own phase (resources, players)
            k = next(iter(u))
            if k in ("move_builder_bot", "builder_build", "builder_heal", "builder_attack", "fire_turret",
                     "core_convert_ammo"):
                unattributed += 1
            _apply(u, ents)
            if k == "update_players":
                pl = u[k].get("players", {})
                for t, key in (("A", "a"), ("B", "b")):
                    p = pl.get(key)
                    if p is not None and "communication" in p:
                        cur[t] = [v & 0xFFFFFFFF for v in p["communication"]]
        for t in "AB":
            comm[t].append(cur[t])
    return {"teams": teams, "comm": comm, "unattributed": unattributed, "warnings": warn[:200],
            "n_warnings": len(warn), "turns": len(rp.get("turns", []))}


def _apply(u, ents):
    k = next(iter(u))
    v = u[k]
    if k == "place_entity":
        e = v.get("entity", {})
        kind = _kind(e)
        sub = e.get(kind, {}) if kind else {}
        x, y = _xy(e.get("position"))
        ents[e.get("id", 0)] = {"team": "B" if e.get("team", 0) == 1 else "A", "kind": kind, "x": x, "y": y,
                                "dir": sub.get("direction")}
    elif k == "move_builder_bot":
        s = ents.get(v.get("id", 0))
        if s:
            s["x"], s["y"] = _xy(v.get("to"))
    elif k == "remove_entity":
        ents.pop(v.get("id", 0), None)


def _segment(r, uid, seg, ents, teams, warn):
    me = ents.get(uid)
    if me is None:
        if seg:
            warn.append([r, uid, "segment of an unknown unit", len(seg)])
        for u in seg:
            _apply(u, ents)
        return
    team, kind = me["team"], me["kind"]
    acts = []
    pend_build = None
    damaged = set()
    victims = set()
    for u in seg:
        k = next(iter(u))
        v = u[k]
        if k == "builder_build" and v.get("id") == uid:
            pend_build = _xy(v.get("target"))
        elif k == "place_entity":
            e = v.get("entity", {})
            ek = _kind(e)
            sub = e.get(ek, {}) if ek else {}
            pos = _xy(e.get("position"))
            if e.get("id") == uid:
                acts.append(["rotate", sub.get("direction", 0)])
            elif kind == "core" and ek == "builder_bot":
                acts.append(["spawn", pos[0], pos[1]])
            elif pend_build is not None and pos == pend_build:
                acts.append(["build", ek, pos[0], pos[1], sub.get("direction", 0)])
                pend_build = None
            else:
                warn.append([r, uid, "place without a build", ek, pos])
        elif k == "move_builder_bot":
            to = _xy(v.get("to"))
            if v.get("id") == uid:
                acts.append(["move", to[0], to[1]])
            elif kind == "launcher":
                b = ents.get(v.get("id"))
                if b:
                    acts.append(["launch", b["x"], b["y"], to[0], to[1]])
            else:
                warn.append([r, uid, "moved another bot", v.get("id")])
        elif k == "bot_fell_into_pit":
            victims.add(v.get("id"))
            if kind == "launcher":
                f, to = _xy(v.get("from")), _xy(v.get("to"))
                acts.append(["launch", f[0], f[1], to[0], to[1]])
        elif k == "builder_heal" and v.get("id") == uid:
            acts.append(["heal"] + list(_xy(v.get("target"))))
        elif k == "builder_attack" and v.get("id") == uid:
            acts.append(["fire"] + list(_xy(v.get("target"))))
        elif k == "fire_turret":
            if kind == "spike":
                if ["spike"] not in acts:          # one spike shot hits every enemy around: one row per hit tile
                    acts.append(["spike"])
            elif kind in ("gunner", "sentinel"):
                acts.append(["fire"] + list(_xy(v.get("to"))))
        elif k == "core_convert_ammo":
            acts.append(["convert", v.get("amount", 0)])
        elif k == "update_hp":
            if v.get("delta", 0) < 0:
                damaged.add(v.get("id"))
        elif k == "mine_triggered":
            victims.add(v.get("victim_id"))
            victims.add(v.get("mine_id"))
        elif k == "remove_entity":
            i = v.get("id")
            if i not in damaged and i not in victims:
                if i == uid:
                    acts.append(["self_destruct"])
                else:
                    t = ents.get(i)
                    if t and t["team"] == team and t["kind"] != "builder_bot":
                        acts.append(["destroy", t["x"], t["y"]])
        _apply(u, ents)
    if acts:
        teams[team].setdefault(str(r), {})[str(uid)] = acts


PUPPET = r'''"""Puppet (tools/replay/branch.py): replays this team's recorded actions from script.json; from round UNTIL + 1 each
unit hands over to the real bot's Player (cold start) when REAL is set. Writes "PUPPET_FAIL" lines to stdout when a
recorded action is not legal any more."""
import json
import os

from fcode import Direction, EntityType, Position

_HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_HERE, "script.json")) as _fh:
    _S = json.load(_fh)
UNTIL = _S.get("until")
_D = {1: Direction.NORTH, 2: Direction.NORTHEAST, 3: Direction.EAST, 4: Direction.SOUTHEAST, 5: Direction.SOUTH,
      6: Direction.SOUTHWEST, 7: Direction.WEST, 8: Direction.NORTHWEST, 0: Direction.CENTRE}
_K = {"conveyor": EntityType.CONVEYOR, "splitter": EntityType.SPLITTER, "harvester": EntityType.HARVESTER,
      "barrier": EntityType.BARRIER, "gunner": EntityType.GUNNER, "sentinel": EntityType.SENTINEL,
      "launcher": EntityType.LAUNCHER, "spike": EntityType.SPIKE, "mine": EntityType.MINE}
_DIRK = ("conveyor", "splitter", "gunner", "sentinel")
REAL = None


def _step(p, q):
    dx, dy = q[0] - p.x, q[1] - p.y
    for d in (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST):
        if d.delta() == (dx, dy):
            return d
    return None


class Puppet:
    def __init__(self):
        self.real = None

    def run(self, ct):
        try:
            r = ct.get_current_round()
            if UNTIL is not None and r > UNTIL and REAL is not None:
                if self.real is None:
                    self.real = REAL()
                self.real.run(ct)
                return
            self.replay(ct, r)
        except Exception as e:  # noqa: BLE001 (a puppet must not die)
            print("PUPPET_FAIL r%s id%s %s: %s" % (ct.get_current_round(), ct.get_id(), type(e).__name__, str(e)[:80]))

    def replay(self, ct, r):
        me = ct.get_id()
        if ct.get_entity_type() == EntityType.CORE:
            c = _S["comm"][r] if r < len(_S["comm"]) else None
            if c:
                for i, v in enumerate(c):
                    ct.write_store(i, v)
        for a in _S["acts"].get(str(r), {}).get(str(me), []):
            try:
                self.act(ct, a)
            except Exception as e:  # noqa: BLE001
                print("PUPPET_FAIL r%d id%d %s %s: %s" % (r, me, a, type(e).__name__, str(e)[:80]))

    def act(self, ct, a):
        k = a[0]
        if k == "move":
            d = _step(ct.get_position(), (a[1], a[2]))
            if d is None:
                raise ValueError("not a cardinal step")
            ct.move(d)
        elif k == "build":
            pos = Position(a[2], a[3])
            if a[1] in _DIRK:
                ct.build(_K[a[1]], pos, _D[a[4]])
            else:
                ct.build(_K[a[1]], pos)
        elif k == "spawn":
            ct.spawn_builder(Position(a[1], a[2]))
        elif k == "rotate":
            ct.rotate(_D[a[1]])
        elif k == "heal":
            ct.heal(Position(a[1], a[2]))
        elif k == "fire":
            ct.fire(Position(a[1], a[2]))
        elif k == "spike":
            p = ct.get_position()
            for d in (Direction.NORTH, Direction.NORTHEAST, Direction.EAST, Direction.SOUTHEAST, Direction.SOUTH,
                      Direction.SOUTHWEST, Direction.WEST, Direction.NORTHWEST):
                q = p.add(d)
                if ct.can_fire(q):
                    ct.fire(q)
                    return
            raise ValueError("spike cannot fire")
        elif k == "launch":
            ct.launch(Position(a[1], a[2]), Position(a[3], a[4]))
        elif k == "convert":
            ct.convert_ammo(a[1])
        elif k == "destroy":
            ct.destroy(Position(a[1], a[2]))
        elif k == "self_destruct":
            ct.self_destruct()
'''

MAIN_PLAIN = '''import puppet


class Player(puppet.Puppet):
    """Replays the recorded actions (tools/replay/branch.py)."""
'''

MAIN_REAL = '''import puppet
from %(module)s import Player as _Real

puppet.REAL = _Real


class Player(puppet.Puppet):
    """Replays the recorded actions up to UNTIL, then each unit runs %(module)s.Player (cold start)."""
'''


def write_puppet(script, team, out, until=None, real=None, real_entry="main.py"):
    """A bot folder at `out`: puppet.py, script.json and main.py. With `real` (a bot folder), its files are copied in and
    its entry module (real_entry, e.g. main.py) is renamed real_entry_.py so main.py can import its Player."""
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    module = None
    if real:
        for f in os.listdir(real):
            src = os.path.join(real, f)
            if f.endswith(".py") and os.path.isfile(src):
                dst = "real_entry_.py" if f == real_entry else f
                if f == "main.py" and f != real_entry:
                    continue
                shutil.copy(src, os.path.join(out, dst))
        module = "real_entry_"
    data = {"until": until, "team": team, "acts": script["teams"][team], "comm": script["comm"][team]}
    with open(os.path.join(out, "script.json"), "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    with open(os.path.join(out, "puppet.py"), "w") as fh:
        fh.write(PUPPET)
    with open(os.path.join(out, "main.py"), "w") as fh:
        fh.write(MAIN_REAL % {"module": module} if module else MAIN_PLAIN)
    return out


# ---------------------------------------------------------------- fidelity

ROW_KEYS = ("titanium", "titanium_collected", "voltium", "voltium_collected", "ammo", "units", "buildings", "core_hp")


def state_rows(path):
    """Per round, per team: decode.py's team numbers, plus the set of living entities (id, kind, x, y, hp, dir) and
    the store."""
    D = decode.decode(path, True)
    rp = decode.read_replay(path)
    out = []
    live = {}
    comm = {"A": None, "B": None}
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            k = next(iter(u))
            v = u[k]
            if k == "place_entity":
                e = v.get("entity", {})
                kind = _kind(e)
                sub = e.get(kind, {}) if kind else {}
                old = live.get(e.get("id", 0))
                live[e.get("id", 0)] = [kind, _xy(e.get("position")), e.get("hp", 0) if old is None else old[2],
                                        sub.get("direction"), "B" if e.get("team", 0) == 1 else "A"]
                if old is not None:
                    live[e.get("id", 0)][2] = old[2]
            elif k == "move_builder_bot":
                s = live.get(v.get("id", 0))
                if s:
                    s[1] = _xy(v.get("to"))
            elif k == "update_hp":
                s = live.get(v.get("id", 0))
                if s:
                    s[2] += v.get("delta", 0)
            elif k == "remove_entity":
                live.pop(v.get("id", 0), None)
            elif k == "update_players":
                for t, key in (("A", "a"), ("B", "b")):
                    p = v.get("players", {}).get(key)
                    if p is not None and "communication" in p:
                        comm[t] = tuple(x & 0xFFFFFFFF for x in p["communication"])
        row = {t: {k2: D["rounds"][r][t][k2] for k2 in ROW_KEYS} for t in "AB"}
        row["ents"] = {i: tuple(map(str, s)) for i, s in live.items()}
        row["comm"] = dict(comm)
        out.append(row)
    return out, D["result"]


def fidelity(server, local):
    """First round where the local replay's state differs from the server's, and what differs."""
    a, ra = state_rows(server)
    b, rb = state_rows(local)
    first = None
    diff = None
    for r in range(min(len(a), len(b))):
        x, y = a[r], b[r]
        d = []
        for t in "AB":
            for k in ROW_KEYS:
                if x[t][k] != y[t][k]:
                    d.append("%s.%s %s != %s" % (t, k, x[t][k], y[t][k]))
        if x["ents"] != y["ents"]:
            ka, kb = set(x["ents"]), set(y["ents"])
            only_a, only_b = sorted(ka - kb)[:3], sorted(kb - ka)[:3]
            ch = [i for i in ka & kb if x["ents"][i] != y["ents"][i]][:3]
            d.append("entities: server only %s, local only %s, changed %s" % (
                [(i, x["ents"][i]) for i in only_a], [(i, y["ents"][i]) for i in only_b],
                [(i, x["ents"][i], y["ents"][i]) for i in ch]))
        if x["comm"] != y["comm"]:
            d.append("store differs")
        if d:
            first, diff = r, d
            break
    return {"rounds_server": len(a), "rounds_local": len(b), "first_divergence": first, "diff": diff,
            "result_server": {k: ra[k] for k in ("winner", "win_condition", "turns")},
            "result_local": {k: rb[k] for k in ("winner", "win_condition", "turns")}}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s1 = sub.add_parser("script")
    s1.add_argument("replay")
    s1.add_argument("--out", required=True)
    s1.add_argument("--map")
    s1.add_argument("--opponent-id")
    s2 = sub.add_parser("puppet")
    s2.add_argument("script")
    s2.add_argument("--team", required=True, choices=("A", "B"))
    s2.add_argument("--out", required=True)
    s2.add_argument("--until", type=int)
    s2.add_argument("--real")
    s2.add_argument("--real-entry", default="main.py")
    s3 = sub.add_parser("fidelity")
    s3.add_argument("server")
    s3.add_argument("local")
    a = ap.parse_args()
    if a.cmd == "script":
        sc = build_script(a.replay, a.map, a.opponent_id)
        with open(a.out, "w") as fh:
            json.dump(sc, fh, separators=(",", ":"))
        print("wrote %s: turns %d, actions A %d B %d, unattributed %d, warnings %d" % (
            a.out, sc["turns"], sum(len(x) for d in sc["teams"]["A"].values() for x in d.values()),
            sum(len(x) for d in sc["teams"]["B"].values() for x in d.values()), sc["unattributed"], sc["n_warnings"]))
    elif a.cmd == "puppet":
        with open(a.script) as fh:
            sc = json.load(fh)
        print(write_puppet(sc, a.team, a.out, a.until, a.real, a.real_entry))
    else:
        print(json.dumps(fidelity(a.server, a.local), indent=1))


if __name__ == "__main__":
    main()
