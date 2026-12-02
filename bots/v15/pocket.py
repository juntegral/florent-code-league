"""pocket.spike (v129, docs/build-v129-tjorn-choke-2026-12-02.md; params.py "pocket"): one of my spikes on the only
door of a walled pocket by my core, before the enemy's thrown builder gets there.

Why (user review 2026-12-02 00:2x UTC, docs/RULINGS.md): on tjorn the tile (7,10) has 4 passable tiles among its 8
neighbours and one orthogonal one, (8,10) (tools/chokes.py: deg8 4, deg4 1). A sentinel on (7,10) facing south-west
shoots my seat-A core (its line (6,11) (5,12) (4,13) (3,14), r2 <= 32); only a builder on (8,10) can build, heal or
attack it, and spikes reach it only from (6,9) (6,11) (8,10) (8,11). TF throws a builder (born r2) from its launcher
(15,13) r3 onto (10,12) at r4; it stands on (8,10) at r8 and builds that sentinel at r9 in all 19 server tjorn A games
since our v76, and the mirror (14,10) from (13,10) in all 19 tjorn B games (docs/build-v129-...md 2). Walking there
takes my builders 30 rounds (the pocket opens to the north only); a launcher by my core throws one there at once.

What (the seat's value, MAPCFG "<map>@<core>" only): (R, s, L, T, S, opts)
- The core (Hook, before its own turn) spawns the pocket builder on ring tile s at round R, when s is free and the stock
  pays a builder + a launcher + a spike + keep. Nothing else happens on that seat when it cannot (no retry).
- A builder whose first turn is R + 1 on s is the pocket builder: it builds my launcher on L (an orthogonal neighbour of
  s) when T is free, then waits on s. Not thrown by `by` + 1: it plays on as a normal builder (builder.Builder).
- My launcher on L (born R + 1) throws the builder on s onto T on its first turn on which the gate is open, T is free
  and no enemy unit or building stands on S, then self-destructs on its next turn (its +10% cost scale goes;
  HopLauncher's rule). Gate "drop": a race unit of mine has met an enemy unit (S_CTRL = race_sched.DROP: a thrown enemy
  builder lands beside my race builders by r5 on tjorn) or the launcher sees an enemy builder; "drop_unseen": DROP and
  the launcher sees no enemy builder (the one met is in the walled middle, not landed by my core); no gate: always
  open. Not thrown by round `by`:
  it self-destructs and the builder plays on (cost when the gate stays shut: the launcher's Ti; the builder works).
- Landed on T, the builder builds my spike on S (an orthogonal neighbour of T; on tjorn T is the dead end (7,10) and S
  its door (8,10), so nobody can build on T again while my spike stands, and S itself is taken). Then it stays on T
  and heals the spike when it is hurt, and builds it again when it is gone and S is free. With no spike built within
  10 rounds of landing (S taken) it self-destructs (the +20% builder scale goes).
opts "late" (v129, tested on tjorn A with R 6 and left off - SENTRY W->L 3/3, docs/build-v129-...md 4): the spawn happens only when S_CTRL holds race_sched.DROP and the
core sees no enemy builder (no blind spawn: a game without that is the base's game, bit for bit); no gate on the launcher,
which throws without looking at S (T must be free): landed on the dead end T, the builder blocks T with its body while an
enemy stands on S (a building needs a tile with no bot on it), and builds the spike on S once S is free. The trap rule
waits while an enemy stands on S. On tjorn A: DROP r5, spawn r6, launcher r7, thrown r8 (TF is on (8,10) since r8 but
builds on (7,10) at r9), spike (8,10) when TF steps off.
opts "racer" (tested on tjorn A, left off): no spawn and no gate; the builder of mine that stands on s on a round
R..by and sees an enemy builder inside "zone" (x0, y0, x1, y1) builds the launcher on L itself (Racer class); with no
such enemy it plays its own turn, so the game is the base's game.
opts: "keep" (Ti the spawn leaves after the three costs, default 20); "gate" ("drop", "drop_unseen" or None); "by" (last round the
launcher may throw, default R + 3); "quiet" (once the spike stands whole and no enemy builder has been in sight for this
many rounds, the pocket builder self-destructs: its +20% scale and its builder slot go back; None = it stays).
Marks: dl pocket.spike spawn / launcher / throw / land / spike / heal / free / skip, at the tile."""
from fcode import EntityType, Position

