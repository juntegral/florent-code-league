"""Turret turns. Rule facts (rules/register.jsonl): a Sentinel hits only the tile it targets (R-SEN-01) and its
can_fire is True on an empty tile, where a shot still spends 10 ammo (R-SEN-02); turrets damage my own buildings
(R-TUR-01); a Gunner's line stops at the first building or bot (R-GUN-01); can_fire on a Launcher raises GameError
(R-LAU-01), so it is never called there. So every shot goes only at a tile that holds an enemy entity."""
import sys

from fcode import EntityType, Position

import answer
import comms
import dec_strike
import defend
from run_dlog import dl

from params import D8, PRIO  # noqa: E402 (params.py world_rules)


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
        self.hold = None          # turret.hold (gunner): {"id", "et", "hps", "stop", "stop_hp"}


def spike_turn(ct, st):
    me = ct.get_team()
    if st.tiles is None:
        st.tiles = ct.get_attackable_tiles()
    for p in st.tiles:
        if enemy_at(ct, p, me) is not None and ct.can_fire(p):
            ct.fire(p)
            return


def gun_blocked_log(ct, t):
    """debug.log only (package 2, R-MIN-10, docs/selection-argument-11.md 12.3, 13.5): my gunner's line stops at my own
    mine on tile t; when the first bot or building behind it on the line (within the gunner's attackable tiles) is an
    enemy's, one stderr line `DL pkg2 gun_blocked r<round> t u<id> <gx>,<gy> mine=<x>,<y> enemy=<x>,<y> kind=<kind>`.
    Reads only; changes nothing."""
    try:
        me = ct.get_team()
        bid = ct.get_tile_building_id(t)
        if bid is None or ct.get_team(bid) != me or ct.get_entity_type(bid) != EntityType.MINE:
            return
        p = ct.get_position()
        dx = (t.x > p.x) - (t.x < p.x)
        dy = (t.y > p.y) - (t.y < p.y)
        line = set((q.x, q.y) for q in ct.get_attackable_tiles())
        x, y = t.x, t.y
        while True:
            x += dx
            y += dy
            if (x, y) not in line:
                return
            q = Position(x, y)
            o = ct.get_tile_builder_bot_id(q)
            if o is None:
                o = ct.get_tile_building_id(q)
            if o is None:
                continue
            if ct.get_team(o) != me:
                print("DL pkg2 gun_blocked r%d t u%d %d,%d mine=%d,%d enemy=%d,%d kind=%s" % (
                    ct.get_current_round(), ct.get_id(), p.x, p.y, t.x, t.y, x, y, ct.get_entity_type(o).value),
                    file=sys.stderr)
                # package 4 (argument 13 12.8 (나3), 12.10 9): the same fact under the K1 name (with chain.ring off every
                # mine of mine is a K1 cover mine)
                print("DL pkg4 gun_blocked r%d t u%d %d,%d t=%d,%d mine=%d,%d kind=%s" % (
                    ct.get_current_round(), ct.get_id(), t.x, t.y, x, y, t.x, t.y, ct.get_entity_type(o).value),
                    file=sys.stderr)
            return
    except Exception:
        return


_ROT_KIND = {EntityType.SENTINEL: 0, EntityType.GUNNER: 1, EntityType.SPIKE: 2, EntityType.LAUNCHER: 3}


def gun_rotate(ct, cfg):
    """turret.rotate (v45, docs/build-v45-2026-11-29.md): my facing line holds no enemy; turn to the line on which an
    enemy turret in my vision is the first target (can_fire_from: the line stops at the first bot or building, R-GUN-01),
    sentinels first, then the nearest. 10 Ti a turn (doc:1147); the shot comes the next round. True when turned."""
    me = ct.get_team()
    p = ct.get_position()
    cur = ct.get_direction()
    best = None
    try:
        ids = ct.get_nearby_buildings()
    except Exception:
        return False
    for bid in ids:
        try:
            if ct.get_team(bid) == me:
                continue
            k = _ROT_KIND.get(ct.get_entity_type(bid))
            if k is None:
                continue
            q = ct.get_position(bid)
        except Exception:
            continue
        key = (k, (q.x - p.x) ** 2 + (q.y - p.y) ** 2)
        if best is not None and key >= best[0]:
            continue
        for dx, dy, d in D8:
            if d == cur:
                continue
            try:
                if ct.can_fire_from(p, d, EntityType.GUNNER, q):
                    best = (key, d, q)
                    break
            except Exception:
                break
    if best is None:
        return False
    d = best[1]
    try:
        if not ct.can_rotate(d):
            return False
        ct.rotate(d)
    except Exception:
        return False
    dl(cfg, ct, "turret.rotate", "turn", "turn %s on %d,%d" % (d, best[2].x, best[2].y))
    return True


