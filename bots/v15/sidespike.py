"""side.spike (v130, docs/build-v130-side-spike-2026-12-02.md): a spike of mine on the tile that strikes BOTH an enemy
builder posted beside its own spike on my side AND that spike, built and healed from a stand out of the enemy spike's
reach.

Why (source: user, docs/RULINGS.md 2026-12-02 00:2x UTC, replay a602e411 g6 sognefjord A): TF parks a builder on my
side beside a spike of its own and heals that spike until the builder dies, stalling my lines while it strikes them
("sacrifice"); e.g. its builder at (8,9) built a spike at (7,9) and later stood (8,10). The user's answer: my spike on a
side tile that hits the builder and its spike at once ((7,10) or (7,8) there), then my builders on tiles NOT beside the
enemy spike. Engine facts (fcode GameConstants, docs/florent-docs.md Spike / Heal): a spike hits every enemy on its 8
neighbours for 12 every 4 rounds, a bot on a tile taking the hit there (R-SPK-01, R-SPK-03); a builder heals +4 for 1 Ti
only an orthogonal neighbour, never its own tile (R-HEAL-01). So the posted builder (40 HP) cannot mend itself: 4 strikes,
13 rounds from my build; its spike takes 12 per 4 rounds against its +16, and goes in 4 more strikes once the builder is
gone; the enemy spike strikes my spike (12 per 4 against my healer's +16) but not my healer, who stands at Chebyshev 2
from it. What my base did instead (decoded server games, experiments/2026-12-02-v130-side-spike/pattern.py): unspike's
spot beside the enemy spike only, a heal duel both sides keep up (a602e411 g6: 328 rounds, 125 enemy heals, 99 mine).

What (a home builder, not the raider, not in the squad, not on an economy map; branch after the core heal and
mines.react / land.intercept, before guard.zone and unspike):
  pair   an enemy builder B I see (or a lingering one on the track.share board) on the same tile as in my last turn,
         Chebyshev 1 from a known enemy spike S (mem.eturrets) that is within r2 of my core corner and on my side
         (Chebyshev to my core block < to the enemy's), with no spike of mine reaching B, no friendly builder I see
         nearer to B, and S not given up by me.
  tile   T with Chebyshev 1 to B and to S, free (spikes.spot_ok, not ore), not a line tile of mine (zguard._line_keep /
         _outlet_cut, the v117 line-safe set: planned jobs, lost conveyors, line tips, core entrances, a harvester's
         last outlet), with a stand (orthogonal neighbour) out of
         reach of every known enemy spike (spikes.stands). Order: a spike of mine already there; the fewest heal tiles of
         S (its orthogonal neighbours a builder can stand on: a heal reaches only those) left out of my spikes' reach -
         a T orthogonal to S fills one and reaches two more, which is the user's (7,10) / (7,8); a T diagonal to B (B
         builds only on its orthogonal tiles); the shortest walk to a stand; the fewest enemy spikes beside T.
  act    one builder a target (a nearer friend I see takes it, DL side.spike end why=friend; a spike of mine that
         already reaches B and S ends it, why=answered); walk to the stand, build when the stock keeps `keep` after the spike; then from the stand heal the most hurt
         spike of mine beside S (HEAL_HP short) while S stands. If an enemy builder I see stands on a heal tile of S that
         no spike of mine reaches (it stepped to the far side: TF, server 0b12a70d g4 hallands B r45-r97), one more spike
         beside it and S (MAX_N = 2 a target: two on opposite orthogonal sides reach all four heal tiles). The target
         ends when S is gone (DL side.spike end why=gone), my spike is lost, no spike went up within `wait` rounds, or
         `clock` rounds after my last build (S then given up for `clock` rounds).
Marks: DL side.spike take (the pair) / build (T, with B and S) / end (why) / hit (B gone while my spike stood beside
it: the posted builder died or left).
Setting: side.spike = (r2, keep, wait, clock[, my core tile: that seat only]) or False."""
from fcode import EntityType, Position

import spikes
import reconnect
import zguard
from mapmem import K_CONV, K_MINE, K_SPLIT, K_TUR
from params import HEAL_HP
from run_dlog import dl