import comms
import race_sched
from run_dlog import dl

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
TRAP = 10           # rounds after landing without my spike on S before the builder self-destructs


def seat(cfg):
    v = cfg["pocket"]["spike"]
    if not v:
        return None
    R, s, L, T, S = v[0], tuple(v[1]), tuple(v[2]), tuple(v[3]), tuple(v[4])
    o = v[5] if len(v) > 5 else {}
    return R, s, L, T, S, o


def racer(cfg):
    """True when the seat's pocket.spike uses a builder of mine already on s (opts "racer"), no spawn."""
    st = seat(cfg)
    return bool(st and st[5].get("racer"))


def _P(t):
    return Position(t[0], t[1])


def _free(ct, t):
    """True when t is in sight and holds no builder and no building (False when not in sight)."""
    p = _P(t)
    try:
        if not ct.is_in_vision(p):
            return False
        return ct.get_tile_builder_bot_id(p) is None and ct.get_tile_building_id(p) is None
    except Exception:
        return False


def _enemy_on(ct, t):
    """True when an enemy unit or building is seen on t."""
    p = _P(t)
    me = ct.get_team()
    try:
        if not ct.is_in_vision(p):
            return False
        for i in (ct.get_tile_builder_bot_id(p), ct.get_tile_building_id(p)):
            if i is not None and ct.get_team(i) != me:
                return True
    except Exception:
        return False
    return False


def make_unit(ct, cfg, make_fallback):
    """The pocket builder (first turn R + 1 on s) or my launcher on L (born R + 1), else None."""
    st = seat(cfg)
    if st is None:
        return None
    R, s, L, T, S, o = st
    r = ct.get_current_round()
    et = ct.get_entity_type()
    p = ct.get_position()
    if et == EntityType.BUILDER_BOT and r == R + 1 and (p.x, p.y) == s and not o.get("racer"):
        return PocketBuilder(ct, cfg, st, make_fallback)
    if et == EntityType.LAUNCHER and (p.x, p.y) == L and R + 1 <= r <= R + 4:
        return PocketLauncher(ct, cfg, st)
    return None


class Hook:
    """The core: the pocket builder's spawn at round R, then the core's own turn."""

    def __init__(self, inner, ct, cfg):
        self.inner = inner
        self.cfg = cfg
        self.st = seat(cfg)

    def __getattr__(self, k):
        return getattr(self.inner, k)

    def turn(self, ct):
        if self.st is not None and ct.get_current_round() == self.st[0] and not self.st[5].get("racer"):
            try:
                self.spawn(ct)
            except Exception:
                pass
        self.inner.turn(ct)

    def spawn(self, ct):
        R, s, L, T, S, o = self.st
        need = ct.get_builder_bot_cost() + ct.get_launcher_cost() + ct.get_spike_cost() + o.get("keep", 20)
        q = _P(s)
        if o.get("late"):
            # v129 "late": only once a race unit of mine has met an enemy unit (S_CTRL DROP, written last round) and my
            # core sees no enemy builder (a landing by my core is answered at home); otherwise nothing at all happens
            me = ct.get_team()
            if ct.read_store(comms.S_CTRL) != race_sched.DROP or any(
                    ct.get_team(u) != me and ct.get_entity_type(u) == EntityType.BUILDER_BOT for u in ct.get_nearby_units()):
                return
        if ct.get_global_resources() < need or not ct.can_spawn(q):
            dl(self.cfg, ct, "pocket.spike", "skip", "spawn ti=%d" % ct.get_global_resources(), s)
            return
        ct.spawn_builder(q)
        dl(self.cfg, ct, "pocket.spike", "spawn", "at=%d,%d" % s, s)


