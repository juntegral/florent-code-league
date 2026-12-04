"""Turret turns (docs/build-v16-2026-12-02.md 4.4).

Spike: strike whenever ready. A strike costs nothing, hits every enemy around (R-SPK-03) and clears hidden enemy mines on
the 8 tiles (R-MIN-03), so an idle strike is never wasted. Gunner / Sentinel: fire only at an enemy target.
Launcher: throw an adjacent enemy builder as far from our core as it can reach (a pit too wide to clear when there is one)."""
from fcode import EntityType, GameConstants, Position

import hop
import log
from comms import Board
from const import COUNTER_AMMO, D8, HARV_EVERY, N_THREAT, S_STANCE, S_THREAT0, TH_TURRET

# Option 3 "charge then dump" (user 2026-12-04 18:2x: "2번은 완전히 넣고 3번을 스위치로", a switch by the user's own
# exception to the no-switch rule): when our sustained fire cannot outrun the enemy core's heal, siege sentinels hold
# their core shots until the ammo in hand kills it through the heal of the dump, then fire it all (_charge).
CHARGE = False
_ST = {}                                      # sentinel id -> state (_track / _charge)


def _keep(ct, cost, core=None):
    """A shot at anything but an enemy turret would take the ammo under one counter-sentinel's kill (COUNTER_AMMO)
    once an enemy has been at our home (stance contact bit 20). Server v130/v139 losses to sentinel core kills
    (experiments/2026-12-04-weak/sentfront.txt): counter_sentinel waits on that ammo.
    The keep lapses (1) on a shot at the enemy core when the shots our ammo buys, kept ammo included, would kill it
    (HP <= ammo // SENTINEL_AMMO_COST * SENTINEL_DAMAGE), and (2) while no enemy turret is reported by our pieces (no
    fresh TH_TURRET threat word, the reports defense.counter_sentinel answers; age 3 as the core reads them): the
    reserve then has nothing to answer. Server v147 Fable B fano: ammo pinned at the kept 30 from r127 to r183 while
    the enemy core healed 66 -> 500 and Fable had no ammo turret before r312; v146 spent to 0 and killed the core
    (experiments/2026-12-04-v147diag/results.txt 1)."""
    try:
        contact = (ct.read_store(S_STANCE) >> 20) & 1
    except Exception:
        return False
    ammo = ct.get_global_ammo()
    if not contact or ammo - cost >= COUNTER_AMMO:
        return False
    if core is not None:
        try:
            hp = ct.get_hp(core)
        except Exception:
            hp = None
        if hp is not None and hp <= ammo // GameConstants.SENTINEL_AMMO_COST * GameConstants.SENTINEL_DAMAGE:
            log.dl(ct, "AMMO.keep_kill", ammo, hp)
            return False
    if not _turret_threat(ct):
        log.dl(ct, "AMMO.keep_idle", ammo)
        return False
    log.dl(ct, "AMMO.keep", ammo)
    return True


def _turret_threat(ct):
    """A fresh (age <= 3) enemy turret report in the team store's threat words (comms.Board.threats)."""
    try:
        r = ct.get_current_round()
        for k in range(N_THREAT):
            v = ct.read_store(S_THREAT0 + k)
            if (v & 7) == TH_TURRET and ((r - ((v >> 15) & 1023)) & 1023) <= 3:
                return True
    except Exception:
        return True                           # unreadable: keep the reserve
    return False


def turn(ct):
    t = ct.get_entity_type()
    if CHARGE and t == EntityType.SENTINEL:
        _track(ct)
    if not ct.can_act():
        return
    if t == EntityType.SPIKE:
        _spike(ct)
    elif t == EntityType.GUNNER:
        _gunner(ct)
    elif t == EntityType.SENTINEL:
        _sentinel(ct)
    elif t == EntityType.LAUNCHER:
        # every launcher we build is a hop launcher (hop.py: throws the builder that asked, destroys itself after the
        # throw or after 4 turns without a request); a defence launcher would need its own mark to be told apart
        if hop.launcher_turn(ct):
            return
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
                if get == ct.get_tile_building_id and ct.get_entity_type(e) in (EntityType.SENTINEL, EntityType.GUNNER) \
                        or not _keep(ct, GameConstants.GUNNER_AMMO_COST):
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
    if best is not None and bestv == 10 and CHARGE and _charge(ct, ct.get_tile_building_id(best)):
        return
    if best is not None and (bestv >= 12 or not _keep(ct, GameConstants.SENTINEL_AMMO_COST,
                                                       ct.get_tile_building_id(best) if bestv == 10 else None)):
        ct.fire(best)


