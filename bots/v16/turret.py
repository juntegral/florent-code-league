"""Turret turns (docs/build-v16-2026-12-02.md 4.4).

Spike: strike whenever ready. A strike costs nothing, hits every enemy around (R-SPK-03) and clears hidden enemy mines on
the 8 tiles (R-MIN-03), so an idle strike is never wasted. Gunner / Sentinel: fire only at an enemy target.
Launcher: throw an adjacent enemy builder as far from our core as it can reach (a pit too wide to clear when there is one)."""
from fcode import EntityType, Position

from const import D8

# defence domain switch (docs/build-v16-2026-12-02.md 7): 0 = off
AMMO_FLOOR = 0


def turn(ct):
    t = ct.get_entity_type()
    if not ct.can_act():
        return
    if t == EntityType.SPIKE:
        _spike(ct)
    elif t == EntityType.GUNNER:
        _gunner(ct)
    elif t == EntityType.SENTINEL:
        _sentinel(ct)
    elif t == EntityType.LAUNCHER:
        _launcher(ct)


def _spike(ct):
    p = ct.get_position()
    me = ct.get_team()
    best = None
    for dx, dy in D8:
        q = Position(p.x + dx, p.y + dy)
        try:
            b = ct.get_tile_builder_bot_id(q)
            if b is not None and ct.get_team(b) != me:
                best = q
                break
            if best is None:
                bb = ct.get_tile_building_id(q)
                if bb is not None and ct.get_team(bb) != me:
                    best = q
        except Exception:
            continue
    if best is None:
        # no enemy seen: strike anyway (clears hidden mines), any in-bounds neighbour
        W, H = ct.get_map_width(), ct.get_map_height()
        for dx, dy in D8:
            if 0 <= p.x + dx < W and 0 <= p.y + dy < H:
                best = Position(p.x + dx, p.y + dy)
                break
    if best is not None and ct.can_fire(best):
        ct.fire(best)


def _gunner(ct):
    try:
        t = ct.get_gunner_target()
    except Exception:
        return
    if t is None:
        return
    me = ct.get_team()
    for get in (ct.get_tile_builder_bot_id, ct.get_tile_building_id):
        try:
            e = get(t)
        except Exception:
            e = None
        if e is not None:
            if ct.get_team(e) != me and ct.can_fire(t):
                ct.fire(t)
            return


def _sentinel(ct):
    me = ct.get_team()
    best, bestv = None, -1
    for q in ct.get_attackable_tiles():
        try:
            b = ct.get_tile_builder_bot_id(q)
            bb = ct.get_tile_building_id(q)
        except Exception:
            continue
        v = -1
        if bb is not None and ct.get_team(bb) != me:
            et = ct.get_entity_type(bb)
            # an enemy gunner / sentinel in our line shoots back: it goes first (dev b201: an enemy gunner killed our
            # siege sentinel at r95-120 while it fired at the core)
            v = 12 if et in (EntityType.SENTINEL, EntityType.GUNNER) else 10 if et == EntityType.CORE \
                else 6 if et == EntityType.SPIKE else 4
        if b is not None and ct.get_team(b) != me:
            v = max(v, 8)
        if v > bestv and ct.can_fire(q):
            best, bestv = q, v
    if best is not None:
        # ammo floor: below AMMO_FLOOR only turrets shoot (an enemy sentinel / gunner); the siege's core shots and the
        # rest wait, so a counter-sentinel at home still has ammo (loss log e41: 13 losses with ammo 0 when the first
        # enemy sentinel reached our core line)
        if AMMO_FLOOR and bestv < 12 and ct.get_global_ammo() < AMMO_FLOOR:
            return
        ct.fire(best)


def _launcher(ct):
    p = ct.get_position()
    me = ct.get_team()
    W, H = ct.get_map_width(), ct.get_map_height()
    for dx, dy in D8:
        q = Position(p.x + dx, p.y + dy)
        if not (0 <= q.x < W and 0 <= q.y < H):
            continue
        try:
            b = ct.get_tile_builder_bot_id(q)
        except Exception:
            continue
        if b is None or ct.get_team(b) == me:
            continue
        # throw it to the reachable tile farthest from this launcher
        best, bd = None, -1
        for t in ct.get_nearby_tiles(26):
            d = (t.x - p.x) ** 2 + (t.y - p.y) ** 2
            if d > bd:
                try:
                    if ct.can_launch(q, t):
                        best, bd = t, d
                except Exception:
                    continue
        if best is not None:
            ct.launch(q, best)
            return
