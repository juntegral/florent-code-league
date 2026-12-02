"""land.intercept (v91, docs/build-v91-claim-intercept-2026-12-01.md): a spike beside an enemy builder that lingers on my
side near my core.

Why: in the decoded server losses vs the top teams (v55-v69, experiments/2026-12-01-v91-claim/intr91.py) the enemy
builders that built a turret on my half were hit by nothing of mine before their first build in 86-100 % of the games
on most maps, and they stand still for 5-80 rounds while they build and mend (TF andoya B: one thrown builder held (18,10)
r23-r79 and built 9 sentinels + 3 spikes, core lost r151 with 0 ammo; samso A: (3,1) r83-r129; senja A: (22,8) r58-96).
A spike needs no ammo (doc: spikes use no ammo), hits every enemy on its 8 neighbours for 12 every 4 rounds (R-SPK-01) and
strikes the round after it is built (R-SPK-05): 4 strikes = 48 > 40 = a builder's HP. It costs 20 Ti; the intruder's
builds cost its team 60-170 Ti a game (intr91.py) plus the launcher chain or the walk.

What: a home builder (not the raider, not in the squad, not on an economy map) that sees an enemy builder within r2 of my
core which stood within Chebyshev 1 of a tile it saw there in its last turn (lingering, as lau.snatch), with no spike of
mine within Chebyshev 1 of it, and the stock keeping `keep` after a spike: builds a spike on a free tile Chebyshev 1 of
it that it can build on now; else, when it is the nearest of my builders it sees and within `walk` steps (Chebyshev), it
walks to an orthogonal neighbour of such a tile. At most `cap` spikes per builder, one per 4 rounds. A spike that cannot
be placed within TRY rounds of going for it is given up. Marks: DL land.intercept spike / go.
Setting: land.intercept = (r2, keep, cap, walk[, my core tile: that seat only (None = both)[, heal r2]]) or False.
v128 tenth element `hold` (rounds; 0 / absent = off): a builder born at or after r_from (home.guard's guards and late
respawns; the opening builders keep their work) that saw an enemy builder within r2 of my core itself in the last `hold`
rounds (before its cap) stays home - within Chebyshev 2 of my core block, walking back there
first - instead of its other work, so it is there when the intruder stops (dovre A: Fable's builder walks among my
conveyors r272-r288 and stops 2-3 rounds to build each sentinel; the guard that chased it left for work at r281). Mark:
DL land.intercept hold (once per builder).

Healer first (v104, docs/build-v104-intercept-all-2026-12-01.md): with a sixth element h2, an enemy builder within h2 of
my core that stands orthogonally beside a damaged enemy building (heal reaches only the 4 orthogonal tiles; it mends 4 HP
a round where one counter-spike takes 3: Pantheon 6f255f50 g7 gotland 550 heals on 3 of 5 spikes, Clankers fb39a75e g2
sognefjord 542 heals on 9 of 22, docs/build-v99-reactive-mines-2026-12-01.md 6) is a target even when it is outside r2
or has not yet been seen twice, and its tiles are tried first. Mark: DL land.intercept spike ... h=1 / go ... h=1."""
from fcode import EntityType, Position

import foetrack
from mapmem import K_TUR
from run_dlog import dl

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
TRY = 12
ST = ("", " st=1")             # v121: the mark's detail when the ninth element `still` is on


