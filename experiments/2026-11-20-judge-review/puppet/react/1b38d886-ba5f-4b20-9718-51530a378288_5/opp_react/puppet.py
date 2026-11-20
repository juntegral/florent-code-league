"""Puppet (tools/replay/branch.py): replays this team's recorded actions from script.json; from round UNTIL + 1 each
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
REACT_FROM = 24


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
        if REACT_FROM is not None and r > REACT_FROM and ct.get_entity_type() == EntityType.SPIKE:
            fired = any(a[0] == "spike" for a in _S["acts"].get(str(r), {}).get(str(me), []))
            if not fired:
                self.react_spike(ct)

    def react_spike(self, ct):
        team = ct.get_team()
        p = ct.get_position()
        for d in (Direction.NORTH, Direction.NORTHEAST, Direction.EAST, Direction.SOUTHEAST, Direction.SOUTH,
                  Direction.SOUTHWEST, Direction.WEST, Direction.NORTHWEST):
            q = p.add(d)
            enemy = False
            try:
                b = ct.get_tile_builder_bot_id(q)
                if b is not None and ct.get_team(b) != team:
                    enemy = True
                else:
                    b = ct.get_tile_building_id(q)
                    if b is not None and ct.get_team(b) != team:
                        enemy = True
            except Exception:  # noqa: BLE001
                enemy = False
            if enemy:
                try:
                    if ct.can_fire(q):
                        ct.fire(q)
                        print("PUPPET_REACT r%d id%d" % (ct.get_current_round(), ct.get_id()))
                except Exception as e:  # noqa: BLE001
                    print("PUPPET_REACT_FAIL %s" % type(e).__name__)
                return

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
