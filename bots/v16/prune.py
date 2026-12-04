"""Own spikes whose job is done are destroyed (free, no cooldown, unlimited a round: docs/florent-docs.md 1040), so they
stop adding 10% each to every later price (docs 1334).

Server v130/v133 vs the top 5 (scratchpad agC/losses.md 1, idlespk2.py / idlespk4.py): 38 of 47 losses had own spikes
with no enemy on their 8 tiles for 50+ rounds at r900 (TF aland A 18 of 25, Fable aland A 14 of 17); in Fable aland A
(lost the tiebreak by 140) they cost 3,236 Ti through the scale, 1,910 after r700. 48% of those idle spike-rounds were
side spikes left after the enemy spike died (act_spike only drops the threat), 36% spikes against a passing builder
(act_bot, ~450 rounds of life). Nothing in v16 destroyed an own spike before this.

Per builder memory (self.ospk): own spike tile -> [first seen, last round an enemy was near it, its enemy spike died].
"Near" = an enemy builder within Chebyshev 2, an enemy building on its 8 tiles, a known enemy turret within 2, a team
threat report within 2 (4 rounds old at most), or the spike is hurt."""
from const import J_FIX, K_MINE, K_SPIKE, T_ENEMY, T_OWN, TH_LINE, TH_HARV, TH_SENTRY

# Rounds with no enemy near before a spike goes. Server v130/v133 vs top 5 (experiments/2026-12-04-v16-prune/ret.out):
# of own spikes idle 50 rounds an enemy came back onto their 8 tiles within 100 rounds in 35% (1,123 cases), idle 100
# in 22%; the idle spike-rounds left after the mark were 216k at 50 and 171k at 100. Local CUTT dovre B / tjorn A with
# 50: enemy builders back 12-35 rounds after the destroy, both games turned W -> L (W again at 100).
IDLE = 100
# A side spike whose enemy spike died (experiments/2026-12-04-v16-prune/gone.out, 762 cases): an enemy spike was built
# again beside ours within 100 rounds in 34%, median 19 rounds after (25% within 4), enemy builders back in 49%: so not
# at once, after a quiet spell.
GONE_IDLE = 50
WALK_MAX = 20        # Manhattan cap of that walk: a spike is ~0.45 Ti a round of scale tax late (Fable aland A)


class PruneMixin:
    def prune(self, ct, r):
        """Track own spikes in sight, then destroy each adjacent one whose job is done. Called every turn, before
        the step chain (a destroy uses no action)."""
        m = self.mem
        if not hasattr(self, "ospk"):
            self.ospk = {}
            self.espk_prev = set()
        ospk = self.ospk
        vis = m.vis
        for i in vis:
            if m.bk[i] == K_SPIKE and m.bt[i] == T_OWN:
                if i not in ospk:
                    ospk[i] = [r, r, False]
            elif i in ospk:
                del ospk[i]
        if not ospk:
            self.espk_prev = {i for i, (k, rr) in m.eturret.items() if k == K_SPIKE}
            return
        vset = set(vis)
        eturret = m.eturret
        rep = [m.idx(x, y) for (kind, x, y, a, d) in self.board.threats(r, 4)
               if kind not in (TH_LINE, TH_HARV, TH_SENTRY) and m.inb(x, y)]
        for s, st in ospk.items():
            near = any(m.cheb(s, j) <= 2 for j in eturret) or any(m.cheb(s, j) <= 2 for j in rep)
            if not near and s in vset:
                near = any(m.cheb(s, j) <= 2 for j in m.ebot)
                if not near:
                    for j in m.nb8(s):
                        if m.bt[j] == T_ENEMY and m.bk[j] != K_MINE:
                            near = True
                            break
                if not near:
                    bid = m.bid.get(s)
                    try:
                        near = bid is not None and ct.get_hp(bid) < ct.get_max_hp(bid)
                    except Exception:
                        near = True
            if near:
                st[1] = r
        # an enemy spike we knew is gone (seen gone: mem.sense / act_spike drop it): the side spikes that answered it
        # have done their job (agC 1: 48% of idle spike-rounds were these)
        now = {i for i, (k, rr) in eturret.items() if k == K_SPIKE}
        for g in self.espk_prev - now:
            for s in m.nb8(g):
                if s in ospk:
                    ospk[s][2] = True
        self.espk_prev = now
        self.prune_destroy(ct, r)

    def prune_ok(self, r, s):
        st = self.ospk.get(s)
        if st is None:
            return False
        m = self.mem
        if self.home and m.core is not None and m.core_cheb(s, m.core) <= 2:
            return False             # core inlets while an enemy is at home (core stance, 20 rounds)
        return r - max(st[0], st[1]) >= (GONE_IDLE if st[2] else IDLE)

    def prune_destroy(self, ct, r):
        m = self.mem
        here = self.me(ct)
        for v, d in m.nb4(here):
            if m.bk[v] != K_SPIKE or m.bt[v] != T_OWN or not self.prune_ok(r, v):
                continue
            p = m.pos(v)
            if ct.can_destroy(p):
                ct.destroy(p)
                st = self.ospk.pop(v)
                m.bk[v] = 0
                m.bt[v] = 0
                self.mark(ct, "SPK.prune", m.xy(v), "idle=%d" % (r - max(st[0], st[1])), "gone=%d" % st[2])

    def s_prune(self, ct, r):
        """Late (r600+) or while pulsing, a builder with nothing better walks to a nearby own spike whose job is done
        and destroys it: from then on every Ti of scale tax is a Ti not pulsed (agC 1: ~+190-250 collected in Fable
        aland A, a 140 loss)."""
        # only while pulsing: the scale tax a spike adds is Ti not pulsed only then (WALK_R 600 was a round from Fable
        # aland A for the same state)
        if not self.pulse_need or not getattr(self, "ospk", None):
            return False
        m = self.mem
        here = self.me(ct)
        taken = {m.idx(x, y) for (x, y, j) in self.board.claims(r, 2, self.slot) if j == J_FIX and m.inb(x, y)}
        best, bd = None, None
        for s in m.order(self.ospk):
            if s in taken or m.bk[s] != K_SPIKE or m.bt[s] != T_OWN or not self.prune_ok(r, s):
                continue
            if self.ban.get(("prune", s), -1) > r:
                continue
            dd = m.man(here, s)
            if dd <= WALK_MAX and (bd is None or dd < bd):
                best, bd = s, dd
        if best is None:
            return False
        if self.go(ct, self.stand_tiles(best)):
            self.prune_destroy(ct, r)
            return (best, J_FIX)
        self.ban[("prune", best)] = r + 30
        return False
