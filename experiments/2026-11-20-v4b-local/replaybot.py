"""Scratch validator: plays a schedule JSON (env SCHED path) for our team. Mirror with env MIRROR=1 (x -> W-1-x)."""
import json, os, sys
from fcode import Direction, EntityType, Position

S = json.load(open(os.environ["SCHED"]))
MIR = os.environ.get("MIRROR") == "1"
DIR = {"north": Direction.NORTH, "south": Direction.SOUTH, "east": Direction.EAST, "west": Direction.WEST}
FLIP = {"east": "west", "west": "east", "north": "north", "south": "south", None: None}


class Player:
    def __init__(self):
        self.k = None
        self.acts = None
        self.fails = 0

    def tf(self, ct, x, y):
        return (ct.get_map_width() - 1 - x, y) if MIR else (x, y)

    def run(self, ct):
        try:
            r = ct.get_current_round()
            if ct.get_entity_type() == EntityType.CORE:
                for i, (sr, x, y) in enumerate(S["spawns"]):
                    if sr == r:
                        p = Position(*self.tf(ct, x, y))
                        if ct.can_spawn(p):
                            ct.spawn_builder(p)
                        else:
                            print("FAIL spawn", r, p, file=sys.stderr)
                return
            if self.k is None:
                for i, (sr, x, y) in enumerate(S["spawns"]):
                    if sr == r - 1:
                        self.k = i
                self.acts = {}
                for a in S["sched"][str(self.k)]:
                    self.acts.setdefault(a[0], []).append(a)
            if S["deaths"][self.k] is not None and r == S["deaths"][self.k]:
                ct.self_destruct()
                return
            for a in self.acts.get(r, []):
                if a[1] == "d":
                    p = Position(*self.tf(ct, a[2], a[3]))
                    if ct.can_destroy(p):
                        ct.destroy(p)
                    else:
                        print("FAIL destroy", r, self.k, a, file=sys.stderr)
                elif a[1] == "b":
                    p = Position(*self.tf(ct, a[3], a[4]))
                    kind = a[2]
                    if kind == "conveyor":
                        d = DIR[FLIP[a[5]] if MIR else a[5]]
                        ok = ct.can_build_conveyor(p, d)
                        if ok:
                            ct.build_conveyor(p, d)
                    elif kind == "harvester":
                        ok = ct.can_build_harvester(p)
                        if ok:
                            ct.build_harvester(p)
                    else:
                        ok = False
                    if not ok:
                        print("FAIL build", r, self.k, a, ct.get_global_resources(), file=sys.stderr)
                elif a[1] == "m":
                    pos = ct.get_position()
                    tx, ty = self.tf(ct, a[2], a[3])
                    d = pos.cardinal_direction_to(Position(tx, ty))
                    if (tx, ty) != (pos.x, pos.y):
                        if ct.can_move(d):
                            ct.move(d)
                        else:
                            print("FAIL move", r, self.k, a, file=sys.stderr)
        except Exception as e:
            print("EXC", type(e).__name__, e, file=sys.stderr)
