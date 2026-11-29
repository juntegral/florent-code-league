"""Race schedules (v61, race.sched; docs/build-v61-race-2026-11-29.md): on a race map with an observed build order for
our seat (race_sched_data.SCHEDS[map][our core position]), the core spawns and each builder moves, builds, destroys and
self-destructs as the best team did, round by round. An action that cannot be made waits (the order may run late, never
early); after STUCK rounds it is skipped. A race unit that sees an enemy unit (builder ENEMY_R2, core r^2 36) tells the
team (S_CTRL = DROP) and every race unit then plays on as a normal unit (fallback); with race.sched_fallback "end" so does the whole
team once the last order is done (the core sets DROP; a builder whose order is done waits for it or its death round). Marks (debug.mark): "race <map> core|b<k> r<round>" on the first turn, "race-drop ..." on a fallback.
v62 (docs/build-v62-race-opt-2026-11-29.md): ("q", r0, r1, x, y, keep) is a budgeted pulse: rebuild the harvester on
(x, y) every round r0..r1 while the stock stays at or above `keep` after paying."""
from fcode import Direction, EntityType, Position

import comms
from mapid_data import NAMES
from race_sched_data import SCHEDS
from race_open_data import OPENS

RACE_MODE = 7      # mapid.RACE_MODE: the head word tells the builders the map on a key two maps share
DROP = 0x7ACE0D20  # S_CTRL value: a race unit met the enemy; every race unit of the team plays on as a normal unit

STUCK = 25
ENEMY_R2 = 20
END_R = 990        # from this round a builder whose order is done builds harvesters on free adjacent ore


def seat_for(name, cx, cy):
    m = SCHEDS.get(name) or OPENS.get(name)
    if not m:
        return None
    return m.get((cx, cy))


def _expand(ops):
    out = []
    for a in ops:
        if a[0] == "p":
            for r in range(a[1], a[2] + 1):
                out.append(("d", r, a[3], a[4]))
                out.append(("b", r, "harvester", a[3], a[4], None))
        else:
            out.append(a)
    return out


def _enemy_near(ct, r2):
    me = ct.get_team()
    pos = ct.get_position()
    for i in ct.get_nearby_units():
        if ct.get_team(i) != me:
            p = ct.get_position(i)
            if (p.x - pos.x) ** 2 + (p.y - pos.y) ** 2 <= r2:
                return True
    return False


class RaceCore:
    def __init__(self, ct, cfg, seat, name, make_fallback):
        self.seat = seat
        self.name = name
        self.cfg = cfg
        self.make_fallback = make_fallback
        self.fb = None
        self.next = 0
        self.end = max([a[2] if a[0] in ("p", "q") else a[1] for ops in seat["ops"].values() for a in ops[-1:]], default=0)
        self.mark = cfg["debug"]["mark"]
        pos = ct.get_position()
        ns = NAMES.get((ct.get_map_width(), ct.get_map_height(), pos.x, pos.y), ())
        self.head = comms.pack_head(pos.x, pos.y, 0, RACE_MODE, 0, ns.index(name) if name in ns else 0, 0)
        if self.mark:
            print("race %s core r%d src=%s" % (name, ct.get_current_round(), seat["src"]))

    def turn(self, ct):
        if self.fb is not None:
            self.fb.turn(ct)
            return
        r = ct.get_current_round()
        ct.write_store(comms.S_HEAD, self.head)
        sp = self.seat["spawns"]
        if self.next < len(sp) and sp[self.next][0] <= r:
            _, x, y = sp[self.next]
            p = Position(x, y)
            if ct.can_spawn(p):
                ct.spawn_builder(p)
                self.next += 1
        cap = self.cfg["race"]["sched_cap"]
        if cap and r > cap:
            ct.write_store(comms.S_CTRL, DROP)
            if self.mark:
                print("race-drop %s core r%d cap" % (self.name, r))
            self.fb = self.make_fallback(ct)
            return
        fbm = self.cfg["race"]["sched_fallback"]
        if fbm and (ct.read_store(comms.S_CTRL) == DROP or _enemy_near(ct, 36)
                    or (fbm == "end" and r > self.end and self.next >= len(sp))):
            if self.mark:
                print("race-drop %s core r%d %s" % (self.name, r, "end" if r > self.end else "enemy"))
            ct.write_store(comms.S_CTRL, DROP)
            self.fb = self.make_fallback(ct)


