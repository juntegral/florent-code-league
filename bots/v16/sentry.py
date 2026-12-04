"""Sentry builders (user 2026-12-04 15:4x, docs/RULINGS.md): a builder that parks on an empty tile beside our harvesters
and moves only on a trigger, then goes back to its post. Mobile builders keep the other jobs.

Why a body and not a weapon: a builder cannot hurt a builder (attack hits only the building on a tile, docs/florent-docs
.md 1016; probe 2026-12-04: can_fire False beside an enemy bot, 0 Ti spent), but its tile is closed to enemy walks and
to enemy barriers / turrets (doc 976; docs/rules-audit.md 391 g2). Its triggers: heal a hurt harvester or line piece
beside it (4 HP for 1 Ti against a spike's 12 every 4 rounds, doc 1028 / 1119), a mine on the next step of an enemy
builder walking at it (s_trap; 40 = a builder's HP, doc 1274), the side spike beside an enemy spike by its post
(act_spike). Server r130-r140 vs TF / Merch / Clankers / Fable (196 games, scratchpad agH/intr.py): 252 enemy builders
put their first spike in our half by r150, a median 14 rounds after crossing into it, while our nearest builder stood
4-5 tiles away; each then placed ~5 spikes and 491 harvesters / 3,512 conveyors of ours died beside them.

Who asks: any mobile builder whose ledger (ledger.sentry_pays) says the harvesters an enemy builder or spike stands by
are worth more over the rounds left than a builder's price and its +20% scale tax. It posts a TH_SENTRY word with the
post tile; the core spawns the sentry (core.spawn) and puts the post in its spawn word (S_SPAWN bits 18-28; the threat
slots churn too fast to carry it); the new builder reads it on its second round and takes the post."""
import ledger
from const import E_TI, E_VOLT, J_DEF, K_CONV, K_HARV, K_SPIKE, K_SPLIT, T_OWN, TH_SENTRY

POST_R = 3           # a sentry reacts to enemy pieces this close (Chebyshev) to its post
WANT_MARK = 20       # rounds between two SENTRY.want marks of one builder


class SentryMixin:
    # ---------------------------------------------------------------- role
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
        b.clear_threat(ct, post[0], post[1])
        self.job = None
        self.djob = None
        self.mark(ct, "SENTRY.post", m.xy(self.sentry))

    # ---------------------------------------------------------------- request (mobile builders)
    def want_sentry(self, ct, r):
        m = self.mem
        if m.core is None or r < 20:
            return
        if r % 50 == 0 and self.slot == 0:
            self.mark(ct, "LEDGER", "own=%.1f" % ledger.own_income(m), "ours_cut=%.1f" % ledger.ours_cut(m),
                      "theirs_cut=%.1f" % ledger.theirs_cut(m), "scale=%.2f" % (ct.get_scale_percent() / 100.0))
        ec = m.enemy_core_guess()
        live = [h for h in m.harv if m.env[h] == E_TI and h not in m.broken and m.bt[h] == T_OWN]
        if not live:
            return
        srcs = list(m.ebot) + [i for i, (k, rr) in m.eturret.items() if k == K_SPIKE and r - rr <= 25]
        best = None
        for s in srcs:
            if ec is not None and m.core_d2(s, m.core) >= m.core_d2(s, ec):
                continue           # their half: the raid's business
            hs = [h for h in live if m.cheb(h, s) <= POST_R]
            if hs and (best is None or len(hs) > len(best[1])):
                best = (s, hs)
        if best is None:
            return
        s, hs = best
        # a defender (claim J_DEF) already beside these harvesters
        for (x, y, j) in self.board.claims(r, 2, self.slot):
            if j == J_DEF and m.inb(x, y) and any(m.cheb(m.idx(x, y), h) <= 2 for h in hs):
                return
        ok, worth, price = ledger.sentry_pays(m, r, ledger.RATE * len(hs), ct.get_builder_bot_cost(),
                                              ct.get_scale_percent() / 100.0)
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

    # ---------------------------------------------------------------- the sentry's turn
    def s_sentry(self, ct, r):
        m = self.mem
        here = self.me(ct)
        post = self.sentry
        # 1 a hurt harvester / line piece beside us: heal it (1 Ti, 4 HP)
        if ct.can_act() and ct.get_global_resources() >= 1:
            for v, d in m.nb4(here):
                if m.bt[v] != T_OWN or m.bk[v] not in (K_HARV, K_CONV, K_SPLIT):
                    continue
                if m.bk[v] != K_HARV and v not in m.net:
                    continue
                try:
                    bid = m.bid.get(v)
                    hp, mx = ct.get_hp(bid), ct.get_max_hp(bid)
                except Exception:
                    continue
                if hp < mx and ct.can_heal(m.pos(v)):
                    ct.heal(m.pos(v))
                    self.mark(ct, "SENTRY.heal", m.xy(v), "hp=%d" % hp)
                    return (post, J_DEF)
        # 2 an enemy spike by the post: the side spike now (act_spike), heals while it stands
        for e, (k, rr) in list(m.eturret.items()):
            if k == K_SPIKE and r - rr <= 25 and m.cheb(e, post) <= POST_R:
                res = self.act_spike(ct, r, e)
                if res:
                    self.mark(ct, "SENTRY.spike", m.xy(e))
                    return res
        # 3 an enemy builder walking at the post: stand two steps from it on the post's side, so its next step is
        # beside us (s_trap lays the mine there before our move) and our body closes one tile of its way
        for e in m.ebot:
            if m.cheb(e, post) > POST_R + 1:
                continue
            if m.man(here, e) == 2 and m.man(here, post) <= POST_R:
                self.mark(ct, "SENTRY.block", m.xy(e))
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
                self.mark(ct, "SENTRY.block", m.xy(e))
                return (post, J_DEF)
        # 4 back to the post (a new one beside the same harvesters if it was built over)
        if not m.walkable(post) or post in self.danger:
            near = [v for h in m.harv if h not in m.broken and m.cheb(h, post) <= POST_R for v, d in m.nb4(h)
                    if m.walkable(v) and v not in self.danger and v not in m.net and m.env[v] not in (E_TI, E_VOLT)]
            if near:
                self.sentry = post = min(near, key=lambda v: m.man(v, post))
                self.mark(ct, "SENTRY.repost", m.xy(post))
        if here == post:
            return (post, J_DEF)
        if self.go(ct, {post}):
            return (post, J_DEF)
        return (post, J_DEF)