def _cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def _step(b, ct, r):
    """True when the turn is used (a spike built or a step toward its tile)."""
    cfg = b.ic_cfg
    c = b.core_xy()
    if c is None:
        return False
    if len(cfg) > 4 and cfg[4] is not None and tuple(cfg[4]) != tuple(c):
        return False                # a fifth element names the one seat (my core tile) it is on for
    if len(cfg) > 6 and cfg[6] and r < cfg[6]:
        return False                # v108: a seventh element r_from - off before that round (fano A: TF's r5-11 spiker
        #                             is already met by my opening spikes; the target is its r18+ walker)
    r2, keep, cap, walk = cfg[0], cfg[1], cfg[2], cfg[3]
    h2 = cfg[5] if len(cfg) > 5 and cfg[5] else 0
    me = ct.get_team()
    seen = set()
    far = set()                     # enemy builders within h2 but outside r2 (healer candidates only)
    mine_b = []
    try:
        for u in ct.get_nearby_units():
            if ct.get_entity_type(u) != EntityType.BUILDER_BOT:
                continue
            q = ct.get_position(u)
            if ct.get_team(u) == me:
                mine_b.append((q.x, q.y))
            else:
                d2 = (q.x - c[0]) ** 2 + (q.y - c[1]) ** 2
                if d2 <= r2:
                    seen.add((q.x, q.y))
                elif d2 <= h2:
                    far.add((q.x, q.y))
    except Exception:
        return False
    prev = b.ic_prev if b.ic_prev_r == r - 1 else set()
    b.ic_prev = seen
    b.ic_prev_r = r
    own = seen                      # v108: my own sight (before track.share adds shared foes)
    if own and len(cfg) > 9 and cfg[9]:
        b.ic_seen = r                # v128 hold: the last round I saw an enemy builder within r2 myself
    shared = set()                  # track.share (P1): lingering intruders of the board I do not see myself
    if b.trk_cfg:
        foetrack.note(b, r, sorted(seen))
        for e in foetrack.foes(b, r):
            q = e["p"]
            if q not in seen and (q[0] - c[0]) ** 2 + (q[1] - c[1]) ** 2 <= r2 and foetrack.held(b, e) and \
                    not ct.is_in_vision(Position(q[0], q[1])):
                shared.add(q)
        seen = seen | shared
    if len(cfg) > 7 and cfg[7]:
        # v108: an eighth element r_arm - this builder intercepts only after it has itself seen an enemy builder within
        # r2 of my core by round r_arm (samso A: TF's thrown builder lands (9,10) r8 and walks past my core r19-27; the
        # V75 mirror's / SPIKER's builders come in r41+ / r56+, and intercepting them lost 6/6 and 6/6). Mark: DL
        # land.intercept arm.
        if not getattr(b, "ic_armed", False):
            if own and r <= cfg[7]:
                b.ic_armed = True
                q = min(own)
                dl(b.cfg, ct, "land.intercept", "arm", "foe=%d,%d" % (q[0], q[1]), q, b)
            else:
                return False
    if b.ic_k >= cap or r - b.ic_r < 4:
        return False
    still = len(cfg) > 8 and cfg[8]
    if still:
        # v121: a ninth element `still` - a foe only where it STOPS: an enemy builder this builder saw on the very same
        # tile in its last turn too (a walker moves a tile a round, so "Chebyshev 1 of last turn's tile" holds all along
        # its walk). samso A v84-v88 (server, 4 games): TF's walker saw the r20 spikes on its walk and went round them
        # (the spikes and the chase cost my (7,9) Ti harvester: Ti collected 0 to r150), then stood (7,1) r40-44,
        # (4,1) r47-52, (5,4) r86-96 to build its sentinels. Mark: the spike / go detail says st=1.
        foes = [q for q in own if q in prev]
    else:
        foes = [q for q in seen if any(_cheb(q, o) <= 1 for o in prev) or q in shared]
    if not foes and not (h2 and (seen or far)):
        return False
    try:
        sp = []
        dmg = set()                 # damaged enemy buildings (h2 only)
        for bid in ct.get_nearby_buildings():
            t = ct.get_team(bid)
            if t == me:
                if ct.get_entity_type(bid) == EntityType.SPIKE:
                    q = ct.get_position(bid)
                    sp.append((q.x, q.y))
            elif h2 and ct.get_hp(bid) < ct.get_max_hp(bid):
                q = ct.get_position(bid)
                dmg.add((q.x, q.y))
        heal = set()
        if dmg:
            for q in seen | far:
                if any((q[0] + dx, q[1] + dy) in dmg for dx, dy in N4):
                    heal.add(q)
        if heal:
            foes = foes + [q for q in heal if q not in foes]
        foes = [q for q in foes if not any(_cheb(q, s) <= 1 for s in sp)]
        if not foes:
            return False
        if ct.get_global_resources() - ct.get_spike_cost() < keep:
            return False
    except Exception:
        return False
    mem = b.mem
    W, H = b.W, b.H
    cands = []
    for q in foes:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                x, y = q[0] + dx, q[1] + dy
                if (dx or dy) and 0 <= x < W and 0 <= y < H:
                    v = y * W + x
                    if mem.env[v] in (2, 3, 4, 5) or mem.bkind[v] != 0 or (x, y) in seen or (x, y) in far or \
                            (x, y) in mine_b:
                        continue
                    # not inside my 2x2 core block
                    if c[0] <= x <= c[0] + 1 and c[1] <= y <= c[1] + 1:
                        continue
                    n = sum(1 for f in foes if _cheb(f, (x, y)) <= 1)
                    cands.append((0 if q in heal else 1, -n, x, y, q))
    if not cands:
        return False
    cands.sort()
    pos = ct.get_position()
    here = (pos.x, pos.y)
    if ct.can_act():
        for (_h, _n, x, y, q) in cands:
            if _cheb(here, (x, y)) <= 1:
                P = Position(x, y)
                try:
                    ok = ct.can_build_spike(P)
                except Exception:
                    ok = False
                if ok:
                    ct.build_spike(P)
                    mem.set_building(y * W + x, -1, K_TUR, 1, 0)
                    b.did = True
                    b.ic_k += 1
                    b.ic_r = r
                    b.ic_go = None
                    b.stats["icpt_spike"] = b.stats.get("icpt_spike", 0) + 1
                    if q in heal:
                        b.stats["icpt_heal"] = b.stats.get("icpt_heal", 0) + 1
                    dl(b.cfg, ct, "land.intercept", "spike", "at=%d,%d foe=%d,%d ti=%d h=%d%s" % (
                        x, y, q[0], q[1], ct.get_global_resources(), 1 if q in heal else 0, ST[bool(still)]), (x, y), b)
                    if q in shared:
                        dl(b.cfg, ct, "track.share", "use", "spike foe=%d,%d" % q, (x, y), b)
                    return True
    # walk: only the nearest of my builders I see, within `walk` (Chebyshev) of the foe
    tgt = min(foes, key=lambda q: (0 if q in heal else 1, _cheb(here, q)))
    d = _cheb(here, tgt)
    if d > walk or any(_cheb(o, tgt) < d for o in mine_b if o != here):
        return False
    if b.ic_go is not None and b.ic_go[0] == tgt and r - b.ic_go[1] > TRY:
        return False
    if b.ic_go is None or b.ic_go[0] != tgt:
        b.ic_go = (tgt, r)
        dl(b.cfg, ct, "land.intercept", "go", "foe=%d,%d h=%d%s" % (tgt[0], tgt[1], 1 if tgt in heal else 0, ST[bool(still)]),
           tgt, b)
        if tgt in shared:
            b.stats["trk_use"] = b.stats.get("trk_use", 0) + 1
            dl(b.cfg, ct, "track.share", "use", "go foe=%d,%d" % tgt, tgt, b)
    stands = set()
    for (_h, _n, x, y, q) in cands:
        if q != tgt:
            continue
        for dx, dy in N4:
            sx, sy = x + dx, y + dy
            if 0 <= sx < W and 0 <= sy < H and mem.env[sy * W + sx] not in (2, 5) and (sx, sy) not in seen \
                    and (sx, sy) not in far:
                stands.add(sy * W + sx)
    if not stands:
        return False
    res = b.go(ct, stands, ("icpt", tgt[1] * W + tgt[0]))
    return res in ("moved", "wait")


