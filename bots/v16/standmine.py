"""Threat map and stand mines (user 2026-12-04 18:3x "바로 가자", docs/RULINGS.md): enemy builders spike our core inlets
and harvester clusters at r39-65; server v148 lost 1,144 line pieces to those spikes over 13 tiebreak losses, the
spikes 2-4 Chebyshev from our core. Our answer came only after a spike stood (our spike needs 13 rounds on its 40 HP, a
conveyor of 20 HP dies in 5). The raider scores spike spots on the enemy side (raid.py raid_prey, the prey map); this is
its mirror on our side.

Engine facts (docs/florent-docs.md, fcode/_types.py): a builder builds on an orthogonally adjacent tile only, so a spike
on site s needs an enemy builder on a tile orthogonally beside s (its stand). A spike may stand on empty ground or empty
ore, not on the ring touching a core. A mine costs 6 Ti (MINE_BASE_COST) and +1% scale, is hidden from the enemy, lets
enemy builders walk onto it and does 40 (a builder's HP) to the first enemy builder that arrives; our own builders walk
over our mines. A barrier (H12, wallsite.py) is 3 Ti, 30 HP and blocks walks.

Rule:
  - threat map (threat_map, cached THREAT_EVERY rounds per builder): every enemy spike site beside our live line pieces
    that nav.expose_ctx lists (empty / ore tile, not on our core's ring, with a walkable stand) on our half (our walk to
    it <= the enemy's), valued ledger Ti x reach: wallsite._wl_value (the harvesters it cuts x line value x the
    threat's life + the rebuild price) x expose_ctx's reach chance p (enemy walk vs our walk depth, nav.py expose_ctx);
  - the stand an enemy uses: its stands an enemy builder can stand on, the one(s) nearest the enemy core by the enemy's
    walk field (ties: each carries value / ties), or the only one;
  - a mine goes on that stand when value > the mine price (6 Ti x scale plus its +1% scale tax on what we spend to the
    end of the game, the form of wallsite._wl_price) and no mine of ours is on a stand of that site yet (one layer; a
    barrier of H12 on the site is the second); highest value first;
  - when (v149 loss health check, experiments/2026-12-04-v149health: 249 mines laid in 18 losses, 3 went off, 142
    cleared by enemy builder hits; the spiking builder stood on its stand 1 round before building in 203 of 270): late.
    An enemy builder on our half walking in (its Manhattan distance to the stand fell since last round) within two
    strike cycles (2 x wallsite.REACH walk steps) and our builder at the stand's side before it: our builder walks
    there and holds (a J_DEF claim only while that enemy is in range); the mine goes down when the enemy is COMMIT (2)
    steps off or less and stepping in (committed: the mine kills it, value = the site's value) or when the delay a found
    mine costs (CLEAR = 3 builder hits of the threat's life ledger.RESPONSE + SPIKE_LIFE) alone beats the price;
  - pre-laid only on repeat sites (an enemy spike has stood on the site before) and only while no enemy builder is in
    sight (_sm_prelay, mode "repeat"), our builder within ledger.RESPONSE steps;
  - repeat tiles: a threat site where an enemy spike has stood before (270 spikes on 159 tiles, one 12 times) gets a
    barrier (15 builder hits to clear, 5x a found mine) when its value beats the barrier price (wallsite._wl_price) and
    our builder is within ledger.RESPONSE steps; mark DEF.repeatwall;
  - hard (wallsite._wl_hard_ok): only an empty tile, not ore, not beside unbuilt ore, not our core's ring, not our line /
    lost line / own planned chain, no unit on it; not a tile whose block cuts a walk or a line (builder.cuts), not one
    whose block closes an open inlet (wallsite._wl_inlets_ok), not inside an enemy spike's reach (self.danger);
  - order: s_standmine runs before s_wallsite (a committed builder killed beats a barrier it can clear), and returns
    False at once unless a walking-in enemy is in range or a repeat site is open; walking in is read from
    builder.s_trap's last-round enemy tiles (eprev_last).
  - H12: a site with a J_DEF claim of another builder within Chebyshev 1 is left to it, and our claim on the stand keeps
    H12's other builders off the site the same way.
Marks: DEF.threat (top site, value, sites over the price; when the top changes), DEF.standmine (stand, site, value,
price, mode)."""
import ledger
import nav
from const import E_VOID, E_WALL, J_DEF, K_CONV, K_MINE, K_NONE, K_SPIKE, K_SPLIT, T_OWN
from fcode import GameConstants
from wallsite import REACH, _bfs

