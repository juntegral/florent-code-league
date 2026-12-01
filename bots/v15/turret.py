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
import lau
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
        self.lau_r0 = None        # v52 launcher (lau.launcher_turn): my first run, rounds with no enemy builder seen, throws
        self.lau_idle = 0
        self.sn_n = 0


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


def gun_rotate_cover(ct, st, cfg):
    """turret.rotate_cover (v49): turn only toward an enemy sentinel or gunner in my vision that no sentinel or gunner
    of mine in my vision has on its line (can_fire_from with its facing), the nearest first, while Ti >= 10 + a
    sentinel's price, at most once per 25 rounds. True when turned."""
    r = ct.get_current_round()
    if r - getattr(st, "rot_r", -100) < 25:
        return False
    try:
        if ct.get_global_resources() < 10 + ct.get_sentinel_cost():
            return False
        me = ct.get_team()
        p = ct.get_position()
        cur = ct.get_direction()
        mine = []
        foes = []
        myid = ct.get_id()
        for bid in ct.get_nearby_buildings():
            et = ct.get_entity_type(bid)
            if et not in (EntityType.SENTINEL, EntityType.GUNNER):
                continue
            if ct.get_team(bid) == me:
                if bid != myid:
                    mine.append((ct.get_position(bid), ct.get_direction(bid), et))
            else:
                q = ct.get_position(bid)
                foes.append(((q.x - p.x) ** 2 + (q.y - p.y) ** 2, q))
    except Exception:
        return False
    foes.sort(key=lambda z: z[0])
    for _, q in foes:
        try:
            if ct.can_fire_from(p, cur, EntityType.GUNNER, q):
                return False            # already on my line
            if any(ct.can_fire_from(mq, md, met, q) for mq, md, met in mine):
                continue
        except Exception:
            continue
        for dx, dy, d in D8:
            if d == cur:
                continue
            try:
                if ct.can_fire_from(p, d, EntityType.GUNNER, q) and ct.can_rotate(d):
                    ct.rotate(d)
                    st.rot_r = r
                    dl(cfg, ct, "turret.rotate", "cover", "turn %s on %d,%d" % (d, q.x, q.y))
                    return True
            except Exception:
                break
    return False


def gunner_turn(ct, st, cfg=None):
    t = ct.get_gunner_target()
    if t is None or enemy_at(ct, t, ct.get_team()) is None:
        if cfg is not None and cfg["turret"]["rotate_cover"] and gun_rotate_cover(ct, st, cfg):
            return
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


def _finisher(ct, st):
    """strike.finish (v49): the enemy core tiles on this sentinel's line ([Position], cached: a core does not move)."""
    if getattr(st, "fin", None) is None:
        out = []
        me = ct.get_team()
        try:
            for p in st.tiles:
                bid = ct.get_tile_building_id(p)
                if bid is not None and ct.get_team(bid) != me and ct.get_entity_type(bid) == EntityType.CORE:
                    out.append(p)
        except Exception:
            out = []
        st.fin = out
        st.fin_h = []
    return st.fin


def finish_turn(ct, st, cfg, fin, keep):
    """strike.finish (v49): a sentinel with an enemy core tile on its line. While the core lost no HP over the last 4
    rounds (healers keep up: 18 - 8b per 2 rounds, b healers) an enemy builder on my line beside the core is shot first
    (40 HP, 3 shots); else the core. keep: the ammo below which it does not fire (PREP / GO: 40, a home sentinel's
    three shots stay; FIRE: 10, the salvo's own)."""
    me = ct.get_team()
    r = ct.get_current_round()
    try:
        cid = ct.get_tile_building_id(fin[0])
        hp = ct.get_hp(cid) if cid is not None else None
    except Exception:
        hp = None
    if hp is None:
        st.fin = []             # the core is gone
        return False
    h = st.fin_h
    h.append((r, hp))
    while h and h[0][0] < r - 4:
        del h[0]
    if ct.get_global_ammo() < keep:
        return True
    stuck = len(h) >= 2 and h[0][0] <= r - 4 and hp >= h[0][1]
    target = None
    if stuck:
        xs = [p.x for p in fin]
        ys = [p.y for p in fin]
        for p in st.tiles:
            e = enemy_at(ct, p, me)
            if e is not None and e[1] == EntityType.BUILDER_BOT and \
                    min(max(abs(p.x - x), abs(p.y - y)) for x, y in zip(xs, ys)) <= 1:
                target = p
                break
    if target is None:
        target = fin[0]
    if ct.can_fire(target):
        ct.fire(target)
        if not getattr(st, "fin_dl", False):
            st.fin_dl = True
            dl(cfg, ct, "strike.finish", "fire", "core" if target is fin[0] else "healer", (target.x, target.y))
        return True
    return False


def sentinel_turn(ct, st, cfg):
    sq = comms.unpack_squad(ct.read_store(comms.S_SQUAD))
    if dec_strike.finish_on(cfg):
        if st.tiles is None:
            st.tiles = ct.get_attackable_tiles()
        fin = _finisher(ct, st)
        if fin:
            ph = comms.unpack_head(ct.read_store(comms.S_HEAD))[6]
            free = ph in (comms.PH_PREP, comms.PH_GO)
            if free or sq["fire"]:
                if finish_turn(ct, st, cfg, fin, 40 if free else 10):
                    return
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
    elif et == EntityType.LAUNCHER and (cfg["raid"]["ferry"] or cfg["lau"]["snatch"]):
        lau.launcher_turn(ct, st, cfg)      # v52 raid.ferry / lau.snatch (never can_fire: it would raise, R-LAU-01)
