"""Sentry builders (user 2026-12-04 15:4x and 16:1x, docs/RULINGS.md): a builder that parks on an empty tile beside our
harvesters and moves only on a trigger, then goes back to its post. Mobile builders keep the other jobs.

All sentry behaviour lives here. Entry points (the rest of the bot only dispatches):
  - Builder.turn: sentry_check (a new builder reads its post from the core's spawn word), want_sentry (a mobile builder
    asks for a sentry), s_sentry (the whole turn of a sentry builder);
  - Core.spawn: core_post (which asked-for post gets the next spawn), then Board.put_spawn(..., post).
The sentry's turn runs its triggers in this order, the first that acts ends the turn: safety and the core's own heal
(builder.s_safety, defense.s_healcore), t_heal, t_spike, t_mine (builder.s_trap), t_block, t_release, t_return.

Why a body and not a weapon: a builder cannot hurt a builder (attack hits only the building on a tile, docs/florent-docs
.md 1016; probe 2026-12-04: can_fire False beside an enemy bot, 0 Ti spent), but its tile is closed to enemy walks and
to enemy barriers / turrets (doc 976; docs/rules-audit.md 391 g2). Its main job is the heal: an enemy spike deals 12 to
its 8 tiles every 4 rounds (3 a round) and a heal gives 4 for 1 Ti (doc 1028 / 1119 / 1430), so one sentry healing a hit
harvester every round keeps it alive for good, where unhealed it dies on the third hit (30 -> 18 -> 6 -> 0, 9 rounds).
Server r130-r140 vs TF / Merch / Clankers / Fable (196 games, scratchpad agH/intr.py): 252 enemy builders put their first
spike in our half by r150, a median 14 rounds after crossing into it, while our nearest builder stood 4-5 tiles away;
each then placed ~5 spikes and 491 harvesters / 3,512 conveyors of ours died beside them.

Who asks: a mobile builder that sees a spike raider by our live harvesters on our half (raiders(): an enemy spike, or an
enemy builder that stays by them RAID_DWELL rounds or stands beside our buildings) and whose ledger (ledger.sentry_pays)
says those harvesters are worth more than a builder's price and its +20% scale tax. It posts a TH_SENTRY word with the
post tile; the core spawns the sentry and puts the post in its spawn word (S_SPAWN bits 18-28; the threat slots churn
too fast to carry it); the new builder reads it on its second round and takes the post."""
import ledger
from const import E_TI, E_VOLT, J_DEF, K_CONV, K_HARV, K_NONE, K_SPIKE, K_SPLIT, T_OWN, TH_SENTRY

POST_R = 3           # a sentry reacts to enemy pieces this close (Chebyshev) to its post
WANT_MARK = 20       # rounds between two SENTRY.want marks of one builder
RAID_DWELL = 4       # rounds an enemy builder stays by our harvesters on our half before it counts as a raider
QUIET = 80           # rounds with no enemy spike or builder by the post before a sentry goes back to mobile work
SPIKE_SEEN = 25      # rounds an enemy spike seen counts as standing
SENTRY_GAP = 60      # rounds before a post may get another sentry (the first one died or never got there)
SENTRY_MAX = 12      # builders alive above which no sentry is spawned
LINE = (K_HARV, K_CONV, K_SPLIT)


def core_post(board, posts, r, alive):
    """The core's pick: the first asked-for post (TH_SENTRY, last 3 rounds) with no sentry spawned within 3 tiles of it
    in the last SENTRY_GAP rounds, while fewer than SENTRY_MAX builders live (the unit cap is 50 with turrets)."""
    if alive >= SENTRY_MAX:
        return None
    for (kind, x, y, a, d) in board.threats(r, 3):
        if kind != TH_SENTRY or d:
            continue                  # d 1-3: a reinforcement raider asked for (raid.py want_reinf), not a post
        if any(max(abs(x - px), abs(y - py)) <= 3 and r - pr < SENTRY_GAP for (px, py), pr in posts.items()):
            continue
        return (x, y)
    return None