def _track(ct):
    """Every round (before the cooldown check): the rise of our ammo + 2 x Voltium since the last round (the core
    converts the Voltium before the turrets move, so the Voltium alone reads 0: local fano A, inc=0.0), kept for
    2 * HARV_EVERY rounds (two stacks per harvester). Spending masks it, so it reads low while we fire."""
    st = _ST.setdefault(ct.get_id(), {"v": [], "hp": None, "dump": None})
    r = ct.get_current_round()
    try:
        R = ct.get_global_ammo() + 2 * ct.get_global_voltium()
        last = st.get("R")
        if last is not None and last[0] == r - 1:
            st["v"].append((r, max(0, R - last[1])))
        st["R"] = (r, R)
    except Exception:
        pass
    st["v"] = [x for x in st["v"] if r - x[0] < 2 * HARV_EVERY]


def _charge(ct, core):
    """CHARGE: True when this sentinel holds its shot at the enemy core. Only while the flow loses: SENTINEL_DAMAGE /
    SENTINEL_FIRE_COOLDOWN x min(our sentinels on its lines, ammo income in sentinels' burn) <= the heal bound
    (HEAL_AMOUNT x the healers: enemy builders on / beside its tiles, the core's HP rise per round seen by this
    sentinel, the siege builders' report comms.siege_heal), and while a full dump can outrun the heal. Then the shot
    waits until the ammo in hand (kept ammo included) >= SENTINEL_AMMO_COST x shots, shots = ceil((HP + heal x T) /
    SENTINEL_DAMAGE), T = SENTINEL_FIRE_COOLDOWN x ceil(shots / sentinels). The killing shot (HP within the shots the
    ammo buys, as _keep's AMMO.keep_kill) is never held; once dumping, it fires until the core is above its HP at the
    dump's start."""
    G = GameConstants
    if core is None:
        return False
    st = _ST.setdefault(ct.get_id(), {"v": [], "hp": None, "dump": None})
    r = ct.get_current_round()
    try:
        hp = ct.get_hp(core)
        cp = ct.get_position(core)
        me = ct.get_team()
        ammo = ct.get_global_ammo()
    except Exception:
        return False
    foot = {(cp.x + a, cp.y + b) for a in (0, 1) for b in (0, 1)}
    reach = set(foot)
    for (x, y) in foot:
        reach.update({(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)})
    healers, sents = 0, 0
    for u in ct.get_nearby_entities():
        try:
            et = ct.get_entity_type(u)
            if et == EntityType.BUILDER_BOT:
                p = ct.get_position(u)
                if ct.get_team(u) != me and (p.x, p.y) in reach:
                    healers += 1
            elif et == EntityType.SENTINEL and ct.get_team(u) == me:
                p = ct.get_position(u)
                for (x, y) in foot:
                    dx, dy = x - p.x, y - p.y
                    if (dx == 0 or dy == 0 or abs(dx) == abs(dy)) and max(abs(dx), abs(dy)) <= (4 if dx and dy else 5):
                        sents += 1
                        break
        except Exception:
            continue
    sents = max(1, sents)
    prev = st["hp"]
    if prev is not None and hp > prev[1] and r > prev[0]:
        healers = max(healers, -(-(hp - prev[1]) // ((r - prev[0]) * G.HEAL_AMOUNT)))
    st["hp"] = (r, hp)
    try:
        b = Board()
        b.read(ct)
        healers = max(healers, b.siege_heal(r))
    except Exception:
        pass
    heal = G.HEAL_AMOUNT * healers
    burn = G.SENTINEL_AMMO_COST / G.SENTINEL_FIRE_COOLDOWN          # ammo a round one sentinel spends
    income = sum(v for _, v in st["v"]) / (2 * HARV_EVERY)           # ammo a round (_track)
    rate = G.SENTINEL_DAMAGE / G.SENTINEL_FIRE_COOLDOWN              # damage a round one sentinel does
    d = st["dump"]
    if d is not None:
        if hp > d or ammo < G.SENTINEL_AMMO_COST:
            st["dump"] = None
        else:
            return False
    if hp <= ammo // G.SENTINEL_AMMO_COST * G.SENTINEL_DAMAGE:
        return False                          # the killing shot (keep_kill) is never held
    if heal == 0 or rate * min(sents, income / burn) > heal or rate * sents <= heal:
        return False                          # the flow wins, or even a full dump cannot outrun the heal
    shots = -(-hp // G.SENTINEL_DAMAGE)
    for _ in range(30):
        T = G.SENTINEL_FIRE_COOLDOWN * -(-shots // sents)
        nxt = -(-(hp + heal * T) // G.SENTINEL_DAMAGE)
        if nxt == shots:
            break
        shots = nxt
    need = G.SENTINEL_AMMO_COST * shots
    if ammo >= need:
        st["dump"] = hp
        log.dl(ct, "AMMO.dump", ammo, need, hp, "heal=%d" % heal, "s=%d" % sents, "inc=%.1f" % income)
        return False
    log.dl(ct, "AMMO.charge", ammo, need, hp, "heal=%d" % heal, "s=%d" % sents, "inc=%.1f" % income)
    return True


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