THREAT_EVERY = 5   # rounds the threat map is kept (expose_ctx's own cache is 10; the ledger values change with our line)
TOP = 12           # sites of the map looked at per turn (CPU), highest value first
CLEAR = -(-GameConstants.MINE_MAX_HP // GameConstants.BUILDER_BOT_ATTACK_DAMAGE)   # 3 builder hits clear a found mine
COMMIT = 2         # walk steps from the stand at which a walking-in enemy builder counts as committed (coordinator)
TRY = 3            # stands checked against the costly walk / inlet tests per turn (as s_wallsite)


class StandMineMixin:
    def _sm_price(self, ct, m, r):
        """Mine price plus its +1% scale tax on what we spend (about our income) to the end of the game."""
        return self._wl_price(ct, m, r) - ct.get_barrier_cost() + ct.get_mine_cost()

    def threat_map(self, ct, m, r):
        """[(value, site, stands)] on our half, highest first; stands = the enemy's preferred stand tile(s)."""
        key = (r // THREAT_EVERY, len(m.harv), len(m.net))
        tm = getattr(self, "_threat", None)
        if tm is not None and tm[0] == key:
            return tm[1]
        out = []
        # resumable: the sites done so far are kept (_threat_part) while the key holds, so a turn cut off inside this
        # loop (server v153 inari: a builder over the limit every round r108-r1000) goes on from there next round
        # instead of starting over; a run that is not cut off is the same single pass as before
        part = getattr(self, "_threat_part", None)
        if part is not None and part[0] == key:
            ctx, lv, memo, out, done = part[1], part[2], part[3], part[4], part[5]
        else:
            ctx = nav.expose_ctx(m, ct.get_harvester_cost(), ct.get_conveyor_cost())
            lv = ledger.line_values(m) if ctx is not None else None
            memo = {}
            done = [0]
            self._threat_part = (key, ctx, lv, memo, out, done)
        if ctx is not None:
            ours, theirs = ctx["ours"], ctx["theirs"]
            items = list(ctx["sites"].items())
            if out and done[0] < len(items) and out[-1][1] == items[done[0]][0]:
                out.pop()                     # cut off between this site's append and the next site
            for k in range(done[0], len(items)):
                done[0] = k
                s, e = items[k]
                p = e[0]
                de = theirs.get(s)
                if de is None or ours.get(s, de) > de:
                    continue                  # the enemy's half
                stands = [v for v, d in m.nb4(s) if m.env[v] != E_WALL and m.env[v] != E_VOID and
                          m.bk[v] in (K_NONE, K_CONV, K_SPLIT, K_MINE) and v in theirs]
                if not stands:
                    continue
                val, nh = self._wl_value(ct, m, r, s, lv, memo)
                if val <= 0:
                    continue
                dmin = min(theirs[v] for v in stands)
                pref = [v for v in stands if theirs[v] == dmin]
                guarded = any(m.bk[v] == K_MINE and m.bt[v] == T_OWN for v in stands)
                out.append((val * p, s, pref, guarded))
            out = sorted(out, key=lambda q: (-q[0], q[1]))
        self._threat = (key, out)
        self._threat_part = None
        return out

    def s_standmine(self, ct, r):
        m = self.mem
        ec = m.enemy_core_guess()
        last = getattr(self, "eprev_last", None) or {}     # unit -> tile last round (builder.s_trap keeps it)
        spiked = getattr(self, "_sm_spiked", None)
        if spiked is None:
            spiked = self._sm_spiked = set()
        for t, (k, _) in m.eturret.items():
            if k == K_SPIKE:
                spiked.add(t)
        if m.core is None or not ct.can_act() or not m.harv or self.board.mines_off():
            return False
        if self.sentry is None and self.siege_member():
            return False
        keep = self.reserve(ct, r)
        if ct.get_global_resources() < ct.get_mine_cost() + keep:
            return False
        tmap = self.threat_map(ct, m, r)
        if not tmap:
            return False
        price = self._sm_price(ct, m, r)
        top = tmap[0]
        if getattr(self, "_threat_top", None) != top[1]:
            self._threat_top = top[1]
            self.mark(ct, "DEF.threat", m.xy(top[1]), "val=%d" % top[0], "price=%d" % price,
                      "over=%d" % sum(1 for q in tmap if q[0] > price), "sites=%d" % len(tmap))
        if top[0] <= price:
            return False
        here = self.me(ct)
        mine = self.walk_field(here)
        dclaims = [m.idx(x, y) for (x, y, jj) in self.board.claims(r, 2, self.slot) if jj == J_DEF and m.inb(x, y)]
        j = self.job
        plan = {t for t, d in (j.get("path") or ())} if (j is not None and j.get("k") == "ore") else set()
        res = self._sm_repeat(ct, r, m, tmap, spiked, mine, dclaims, plan, keep)
        if res:
            return res
        if not m.ebot:
            return self._sm_prelay(ct, r, m, tmap, spiked, mine, dclaims, plan, price)
        raiders = [e for e in m.ebot if ec is None or m.core_d2(e, m.core) < m.core_d2(e, ec)]
        if not raiders:
            return False
        efield = [(e, _bfs(m, e, (), 400)) for e in raiders]
        life = ledger.RESPONSE + ledger.SPIKE_LIFE
        before = None
        tried = 0
        for val, s, pref, guarded in tmap[:TOP]:
            if guarded or val <= price:
                continue
            if m.bk[s] != K_NONE or any(m.cheb(c, s) <= 1 for c in dclaims):
                continue
            for v in sorted(pref, key=lambda q: m.ck(q)):
                vv = val / len(pref)
                if vv <= price:
                    break
                if m.bk[v] != K_NONE or v in self.danger or not self._wl_hard_ok(m, v, plan):
                    continue
                sides = [u for u, d in m.nb4(v) if u in mine]
                if not sides:
                    continue
                du = min(mine[u] for u in sides)
                de, e = min([(ef[v], e) for e, ef in efield if v in ef] or [(99, None)])
                if de > 2 * REACH or du + 1 >= de:
                    continue          # no enemy walking in within two strike cycles, or it stands there first
                q = last.get(m.ebot.get(e))
                walking = q is not None and m.man(q, v) > m.man(e, v)
                if not walking:
                    continue
                # a builder two steps or less from the stand and stepping toward it is committed: it stood on its
                # stand 1 round before building in 203 of 270 v149 spikes, so it does not stop to probe; the mine
                # kills it and the spike is not built (value vv). Further out it may probe and clear the mine
                # (MINE_HP / builder hit = 3 rounds): the mine buys that delay of the threat's life. Our builder holds
                # the stand's side (its J_DEF claim) only while such an enemy is in range: the next turn without one
                # drops it.
                gain = vv if de <= COMMIT else vv * CLEAR / life
                if tried >= TRY:
                    return False
                tried += 1
                if before is None:
                    before = nav.open_inlets(m)
                if self.cuts(v) or not self._wl_inlets_ok(m, v, before):
                    continue
                return self._sm_build(ct, r, v, s, val, price, "kill" if de <= COMMIT else "delay", gain > price)
        return False

    def _sm_prelay(self, ct, r, m, tmap, spiked, mine, dclaims, plan, price):
        """With no enemy builder in sight (none can watch it go in), a mine on the enemy's stand of a threat site where an
        enemy spike has stood before: they reuse the tiles (v149 losses: 270 spikes on 159 tiles), so the next builder
        walks the same way in. Only where no barrier went (a repeat site H12 / _sm_repeat could wall is walled)."""
        if not spiked:
            return False
        before = None
        tried = 0
        for val, s, pref, guarded in tmap[:TOP]:
            if val <= price:
                break
            if guarded or s not in spiked or m.bk[s] != K_NONE or any(m.cheb(c, s) <= 1 for c in dclaims):
                continue
            for v in sorted(pref, key=lambda q: m.ck(q)):
                if val / len(pref) <= price:
                    break
                if m.bk[v] != K_NONE or v in self.danger or not self._wl_hard_ok(m, v, plan):
                    continue
                sides = [u for u, d in m.nb4(v) if u in mine]
                if not sides or min(mine[u] for u in sides) > ledger.RESPONSE:
                    continue
                if tried >= TRY:
                    return False
                tried += 1
                if before is None:
                    before = nav.open_inlets(m)
                if self.cuts(v) or not self._wl_inlets_ok(m, v, before):
                    continue
                return self._sm_build(ct, r, v, s, val, price, "repeat", True)
        return False

    def _sm_repeat(self, ct, r, m, tmap, spiked, mine, dclaims, plan, keep):
        """A barrier on a threat site where an enemy spike has stood before (v149 losses: 270 spikes on 159 tiles, one
        tile 12 times): it costs their builder 15 hits (BARRIER_MAX_HP / builder hit), where a visible mine costs 3."""
        if not spiked or ct.get_global_resources() < ct.get_barrier_cost() + keep:
            return False
        pb = self._wl_price(ct, m, r)
        before = None
        for val, s, pref, guarded in tmap[:TOP]:
            if val <= pb:
                break
            if s not in spiked or s in self.danger or not self._wl_hard_ok(m, s, plan):
                continue
            if any(m.cheb(c, s) <= 1 for c in dclaims):
                continue
            stands = [u for u, d in m.nb4(s) if u in mine]
            if not stands or min(mine[u] for u in stands) > ledger.RESPONSE:
                continue
            if before is None:
                before = nav.open_inlets(m)
            if self.cuts(s) or not self._wl_inlets_ok(m, s, before):
                continue
            return self._wl_build(ct, r, s, "DEF.repeatwall", s, val, pb, 0)
        return False

    def _sm_build(self, ct, r, v, s, val, price, mode, lay):
        m = self.mem
        here = self.me(ct)
        sides = {u for u, d in m.nb4(v) if m.walkable(u) and u not in self.danger and u not in m.ebot}
        if here not in sides:
            if not self.go(ct, sides):
                return False
            here = self.me(ct)
        p = m.pos(v)
        if lay and m.man(here, v) == 1 and ct.can_act() and ct.can_build_mine(p):
            ct.build_mine(p)
            m.bk[v] = K_MINE
            m.bt[v] = T_OWN
            self._threat = None
            self.mark(ct, "DEF.standmine", m.xy(v), "site", m.xy(s), "val=%d" % val, "price=%d" % price, mode)
        return (v, J_DEF)