def _cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def _xy(W, g):
    return (g % W, g // W)


def _friend_nearer(ct, me_id, me_team, here, B):
    md = abs(here[0] - B[0]) + abs(here[1] - B[1])
    try:
        for u in ct.get_nearby_units():
            if u == me_id or ct.get_team(u) != me_team or ct.get_entity_type(u) != EntityType.BUILDER_BOT:
                continue
            p = ct.get_position(u)
            d = abs(p.x - B[0]) + abs(p.y - B[1])
            if d < md or (d == md and u < me_id):
                return True
    except Exception:
        return False
    return False


N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
MAX_N = 2            # spikes per target: one orthogonal to S reaches 3 of its 4 heal tiles, two on opposite sides all 4


def heal_tiles(b, S):
    """The orthogonal neighbours of enemy spike S an enemy builder can stand on to heal it (R-HEAL-01: orthogonal only),
    as far as my map knows: not wall / pit, and free or a conveyor / splitter / mine (a builder stands on those)."""
    mem = b.mem
    W, H = b.W, b.H
    out = []
    for dx, dy in N4:
        x, y = S[0] + dx, S[1] + dy
        if 0 <= x < W and 0 <= y < H:
            v = y * W + x
            if mem.env[v] in (2, 5):
                continue
            if mem.bkind[v] in (0, K_CONV, K_SPLIT, K_MINE):
                out.append((x, y))
    return out


def _mine_spikes(mem, W):
    return [_xy(W, g) for g, et in mem.myturrets.items() if et == EntityType.SPIKE]


def uncovered(b, S, extra=None):
    """S's heal tiles out of reach of every spike of mine (and of `extra`, a tile about to get one, which also fills it)."""
    W = b.W
    ms = _mine_spikes(b.mem, W)
    if extra is not None:
        ms.append(extra)
    return [t for t in heal_tiles(b, S) if t != extra and not any(_cheb(t, m) <= 1 for m in ms)]


def _tile(b, B, S, sp, bad, here):
    """(T, stands) for my spike beside both B and S, or None. Order: a spike of mine already there; then the fewest heal
    tiles of S left out of my spikes' reach (a tile orthogonal to S fills one heal tile and reaches two more: the user's
    (7,10) / (7,8) for B (8,9), S (7,9)); then a tile diagonal to B (B builds only on its orthogonal tiles); then the
    shortest walk to a stand; then the fewest enemy spikes beside it."""
    mem = b.mem
    W, H = b.W, b.H
    en = mem.enemy_guess(b.core_xy())
    keep_t = zguard._line_keep(b, b.core_xy())   # v117 line-safe tiles: my planned jobs, lost conveyors, line tips,
    best = None                                  # core entrances (and below, a harvester's last outlet)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            x, y = B[0] + dx, B[1] + dy
            if not (dx or dy) or not (0 <= x < W and 0 <= y < H) or (x, y) == S or _cheb((x, y), S) > 1:
                continue
            g = y * W + x
            if g in bad:
                continue
            mine = mem.myturrets.get(g) == EntityType.SPIKE
            if not mine and (not spikes.spot_ok(b, g, en) or mem.env[g] in (3, 4)):
                continue
            if not mine and reconnect.seals(b, getattr(b, "ct", None), g):
                continue            # reconnect.seal (v135): my spike here would shut a builder's walk near my core
            if not mine and (g in keep_t or zguard._outlet_cut(b, x, y)):
                b.stats["ss_lineskip"] = b.stats.get("ss_lineskip", 0) + 1
                continue
            sd = [v for v in spikes.stands(b, g, sp) if _xy(W, v) != B]
            if not sd:
                continue
            d = min(abs(v % W - here[0]) + abs(v // W - here[1]) for v in sd)
            ne = sum(1 for t in sp if _cheb(_xy(W, t), (x, y)) <= 1)
            key = (0 if mine else 1, len(uncovered(b, S, (x, y))), 0 if dx and dy else 1, d, ne, g)
            if best is None or key < best[0]:
                best = (key, g, sd)
    if best is None:
        return None
    return best[1], best[2]


def _end(b, ct, r, why, give_up):
    ss = b.ss
    if ss is not None:
        if give_up:
            b.ss_bad[ss["S"]] = r + b.ss_cfg[3]
        dl(b.cfg, ct, "side.spike", "end", "why=%s S=%d,%d" % ((why,) + _xy(b.W, ss["S"])), _xy(b.W, ss["S"]), b)
    b.ss = None
    b.path = None


def _pairs(b, ct, r, sp):
    """[(B, S)] posted pairs for a new target, nearest B first."""
    cfg = b.ss_cfg
    c = b.core_xy()
    W = b.W
    me = ct.get_team()
    own = set()
    try:
        for u in ct.get_nearby_units():
            if ct.get_team(u) != me and ct.get_entity_type(u) == EntityType.BUILDER_BOT:
                q = ct.get_position(u)
                own.add((q.x, q.y))
    except Exception:
        return []
    prev = b.ss_prev if b.ss_prev_r == r - 1 else set()
    b.ss_prev = own
    b.ss_prev_r = r
    posted = [q for q in own if q in prev]
    if b.trk_cfg:
        import foetrack
        for e in foetrack.foes(b, r):
            q = e["p"]
            if q not in own and foetrack.held(b, e) and foetrack.lingered(e) and not ct.is_in_vision(Position(q[0], q[1])):
                posted.append(q)
    if not posted:
        return []
    mem = b.mem
    en = mem.enemy_guess(c)
    mine = _mine_spikes(mem, W)
    out = []
    for g in sp:
        S = _xy(W, g)
        if b.ss_bad.get(g, -1) >= r:
            continue
        if (S[0] - c[0]) ** 2 + (S[1] - c[1]) ** 2 > cfg[0]:
            continue
        if en is not None and spikes.cheb_block(S[0], S[1], c) >= spikes.cheb_block(S[0], S[1], en):
            continue
        for B in posted:
            if _cheb(B, S) == 1 and not any(_cheb(B, m) <= 1 for m in mine):
                out.append((B, g))
    pos = ct.get_position()
    out.sort(key=lambda p: (abs(p[0][0] - pos.x) + abs(p[0][1] - pos.y), p[1], p[0]))
    return out


def _enemy_builders(ct):
    out = []
    try:
        me = ct.get_team()
        for u in ct.get_nearby_units():
            if ct.get_team(u) != me and ct.get_entity_type(u) == EntityType.BUILDER_BOT:
                q = ct.get_position(u)
                out.append((q.x, q.y))
    except Exception:
        return []
    return out


def step(b, ct, r):
    """True when the turn is used."""
    cfg = b.ss_cfg
    c = b.core_xy()
    if c is None:
        return False
    if len(cfg) > 4 and cfg[4] is not None and tuple(cfg[4]) != tuple(c):
        return False
    mem = b.mem
    W = b.W
    sp = spikes.enemy_spikes(mem)
    pos = ct.get_position()
    here = (pos.x, pos.y)
    ss = b.ss
    if ss is None:
        pairs = _pairs(b, ct, r, sp)
        for B, g in pairs:
            if _friend_nearer(ct, ct.get_id(), ct.get_team(), here, B):
                continue
            ss = b.ss = {"B": B, "S": g, "G": None, "since": r, "gr": None, "bad": set(), "hit": False, "n": 0}
            dl(b.cfg, ct, "side.spike", "take", "B=%d,%d S=%d,%d" % (B + _xy(W, g)), B, b)
            break
        if ss is None:
            return False
    else:
        b.ss_prev_r = -1                # my pair list is not kept while I hold a target
        g = ss["S"]
        if g not in sp:
            _end(b, ct, r, "gone", False)
            return False
        G = ss["G"]
        if G is not None and mem.myturrets.get(G) != EntityType.SPIKE:
            _end(b, ct, r, "mine_lost", True)
            return False
        if G is None and r - ss["since"] > cfg[2]:
            _end(b, ct, r, "wait", True)
            return False
        if G is not None and r - ss["gr"] > cfg[3]:
            _end(b, ct, r, "clock", True)
            return False
    S = _xy(W, ss["S"])
    B = ss["B"]
    eb = _enemy_builders(ct)
    if ss["G"] is not None:
        if not ss["hit"] and B not in eb and ct.is_in_vision(Position(B[0], B[1])):
            ss["hit"] = True        # the posted builder left the tile my spike reaches (dead, or stepped away): once
            dl(b.cfg, ct, "side.spike", "hit", "B=%d,%d r_from_build=%d" % (B[0], B[1], r - ss["gr"]), B, b)
        if ss["n"] < MAX_N:
            # the posted builder (or another) mends S from a heal tile none of my spikes reaches (TF steps to the far
            # side: server 0b12a70d g4 hallands B r45-r97): one more spike, beside that builder and S
            unc = set(uncovered(b, S))
            nb = [q for q in eb if q in unc]
            if nb:
                ss["B"] = B = min(nb, key=lambda q: (abs(q[0] - here[0]) + abs(q[1] - here[1]), q))
                ss["G"] = None
                ss["since"] = r
                ss["hit"] = False
                dl(b.cfg, ct, "side.spike", "take", "B=%d,%d S=%d,%d again" % (B + S), B, b)
    if ss["G"] is None:
        if _friend_nearer(ct, ct.get_id(), ct.get_team(), here, B):
            _end(b, ct, r, "friend", False)     # one builder a target: a nearer friend I see takes it (v130 s1: four
            return False                        # builders held tjorn A (6,12) r63-r110)
        # the posted builder may have stepped to another tile beside S: follow it while I see it there
        for q in eb:
            if q != B and _cheb(q, S) == 1 and _cheb(q, B) <= 1:
                B = ss["B"] = q
                break
        t = _tile(b, B, S, sp, ss["bad"], here)
        if t is None:
            _end(b, ct, r, "no_tile", True)
            return False
        G, sd = t
        if mem.myturrets.get(G) == EntityType.SPIKE:
            if not ss["n"]:
                _end(b, ct, r, "answered", False)   # a spike of mine (another branch's) already reaches B and S
                return False
            ss["G"] = G
            ss["gr"] = r
    else:
        G = ss["G"]
        sd = spikes.stands(b, G, sp)
        if not sd:
            _end(b, ct, r, "no_stand", True)
            return False
    res = b.go(ct, set(sd), ("ss", G))
    if res == "nopath":
        if ss["G"] is None:
            ss["bad"].add(G)
            return True
        _end(b, ct, r, "nopath", True)
        return False
    if res != "here":
        return True
    if not ct.can_act():
        return True
    P = Position(G % W, G // W)
    if ss["G"] is None:
        if ct.get_global_resources() < ct.get_spike_cost() + cfg[1]:
            return True             # at the stand, waiting for the titanium (the wait clock runs)
        if ct.can_build_spike(P):
            ct.build_spike(P)
            mem.set_building(G, -1, K_TUR, 1, 0)
            mem.myturrets[G] = EntityType.SPIKE
            b.did = True
            ss["G"] = G
            ss["gr"] = r
            ss["n"] += 1
            b.stats["ss_spikes"] = b.stats.get("ss_spikes", 0) + 1
            dl(b.cfg, ct, "side.spike", "build", "T=%d,%d B=%d,%d S=%d,%d unc=%d ti=%d" % (
                (P.x, P.y) + B + S + (len(uncovered(b, S)), ct.get_global_resources())), (P.x, P.y), b)
        else:
            ss["bad"].add(G)
        return True
    # heal the most hurt spike of mine on an orthogonal tile of my stand (mine beside S: this target's)
    best = None
    try:
        for dx, dy in N4:
            q = (here[0] + dx, here[1] + dy)
            v = q[1] * W + q[0]
            if mem.myturrets.get(v) != EntityType.SPIKE or _cheb(q, S) > 1:
                continue
            Q = Position(q[0], q[1])
            bid = ct.get_tile_building_id(Q)
            if bid is None:
                continue
            h = ct.get_hp(bid)
            if h <= ct.get_max_hp(bid) - HEAL_HP and (best is None or h < best[0]):
                best = (h, Q)
        if best is not None and ct.can_heal(best[1]):
            ct.heal(best[1])
            b.did = True
            b.stats["ss_heals"] = b.stats.get("ss_heals", 0) + 1
    except Exception:
        pass
    return True
