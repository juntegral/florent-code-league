"""Turret code. v1 builds no turrets by default; this is here for candidate axes."""
from fcode import EntityType, Position


def _enemy_at(ct, p):
    me = ct.get_team()
    bid = ct.get_tile_builder_bot_id(p)
    if bid is None:
        bid = ct.get_tile_building_id(p)
    return bid is not None and ct.get_team(bid) != me


def spike_turn(ct):
    pos = ct.get_position()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            x = pos.x + dx
            y = pos.y + dy
            if x < 0 or y < 0 or x >= ct.get_map_width() or y >= ct.get_map_height():
                continue
            p = Position(x, y)
            if _enemy_at(ct, p) and ct.can_fire(p):
                ct.fire(p)
                return


def gunner_turn(ct):
    t = ct.get_gunner_target()
    if t is not None and _enemy_at(ct, t) and ct.can_fire(t):
        ct.fire(t)


def turret_turn(ct):
    et = ct.get_entity_type()
    if et == EntityType.SPIKE:
        spike_turn(ct)
    elif et == EntityType.GUNNER:
        gunner_turn(ct)