class PocketLauncher:
    """My launcher on L: throws the pocket builder from s onto T once, then self-destructs."""

    def __init__(self, ct, cfg, st):
        self.cfg = cfg
        self.st = st
        self.r0 = ct.get_current_round()
        self.bye = False            # self-destruct on my next turn (a unit's stdout / dots of its last turn are lost)
        self.stats = {}

    def reset_soft(self):
        pass

    def turn(self, ct):
        R, s, L, T, S, o = self.st
        r = ct.get_current_round()
        try:
            if self.bye:
                ct.self_destruct()
                return
            if ct.can_act():
                me = ct.get_team()
                u = ct.get_tile_builder_bot_id(_P(s))
                if u is not None and ct.get_team(u) == me and (o.get("late") or (not _enemy_on(ct, S) and self.gate(ct, me))) \
                        and ct.can_launch(_P(s), _P(T)):
                    ct.launch(_P(s), _P(T))
                    dl(self.cfg, ct, "pocket.spike", "throw", "to=%d,%d" % T, T)
                    self.bye = True
                    return
            if r >= o.get("by", R + 3):
                dl(self.cfg, ct, "pocket.spike", "skip", "launcher", L)
                self.bye = True
        except Exception:
            return

    def gate(self, ct, me):
        """Gate "drop": S_CTRL holds race_sched.DROP (a race unit of mine met an enemy unit) or I see an enemy builder.
        Gate "drop_unseen" (v129 seat A): S_CTRL holds DROP and I see no enemy builder - the builder my race builders met
        is out of my sight (r2 26 from (5,13)), i.e. in the walled middle (TF on tjorn: (10,10) at r6), not a landing by
        my core (Fable on tjorn A: (7,14) at r6, server 4370b997 g4), which my builders at home answer."""
        g = self.st[5].get("gate")
        if g not in ("drop", "drop_unseen"):
            return True
        try:
            seen = any(ct.get_team(u) != me and ct.get_entity_type(u) == EntityType.BUILDER_BOT
                       for u in ct.get_nearby_units())
            drop = ct.read_store(comms.S_CTRL) == race_sched.DROP
        except Exception:
            return False
        if g == "drop_unseen":
            return drop and not seen
        return drop or seen


class Racer:
    """opts "racer" (v129 seat A): no spawn. A builder of mine (any: on tjorn A it is race builder 1, whose order has it
    on s = (6,12) at the start of r5) that stands on s on a round R..by and sees an enemy builder inside opts "zone"
    (x0, y0, x1, y1: the walled middle) builds my launcher on L at once and becomes the pocket builder (thrown the next
    round by PocketLauncher, no gate). Otherwise it plays its own unit's turn: with no enemy builder in the zone nothing of
    the game changes (game for game the same as with the switch off)."""

    def __init__(self, inner, ct, cfg, st, make_fallback):
        self.inner = inner
        self.cfg = cfg
        self.st = st
        self.mk = make_fallback
        self.pb = None

    def __getattr__(self, k):
        return getattr(self.__dict__["inner"], k)

    def reset_soft(self):
        if hasattr(self.inner, "reset_soft"):
            self.inner.reset_soft()

    def turn(self, ct):
        if self.pb is not None:
            self.pb.turn(ct)
            return
        R, s, L, T, S, o = self.st
        r = ct.get_current_round()
        if R <= r <= o.get("by", R):
            try:
                if self.fire(ct, r):
                    return
            except Exception:
                pass
        self.inner.turn(ct)

    def fire(self, ct, r):
        R, s, L, T, S, o = self.st
        p = ct.get_position()
        if (p.x, p.y) != s or not ct.can_act():
            return False
        me = ct.get_team()
        x0, y0, x1, y1 = o["zone"]
        foe = None
        for u in ct.get_nearby_units():
            if ct.get_team(u) != me and ct.get_entity_type(u) == EntityType.BUILDER_BOT:
                q = ct.get_position(u)
                if x0 <= q.x <= x1 and y0 <= q.y <= y1:
                    foe = q
                    break
        if foe is None or not _free(ct, T) or _enemy_on(ct, S):
            return False
        if ct.get_global_resources() < ct.get_launcher_cost() + ct.get_spike_cost() or not ct.can_build_launcher(_P(L)):
            return False
        ct.build_launcher(_P(L))
        dl(self.cfg, ct, "pocket.spike", "launcher", "racer foe=%d,%d at=%d,%d" % (foe.x, foe.y, L[0], L[1]), L)
        self.pb = PocketBuilder(ct, self.cfg, self.st, self.mk)
        self.pb.phase = "wait"
        return True