def step(b, ct, r):
    """True when the turn is used: _step (a spike or a step toward its tile), else the v128 hold (tenth element)."""
    if _step(b, ct, r):
        return True
    cfg = b.ic_cfg
    if len(cfg) <= 9 or not cfg[9]:
        return False
    if len(cfg) > 6 and cfg[6] and b.start_round < cfg[6]:
        return False                # only builders born from r_from on (home.guard's guards, late respawns) hold
    seen_r = getattr(b, "ic_seen", None)
    if seen_r is None or r - seen_r > cfg[9] or b.ic_k >= cfg[2]:
        return False
    c = b.core_xy()
    if c is None:
        return False
    pos = ct.get_position()
    d = max(max(c[0] - pos.x, pos.x - c[0] - 1, 0), max(c[1] - pos.y, pos.y - c[1] - 1, 0))
    if not getattr(b, "ic_hold_mk", False):
        b.ic_hold_mk = True
        dl(b.cfg, ct, "land.intercept", "hold", "seen=r%d d=%d k=%d" % (seen_r, d, b.ic_k), None, b)
    if d <= 2:
        return True                 # home: the turn is kept for the intercept (no work branch)
    W, H = b.W, b.H
    goals = set()
    for x in range(c[0] - 2, c[0] + 4):
        for y in range(c[1] - 2, c[1] + 4):
            if 0 <= x < W and 0 <= y < H and not (c[0] <= x <= c[0] + 1 and c[1] <= y <= c[1] + 1) and \
                    b.mem.env[y * W + x] not in (2, 5):
                goals.add(y * W + x)
    if not goals:
        return False
    res = b.go(ct, goals, ("ichold", 0))
    return res in ("moved", "wait")
