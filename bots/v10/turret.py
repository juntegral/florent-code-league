"""Turret turns. Rule facts (rules/register.jsonl): a Sentinel hits only the tile it targets (R-SEN-01) and its
can_fire is True on an empty tile, where a shot still spends 10 ammo (R-SEN-02); turrets damage my own buildings
(R-TUR-01); a Gunner's line stops at the first building or bot (R-GUN-01); can_fire on a Launcher raises GameError
(R-LAU-01), so it is never called there. So every shot goes only at a tile that holds an enemy entity."""
from fcode import EntityType, Position

import comms

PRIO = {EntityType.CORE: 0, EntityType.SENTINEL: 1, EntityType.GUNNER: 1, EntityType.SPIKE: 2,
        EntityType.LAUNCHER: 2, EntityType.BUILDER_BOT: 3}


def enemy_at(ct, p, me):
    """(priority, kind) of the enemy entity on tile p, or None. Bots first: a shot at a tile hits its bot."""
    try:
        bid = ct.get_tile_builder_bot_id(p)
        if bid is not None and ct.get_team(bid) != me:
            return (3, EntityType.BUILDER_BOT)
        bid = ct.get_tile_building_id(p)
        if bid is not None and ct.get_team(bid) != me:
            et = ct.get_entity_type(bid)
            return (PRIO.get(et, 4), et)
    except Exception:
        return None
    return None


class TurretState:
    def __init__(self):
        self.tiles = None


def spike_turn(ct, st, cfg):
    me = ct.get_team()
    if st.tiles is None:
        st.tiles = ct.get_attackable_tiles()
    for p in st.tiles:
        if enemy_at(ct, p, me) is not None and ct.can_fire(p):
            ct.fire(p)
            return
    if cfg["spike"]["home_clear"]:
        # a strike costs no ammo (doc:1119) and removes the enemy mines on all 8 tiles (R-MIN-03), which the spike
        # cannot see (R-MIN-04, R-MIN-01): strike anyway, my own units are never hit
        for p in st.tiles:
            if ct.can_fire(p):
                ct.fire(p)
                return


def gunner_turn(ct, st):
    t = ct.get_gunner_target()
    if t is None:
        return
    if enemy_at(ct, t, ct.get_team()) is not None and ct.can_fire(t):
        ct.fire(t)


def sentinel_turn(ct, st, cfg):
    sq = comms.unpack_squad(ct.read_store(comms.S_SQUAD))
    if cfg["strike"]["hold_fire"] and not sq["fire"]:
        return
    if ct.get_global_ammo() < 10:
        return
    me = ct.get_team()
    if st.tiles is None:
        st.tiles = ct.get_attackable_tiles()
    best = None
    for p in st.tiles:
        e = enemy_at(ct, p, me)
        if e is not None and (best is None or e[0] < best[0]):
            best = (e[0], p)
            if e[0] == 0:
                break
    if best is not None and ct.can_fire(best[1]):
        ct.fire(best[1])


def turret_turn(ct, st, cfg):
    et = ct.get_entity_type()
    if et == EntityType.SPIKE:
        spike_turn(ct, st, cfg)
    elif et == EntityType.GUNNER:
        gunner_turn(ct, st)
    elif et == EntityType.SENTINEL:
        sentinel_turn(ct, st, cfg)
    # Launcher: nothing (can_fire would raise, R-LAU-01)