class SentryMixin:
    # ================================================================ role
    def sentry_check(self, ct, r):
        """Our first rounds: the core's spawn word carries the sentry post with the spawn round."""
        if self.sentry is not None or r - self.born > 2:
            return
        b = self.board
        n, rr = b.spawn()
        post = b.spawn_sentry()
        m = self.mem
        # a builder's first turn is the round after the core's spawn (local replays: born = spawn round + 1)
        if post is None or ((self.born - rr) & 1023) > 1 or not m.inb(post[0], post[1]):
            return
        self.sentry = m.idx(post[0], post[1])
        self.squiet = r
        self.sprev = {}
        b.clear_threat(ct, post[0], post[1])
        self.job = None
        self.djob = None
        self.mark(ct, "SENTRY.post", m.xy(self.sentry))

    # ================================================================ request (mobile builders)
    def raiders(self, m, r, live, ec):
        """Spike raiders by our live harvesters on our half: [(source tile, harvesters within POST_R)]. A source is an
        enemy spike seen in the last SPIKE_SEEN rounds, or an enemy builder that has stayed within POST_R of our
        harvesters for RAID_DWELL rounds or stands beside one of our buildings. A builder walking past is no raider
        (a844374 first try: sentries spent 602 rounds blocking TF builders that hit nothing; r200 Ti 5,560 -> 5,150 on 4
        TF puppet maps)."""
        dwell = getattr(self, "sdwell", {})
        seen = {}
        out = []
        for e, u in m.ebot.items():
            if ec is not None and m.core_d2(e, m.core) >= m.core_d2(e, ec):
                continue           # their half: the raid's business
            hs = [h for h in live if m.cheb(h, e) <= POST_R]
            if not hs:
                continue
            seen[u] = dwell.get(u, r)
            touch = any(m.bt[j] == T_OWN and m.bk[j] != K_NONE for j in m.nb8(e))
            if touch or r - seen[u] >= RAID_DWELL:
                out.append((e, hs))
        self.sdwell = seen
        for e, (k, rr) in m.eturret.items():
            if k != K_SPIKE or r - rr > SPIKE_SEEN:
                continue
            if ec is not None and m.core_d2(e, m.core) >= m.core_d2(e, ec):
                continue
            hs = [h for h in live if m.cheb(h, e) <= POST_R]
            if hs:
                out.append((e, hs))
        return out

    def want_sentry(self, ct, r):
        """A mobile builder (every second round): ask the core for a sentry by a spike raider when the ledger pays."""
        m = self.mem
        if self.sentry is not None or r % 2 or m.core is None or r < 20:
            return
        if r % 50 == 0 and self.slot == 0:
            self.mark(ct, "LEDGER", "own=%.1f" % ledger.own_income(m), "ours_cut=%.1f" % ledger.ours_cut(m),
                      "theirs_cut=%.1f" % ledger.theirs_cut(m), "scale=%.2f" % (ct.get_scale_percent() / 100.0))
        if not m.ebot and not m.eturret:
            self.sdwell = {}
            return
        live = [h for h in m.harv if m.env[h] == E_TI and h not in m.broken and m.bt[h] == T_OWN]
        if not live:
            return
        best = None
        for s, hs in self.raiders(m, r, live, m.enemy_core_guess()):
            if best is None or len(hs) > len(best[1]):
                best = (s, hs)
        if best is None:
            return
        s, hs = best
        # a defender (claim J_DEF) already beside these harvesters
        for (x, y, j) in self.board.claims(r, 2, self.slot):
            if j == J_DEF and m.inb(x, y) and any(m.cheb(m.idx(x, y), h) <= 2 for h in hs):
                return
        ok, worth, price = ledger.sentry_pays(m, r, ledger.RATE * len(hs), ct.get_builder_bot_cost(),
                                              ct.get_scale_percent() / 100.0, harv_cost=ct.get_harvester_cost())
        if not ok:
            return
        post, pk = None, None
        for h in hs:
            for v, d in m.nb4(h):
                if not m.walkable(v) or v in self.danger or v in m.net or v in m.broken or v in m.ebot \
                        or m.env[v] in (E_TI, E_VOLT):
                    continue
                key = (m.man(v, s), -sum(1 for q in hs if m.cheb(q, v) <= 1))
                if pk is None or key < pk:
                    post, pk = v, key
        if post is None:
            return
        x, y = m.xy(post)
        self.board.put_threat(ct, r, TH_SENTRY, x, y)
        if r - getattr(self, "want_r", -99) >= WANT_MARK:
            self.want_r = r
            self.mark(ct, "SENTRY.want", (x, y), "vs", m.xy(s), "harv=%d" % len(hs), "worth=%d" % worth,
                      "price=%d" % price, "lead=%.1f" % ledger.lead(m))

    # ================================================================ the sentry's turn
    def s_sentry(self, ct, r):
        """The whole turn of a sentry builder: the first trigger that acts ends it."""
        m = self.mem
        post = self.sentry
        spikes = [e for e, (k, rr) in m.eturret.items()
                  if k == K_SPIKE and r - rr <= SPIKE_SEEN and m.cheb(e, post) <= POST_R + 1]
        prev = getattr(self, "sprev", {})
        self.sprev = {u: m.man(e, post) for e, u in m.ebot.items()}
        if spikes or any(m.cheb(e, post) <= POST_R + 1 for e in m.ebot):
            self.squiet = r
        for trig in (self.s_safety, self.s_healcore):
            res = trig(ct, r)
            if res:
                return res
        return (self.t_heal(ct, r, spikes) or self.t_spike(ct, r, spikes) or self.s_wallsite(ct, r) or self.s_trap(ct, r)
                or self.t_block(ct, r, prev) or self.t_release(ct, r) or self.t_return(ct, r))

    def _line_piece(self, m, j):
        """Our harvester, or our line conveyor / splitter with a standing harvester of ours upstream (econ.carried:
        a line that carries nothing is not healed), on tile j."""
        if not (m.bt[j] == T_OWN and m.bk[j] in LINE and (m.bk[j] == K_HARV or j in m.net)):
            return False
        if m.bk[j] != K_HARV and not self.carried(j):
            self.dead_mark(self._ct, j)
            return False
        return True

    def _hurt(self, ct, m, j):
        try:
            bid = m.bid.get(j)
            hp, mx = ct.get_hp(bid), ct.get_max_hp(bid)
        except Exception:
            return None
        return hp if hp < mx else None

    def _hit_pieces(self, m, e):
        """Our line pieces by the post that enemy spike e reaches."""
        return [j for j in m.nb8(e) if self._line_piece(m, j) and m.cheb(j, self.sentry) <= POST_R]

    def t_heal(self, ct, r, spikes):
        """First trigger, the main job: a harvester (or line piece) an enemy spike reaches is healed at any HP below its
        max, walking to an orthogonal stand outside the spike's reach (inside it only with 28+ HP of our own: two hits);
        then any hurt line piece beside us (an enemy builder's hits)."""
        m = self.mem
        if ct.get_global_resources() < 1:
            return False
        here = self.me(ct)
        hurt = []
        for e in spikes:
            for j in self._hit_pieces(m, e):
                hp = self._hurt(ct, m, j)
                if hp is None:
                    continue
                st = self.stand_tiles(j)
                if not self.heal_pays(ct, j, hp, min([m.man(here, v) for v in st] or [0])):
                    self.noheal(ct, j, hp)
                    continue      # dies before our answer kills the spike: no heal, no stand in its reach
                hurt.append((m.bk[j] != K_HARV, hp, j, e))
        if hurt:
            hurt.sort()
            _, hp, j, e = hurt[0]
            safe = self.stand_tiles(j)
            stand = safe or (self.stand_tiles(j, danger_ok=True) if ct.get_hp() >= 28 else set())
            if stand and here not in stand:
                self.go(ct, stand, avoid_danger=bool(safe))
                here = self.me(ct)
            p = m.pos(j)
            if m.man(here, j) == 1 and ct.can_heal(p):
                ct.heal(p)
                self.mark(ct, "SENTRY.heal", m.xy(j), "hp=%d" % hp, "vs", m.xy(e))
                return (self.sentry, J_DEF)
            if stand:
                return (self.sentry, J_DEF)
        if not ct.can_act():
            return False
        for v, d in m.nb4(here):
            if not self._line_piece(m, v):
                continue
            hp = self._hurt(ct, m, v)
            if hp is not None and not self.heal_pays(ct, v, hp):
                self.noheal(ct, v, hp)
                continue
            if hp is not None and ct.can_heal(m.pos(v)):
                ct.heal(m.pos(v))
                self.mark(ct, "SENTRY.heal", m.xy(v), "hp=%d" % hp)
                return (self.sentry, J_DEF)
        return False

    def t_spike(self, ct, r, spikes):
        """Second trigger: the side spike (defense.act_spike) beside an enemy spike that reaches our line pieces by the
        post, when the Ti is there and no spike of ours stands beside it yet. An enemy spike that reaches nothing of
        ours is left alone (a first try walked 4 tiles off the post to answer one: local fb137 dovre A r42-r51)."""
        m = self.mem
        if ct.get_global_resources() < ct.get_spike_cost() + 1:
            return False
        for e in spikes:
            if not self._hit_pieces(m, e):
                continue
            if any(m.bk[q] == K_SPIKE and m.bt[q] == T_OWN for q in m.nb8(e)):
                continue
            res = self.act_spike(ct, r, e)
            if res:
                self.mark(ct, "SENTRY.spike", m.xy(e))
                return res
        return False

    def t_block(self, ct, r, prev):
        """Block only an enemy builder beside our line pieces or one that stepped toward the post this round: stand two
        steps from it on the post's side, so its next step is beside us (s_trap lays the mine there) and our body
        closes one tile of its way. Others walk past; the sentry keeps its post."""
        m = self.mem
        post = self.sentry
        here = self.me(ct)
        for e, u in m.ebot.items():
            if m.cheb(e, post) > POST_R + 1:
                continue
            touch = any(self._line_piece(m, j) for j in m.nb8(e))
            closer = u in prev and m.man(e, post) < prev[u]
            if not (touch or closer):
                continue
            if m.man(here, e) == 2 and m.man(here, post) <= POST_R:
                self.mark(ct, "SENTRY.block", m.xy(e), "touch=%d" % touch)
                return (post, J_DEF)
            W = m.W
            ex, ey = e % W, e // W
            goals = set()
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    if abs(dx) + abs(dy) != 2 or not m.inb(ex + dx, ey + dy):
                        continue
                    v = m.idx(ex + dx, ey + dy)
                    if m.man(v, post) <= POST_R and m.walkable(v) and v not in self.danger and v not in m.obot \
                            and v not in m.ebot:
                        goals.add(v)
            if goals and self.go(ct, goals):
                self.mark(ct, "SENTRY.block", m.xy(e), "touch=%d" % touch)
                return (post, J_DEF)
        return False

    def t_release(self, ct, r):
        """Nothing enemy by the post for QUIET rounds: the raid is over, back to mobile work (on its post it guards
        nothing, and its +20% scale tax is paid either way)."""
        if r - getattr(self, "squiet", r) < QUIET:
            return False
        self.mark(ct, "SENTRY.release", self.mem.xy(self.sentry))
        self.sentry = None
        return False

    def t_return(self, ct, r):
        """Back to the post (a new one beside the same harvesters if it was built over or lies in danger)."""
        if self.sentry is None:
            return False
        m = self.mem
        post = self.sentry
        if not m.walkable(post) or post in self.danger:
            near = [v for h in m.harv if h not in m.broken and m.cheb(h, post) <= POST_R for v, d in m.nb4(h)
                    if m.walkable(v) and v not in self.danger and v not in m.net and m.env[v] not in (E_TI, E_VOLT)]
            if near:
                self.sentry = post = min(near, key=lambda v: m.man(v, post))
                self.mark(ct, "SENTRY.repost", m.xy(post))
        if self.me(ct) != post:
            self.go(ct, {post})
        return (post, J_DEF)