class RaceBuilder:
    def __init__(self, ct, cfg, seat, name, make_fallback):
        r = ct.get_current_round()
        pos = ct.get_position()
        best = None
        for k, (sr, x, y) in enumerate(seat["spawns"]):
            if (x, y) == (pos.x, pos.y) and sr <= r and (best is None or sr > seat["spawns"][best][0]):
                best = k
        self.k = best
        self.cfg = cfg
        self.name = name
        self.make_fallback = make_fallback
        self.fb = None
        self.ops = _expand(seat["ops"].get(best, [])) if best is not None else []
        self.death = seat["deaths"][best] if best is not None else None
        self.i = 0
        self.stuck = 0
        self.mark = cfg["debug"]["mark"]
        if self.mark:
            print("race %s b%s r%d" % (name, best, r))
        if best is None:
            self.drop(ct, "unmatched")

    def drop(self, ct, why):
        if self.mark:
            print("race-drop %s b%s r%d %s i=%d/%d" % (self.name, self.k, ct.get_current_round(), why, self.i, len(self.ops)))
        self.fb = self.make_fallback(ct)

    def turn(self, ct):
        if self.fb is not None:
            self.fb.turn(ct)
            return
        r = ct.get_current_round()
        ops = self.ops
        n = len(ops)
        cap = self.cfg["race"]["sched_cap"]
        fbm = self.cfg["race"]["sched_fallback"]
        hold = self.cfg["race"]["sched_hold"]
        done_end = hold and fbm == "end" and self.i >= n and self.death is None
        if hold and fbm and r <= hold and not (cap and r > cap) and not done_end:
            # v63 (race.sched_hold, docs/build-v62-race-opt-2026-11-29.md, gotland): up to round `hold` an enemy seen
            # ends the core's order only (DROP); the builder keeps its own order
            if _enemy_near(ct, ENEMY_R2):
                ct.write_store(comms.S_CTRL, DROP)
        elif (cap and r > cap) or (fbm and (ct.read_store(comms.S_CTRL) == DROP or _enemy_near(ct, ENEMY_R2)
                                            or done_end)):
            ct.write_store(comms.S_CTRL, DROP)
            self.drop(ct, "enemy" if self.i < n else "end")
            self.fb.turn(ct)
            return
        if self.i >= n:
            if self.death is not None and r >= self.death:
                ct.self_destruct()
                return
            if r >= END_R:
                # the order is done in the last rounds: a harvester on a free adjacent ore is one more harvester for the
                # second tiebreak (doc:21) when the titanium ties (the same order on both sides)
                pos = ct.get_position()
                W, H = ct.get_map_width(), ct.get_map_height()
                for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                    x, y = pos.x + dx, pos.y + dy
                    if not (0 <= x < W and 0 <= y < H):
                        continue
                    p = Position(x, y)
                    if ct.can_build_harvester(p):
                        ct.build_harvester(p)
                        if self.mark:
                            print("race-end %s b%s r%d harvester %d,%d" % (self.name, self.k, r, p.x, p.y))
                        break
            return
        acted = False
        while self.i < n and ops[self.i][1] <= r:
            a = ops[self.i]
            op = a[0]
            ok = False
            if op == "d":
                p = Position(a[2], a[3])
                if ct.can_destroy(p):
                    ct.destroy(p)
                    ok = True
                elif ct.get_tile_building_id(p) is None:
                    ok = True
            elif acted:
                break
            elif op == "q":
                # budgeted pulse (v62): every round r0..r1, destroy and rebuild the harvester on (x, y) only when the
                # stock keeps `keep` after paying (no destroyed harvester left waiting for titanium); a free tile is
                # rebuilt the same way
                if r > a[2]:
                    ok = True
                else:
                    p = Position(a[3], a[4])
                    if ct.get_global_resources() >= ct.get_harvester_cost() + a[5]:
                        bid = ct.get_tile_building_id(p)
                        if bid is not None and ct.can_destroy(p) and ct.get_entity_type(bid) == EntityType.HARVESTER:
                            ct.destroy(p)
                            bid = None
                        if bid is None and ct.can_build_harvester(p):
                            ct.build_harvester(p)
                    break
            elif op == "m":
                pos = ct.get_position()
                if (pos.x, pos.y) == (a[2], a[3]):
                    ok = True
                elif abs(pos.x - a[2]) + abs(pos.y - a[3]) == 1:
                    d = pos.direction_to(Position(a[2], a[3]))
                    if ct.can_move(d):
                        ct.move(d)
                        ok = acted = True
            else:
                p = Position(a[3], a[4])
                et = EntityType(a[2])
                ex = Direction(a[5]) if a[5] else None
                if ct.can_build(et, p, ex):
                    ct.build(et, p, ex)
                    ok = acted = True
            if ok:
                self.i += 1
                self.stuck = 0
                continue
            self.stuck += 1
            if self.stuck > STUCK:
                self.i += 1
                self.stuck = 0
            break


def make_unit(ct, cfg, make_fallback):
    """A race unit for this map and seat, or None (race.sched off, or no order for this seat). Called on the unit's
    first turn."""
    name = cfg["race"]["sched"]
    if not name:
        return None
    et = ct.get_entity_type()
    if et == EntityType.CORE:
        pos = ct.get_position()
        seat = seat_for(name, pos.x, pos.y)
        return RaceCore(ct, cfg, seat, name, make_fallback) if seat else None
    if et != EntityType.BUILDER_BOT:
        return None
    me = ct.get_team()
    for i in ct.get_nearby_buildings():
        if ct.get_entity_type(i) == EntityType.CORE and ct.get_team(i) == me:
            p = ct.get_position(i)
            seat = seat_for(name, p.x, p.y)
            return RaceBuilder(ct, cfg, seat, name, make_fallback) if seat else None
    return None