class PocketBuilder:
    """The pocket builder: launcher on L, thrown onto T, my spike on S, then heals it from T."""

    def __init__(self, ct, cfg, st, make_fallback):
        self.cfg = cfg
        self.st = st
        self.mk = make_fallback
        self.inner = None           # the normal builder after a failed launch
        self.phase = "launch"
        self.land_r = None
        self.spiked = False
        self.seen_r = ct.get_current_round()
        self.bye = False            # self-destruct on my next turn (its mark is printed on the turn before)
        self.stats = {}
        self.n_mines = 0

    def reset_soft(self):
        if self.inner is not None and hasattr(self.inner, "reset_soft"):
            self.inner.reset_soft()

    def __getattr__(self, k):
        inner = self.__dict__.get("inner")
        if inner is None:
            raise AttributeError(k)
        return getattr(inner, k)

    def turn(self, ct):
        if self.inner is not None:
            self.inner.turn(ct)
            return
        R, s, L, T, S, o = self.st
        if self.bye:
            ct.self_destruct()
            return
        r = ct.get_current_round()
        p = ct.get_position()
        me = ct.get_team()
        if self.phase in ("launch", "wait") and (p.x, p.y) == T:
            self.phase = "landed"
            self.land_r = r
            dl(self.cfg, ct, "pocket.spike", "land", "r=%d" % r, T)
        if self.phase == "launch":
            if r > R + 2:
                return self.leave(ct, "launch")
            b = ct.get_tile_building_id(_P(L)) if ct.is_in_vision(_P(L)) else None
            if b is not None and ct.get_team(b) == me and ct.get_entity_type(b) == EntityType.LAUNCHER:
                self.phase = "wait"
                return
            if not ct.can_act():
                return
            if ct.get_global_resources() >= ct.get_launcher_cost() + ct.get_spike_cost() and \
                    (not ct.is_in_vision(_P(T)) or _free(ct, T)) and ct.can_build_launcher(_P(L)):
                ct.build_launcher(_P(L))
                self.phase = "wait"
                dl(self.cfg, ct, "pocket.spike", "launcher", "at=%d,%d" % L, L)
            return
        if self.phase == "wait":
            if r > o.get("by", R + 3) + 1:
                return self.leave(ct, "throw")
            return
        # landed on T
        try:
            for u in ct.get_nearby_units():
                if ct.get_team(u) != me and ct.get_entity_type(u) == EntityType.BUILDER_BOT:
                    self.seen_r = r
                    break
        except Exception:
            pass
        if not ct.can_act():
            return
        q = _P(S)
        b = ct.get_tile_building_id(q)
        if b is not None and ct.get_team(b) == me and ct.get_entity_type(b) == EntityType.SPIKE:
            self.spiked = True
            hp, mx = ct.get_hp(b), ct.get_max_hp(b)
            if hp < mx and ct.get_global_resources() >= 1 and ct.can_heal(q):
                ct.heal(q)
                dl(self.cfg, ct, "pocket.spike", "heal", "hp=%d" % hp, S)
                return
            qt = o.get("quiet")
            if qt is not None and r - self.seen_r >= qt and hp >= mx:
                dl(self.cfg, ct, "pocket.spike", "free", "r=%d" % r, T)
                self.bye = True
            return
        if ct.get_global_resources() >= ct.get_spike_cost() and ct.can_build_spike(q):
            ct.build_spike(q)
            self.spiked = True
            dl(self.cfg, ct, "pocket.spike", "spike", "at=%d,%d ti=%d" % (S[0], S[1], ct.get_global_resources()), S)
            return
        if not self.spiked and self.land_r is not None and r - self.land_r > TRAP and not _enemy_on(ct, S):
            dl(self.cfg, ct, "pocket.spike", "skip", "trapped", T)
            self.bye = True

    def leave(self, ct, why):
        dl(self.cfg, ct, "pocket.spike", "skip", why, None)
        self.phase = "normal"
        self.inner = self.mk(ct)
        self.inner.turn(ct)