def gunner_turn(ct, st, cfg=None):
    t = ct.get_gunner_target()
    if t is None or enemy_at(ct, t, ct.get_team()) is None:
        if cfg is not None and cfg["turret"]["rotate"] and gun_rotate(ct, cfg):
            return
    if t is None:
        return
    if cfg is not None and cfg["debug"]["log"]:
        gun_blocked_log(ct, t)
    e = enemy_at(ct, t, ct.get_team())
    if e is None:
        return
    if cfg is not None and cfg["turret"]["hold"] and e[1] != EntityType.BUILDER_BOT and not hold_ok(ct, st, t, e[1], cfg):
        return
    if ct.can_fire(t):
        ct.fire(t)
        if st.hold is not None and st.hold.get("pending") is not None:
            st.hold["hps"].append(st.hold["pending"])
            st.hold["pending"] = None


def hold_ok(ct, st, t, et, cfg=None):
    """turret.hold (docs/selection-argument-3.md 5.2): may this gunner shoot the building on tile t this round?
    Two shots in a row (two consecutive rounds) at the same building (7 each, doc:1080) after which its HP is not below
    what it was before the first of them mean the heals of those two rounds were >= 14, so >= 2 healers (+4 each, R-HEAL-01): a gunner's net is
    then <= 7 - 8 < 0 and it can never remove it. Stop; shoot again when the target changes, when its HP falls below the
    HP at the stop (something else is wearing it: a spike's 3 a round plus a gunner's 7 beat two healers' 8), or after the
    gun clock (answer.gun_clock: 5-7 rounds), when two shots measure again. A bot on the tile takes the shot instead of
    the building, so the rule is not used then (gunner_turn)."""
    try:
        bid = ct.get_tile_building_id(t)
        hp = ct.get_hp(bid) if bid is not None else None
    except Exception:
        return True
    if hp is None:
        return True
    r = ct.get_current_round()
    h = st.hold
    if h is None or h["id"] != bid:
        h = st.hold = {"id": bid, "et": et, "hps": [], "stop": None, "stop_hp": None, "pending": None}
    if not hasattr(st, "stats"):
        st.stats = {"hold_stops": 0, "hold_resumes": 0, "hold_rounds": 0}
    if h["stop"] is not None:
        if hp < h["stop_hp"] or r - h["stop"] >= answer.gun_clock(et):
            h["stop"] = None
            h["stop_hp"] = None
            h["hps"] = []
            st.stats["hold_resumes"] += 1
            dl(cfg, ct, "turret.fire", "hold", "hold_end")
        else:
            st.stats["hold_rounds"] += 1
            return False
    hs = h["hps"]
    if len(hs) >= 2 and hs[-1][0] == r - 1 and hs[-2][0] == r - 2 and hp >= hs[-2][1]:
        h["stop"] = r
        h["stop_hp"] = hp
        h["hps"] = []
        st.stats["hold_stops"] += 1
        st.stats["hold_rounds"] += 1
        dl(cfg, ct, "turret.fire", "hold", "hold_start")
        return False
    h["pending"] = (r, hp)       # round and HP before this shot; kept in hps only if the shot is made
    if len(hs) > 2:
        del hs[0]
    return True


def sentinel_turn(ct, st, cfg):
    sq = comms.unpack_squad(ct.read_store(comms.S_SQUAD))
    if dec_strike.holds_fire(cfg) and not sq["fire"] and not defend.home_fire(cfg, ct):
        return                  # (defense.rush: a home sentinel answers the rush, it does not wait for the salvo)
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
        spike_turn(ct, st)
    elif et == EntityType.GUNNER:
        gunner_turn(ct, st, cfg)
    elif et == EntityType.SENTINEL:
        sentinel_turn(ct, st, cfg)
    # Launcher: nothing (can_fire would raise, R-LAU-01)
