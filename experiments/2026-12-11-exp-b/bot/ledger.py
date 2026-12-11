"""Income ledger, the user's "cost calculator" (docs/RULINGS.md 2026-12-04 15:4x, 16:1x): Ti a round that our lines
bring, an estimate of the enemy's, what we keep cut on their side and they on ours, and the running titanium_collected
difference (the first tiebreak, docs/florent-docs.md 813).

Engine facts used (docs/florent-docs.md): a harvester gives one 10 Ti stack every 4 rounds (1219, 1223) when a building
takes it, so a harvester linked to the core is worth 2.5 Ti a round; passive income is 10 Ti / 4 rounds (1326) and is not
part of titanium_collected (replays: 0 collected at r100 with no harvester, scratchpad r130top summary); costs scale
+1% a conveyor, +5% a harvester, +10% a spike, +20% a builder (1334). The enemy's titanium is not visible
(get_global_resources is our own team, 1450), so their side is estimated from what this unit has seen:

  - every Ti ore tile known, and its mirror image once the map symmetry is settled (symm.py), is given to the side whose
    core is nearer;
  - an enemy-side ore tile seen with an enemy harvester counts 1 (kept until seen gone); seen without one counts 0
    for STALE rounds after the last look; never seen or looked at long ago, it counts the share of our own-side ore that
    carries our harvesters (the mirror prior: the enemy plays the same map);
  - an enemy conveyor we saw gone (ecut) unlinks the enemy harvesters that fed through it (reverse walk of the enemy
    conveyors we remember) for REBUILD rounds after we last saw the gap.

Each unit keeps its own ledger in its own mem (no store slot is free, comms.py; a builder that sees an enemy line holds
what it saw). Cost: one pass over the vision tiles (in mem.sense) and, once a round when asked, one pass over the known
Ti ore. Calibrated on the server replays r133-r142 by tools/ledger_eval.py."""
from array import array

import symm
from const import E_TI, E_UNK, K_CONV, K_CORE, K_HARV, K_SPLIT, T_ENEMY, T_OWN, CD

RATE = 2.5          # Ti a round from one linked Ti harvester (10 per 4 rounds)
PASSIVE = 2.5       # passive income, 10 per 4 rounds (docs/florent-docs.md 1326); not in titanium_collected
STALE = 60          # rounds a look at an empty enemy ore tile stays trusted (tools/ledger_eval.py)
REBUILD = 10        # rounds a cut enemy piece is taken as still cut after we last saw the gap (tools/ledger_eval.py)
YIELD_E = 0.95      # share of 2.5 Ti a round a counted enemy harvester delivers (stalls, ramp; tools/ledger_eval.py)
YIELD_O = 0.85      # the same for ours
MAX_WALKS = 16      # cut belts walked back per round, latest first (CPU bound; a 60-tile walk each)
PRIOR_K = 1.3       # unseen enemy ore tile = PRIOR_K x our own-side harvested share (tools/ledger_eval.py)


class Ledger:
    __slots__ = ("seen", "ti", "ecut", "cum_our", "cum_en", "cum_dealt", "cum_taken", "last", "cache", "mir", "mkey")

    def __init__(self, n):
        self.seen = array("h", [-1]) * n   # last round each tile was in this unit's vision
        self.ti = set()                     # Ti ore tiles seen
        self.ecut = {}                      # enemy harvester / conveyor tile seen gone -> [kind 'h'/'c', gone, confirm, dir]
        self.cum_our = 0.0                  # estimated titanium_collected, ours (from the first round this unit lived)
        self.cum_en = 0.0                   # estimated titanium_collected, theirs
        self.cum_dealt = 0.0                # Ti we kept from them by cuts
        self.cum_taken = 0.0                # Ti they kept from us
        self.last = -1
        self.cache = None                   # (round, values)
        self.mir = ()                       # (own-side ore, enemy-side ore) for the current symmetry / ore knowledge
        self.mkey = None


def attach(m):
    m.lg = Ledger(m.N)
    m.ecut = m.lg.ecut


def observe(m, r, gone):
    """Called by mem.sense after the vision pass. gone: {tile: (kind, dir)} of enemy harvesters / conveyors /
    splitters that stood on a tile in vision last time and are not there now."""
    L = m.lg
    seen, env, bk, bt = L.seen, m.env, m.bk, m.bt
    ti = L.ti
    ecut = L.ecut
    for i in m.vis:
        seen[i] = r
        if env[i] == E_TI:
            ti.add(i)
        if i in ecut:
            if bt[i] == T_ENEMY and bk[i] != 0:
                del ecut[i]                 # rebuilt
            else:
                ecut[i][2] = r              # still cut
    for i, (k, d) in gone.items():
        ecut[i] = ["h" if k == K_HARV else "c", r, r, d]
    # once a round: integrate the estimates
    if r != L.last:
        v = values(m, r)
        n = 1 if L.last < 0 else max(1, r - L.last)
        L.cum_our += v[0] * n
        L.cum_en += v[1] * n
        L.cum_dealt += v[2] * n
        L.cum_taken += v[3] * n
        L.last = r


def _sides(m, L):
    """(own-side Ti ore, enemy-side Ti ore), mirror images included once the symmetry is settled."""
    key = (len(L.ti), len(m.syms), m.core, m.ecore)
    if key == L.mkey:
        return L.mir
    W, H = m.W, m.H
    core = m.core
    ec = symm.agreed_core(m.syms, W, H, core, m.ecore)
    if ec is None and core is not None:
        ec = symm.core_image(W, H, core, m.syms[0])
    tiles = set(L.ti)
    s = m.syms[0]                           # settled, or the same first-candidate guess as the enemy core above
    for i in L.ti:
        tiles.add(symm.image(W, H, i, s))
    own, en = [], []
    if core is not None and ec is not None:
        cx, cy = core[0] + 0.5, core[1] + 0.5
        ex, ey = ec[0] + 0.5, ec[1] + 0.5
        for i in tiles:
            x, y = i % W, i // W
            if (x - ex) ** 2 + (y - ey) ** 2 < (x - cx) ** 2 + (y - cy) ** 2:
                en.append(i)
            else:
                own.append(i)
    L.mkey = key
    L.mir = (own, en)
    return L.mir

_NBCD = {}          # (W, H) -> per-tile (neighbour, CD index) in CD order (_upstream)


def _upstream(m, start, team, harv_ok):
    """Harvesters (tiles) whose output reaches tile start through the conveyors / splitters of team we remember:
    walk back from start over belts pointing at the current tile, then take the harvesters beside any of them."""
    W, H, bk, bt, bdir = m.W, m.H, m.bk, m.bt, m.bdir
    nbt = _NBCD.get((W, H))
    if nbt is None:
        nbt = []
        for i in range(W * H):
            x, y = i % W, i // W
            nbt.append(tuple(((y + dy) * W + x + dx, d) for d, (dx, dy) in enumerate(CD)
                             if 0 <= x + dx < W and 0 <= y + dy < H))
        _NBCD[(W, H)] = nbt
    todo = [start]
    seen = {start}
    out = set()
    while todo:
        i = todo.pop()
        for j, d in nbt[i]:
            if j in seen:
                continue
            k = bk[j]
            if bt[j] != team:
                continue
            if k == K_HARV:
                if harv_ok(j):
                    out.add(j)
            elif (k == K_CONV and bdir[j] and (bdir[j] - 1 + 2) % 4 == d) or k == K_SPLIT:
                # belt at j facing back toward i (its facing is the opposite of the step i -> j)
                seen.add(j)
                todo.append(j)
        if len(seen) > 60:
            break
    return out


def values(m, r):
    """(our harvest Ti a round, enemy harvest Ti a round, Ti a round we keep cut on them, Ti a round they keep cut on
    us, enemy harvesters counted, enemy harvesters unlinked by our cuts). Cached per round."""
    L = m.lg
    if L.cache is not None and L.cache[0] == r:
        return L.cache[1]
    env, bk, bt, seen = m.env, m.bk, m.bt, L.seen
    own_side, en_side = _sides(m, L)
    # ours: harvesters we remember on Ti, not seen broken, minus those behind a broken conveyor of ours
    broken = m.broken
    ours = [h for h in m.harv if env[h] == E_TI and h not in broken]
    o_cut = 0
    if broken:
        behind = set()
        walks = 0
        for i, v in sorted(broken.items(), key=lambda kv: -kv[1][2]):   # latest breaks first
            if v[0] == "c" and m.core is not None and r - v[2] <= 2 * min(m.man(i, c) for c in m.core_tiles(m.core)) + 2:
                # the repair window (user 2026-12-04 19:0x): a cut d tiles from the core stops nothing at the core for
                # d rounds (the stacks already past it still arrive), and a builder from the core puts the 3 Ti
                # conveyor back after about d rounds' walk + 1 build, its first stack d rounds later. Inside that
                # window the line is still counted, so heal / raid / sentry prices do not jump at every cut; a break
                # older than that (an enemy spike holding it, no repair) is a real cut.
                continue
            if v[0] == "c" and walks < 2 * MAX_WALKS:
                walks += 1
                behind |= _upstream(m, i, T_OWN, lambda j: j not in broken)
        o_cut = len(behind)
    o_h = sum(1 for v in broken.values() if v[0] == "h")
    our_n = max(0, len(ours) - o_cut)
    # the mirror prior: share of our own-side ore that carries our harvesters
    n_own = len(own_side)
    p = 0.0
    if n_own:
        p = min(1.0, PRIOR_K * sum(1 for i in own_side if bk[i] == K_HARV and bt[i] == T_OWN) / n_own)
    en = 0.0
    for i in en_side:
        if bt[i] == T_ENEMY and bk[i] == K_HARV:
            en += 1
        elif seen[i] >= 0 and r - seen[i] <= STALE:
            pass
        else:
            en += p
    for i in own_side:                      # enemy harvesters on our side of the map
        if bt[i] == T_ENEMY and bk[i] == K_HARV:
            en += 1
    # our cuts on them
    e_h = 0
    e_c = 0                                 # enemy harvesters we saw feeding a cut belt (unlinked)
    e_l = 0                                 # cut belts whose harvesters we never saw: one line each (value only)
    if L.ecut:
        behind = set()
        walks = 0
        for i in [i for i, c in L.ecut.items() if r - c[2] > REBUILD]:
            del L.ecut[i]                   # taken as rebuilt (bounded memory and CPU)
        for i, c in sorted(L.ecut.items(), key=lambda kv: -kv[1][2]):   # latest seen gaps first
            if c[0] == "h":
                e_h += 1
            elif walks < MAX_WALKS:
                walks += 1
                up = _upstream(m, i, T_ENEMY, lambda j: True)
                behind |= up
                if not up:
                    e_l += 1
        e_c = len(behind)
    linked = max(0.0, en - e_c)
    out = (YIELD_O * RATE * our_n, YIELD_E * RATE * linked, RATE * (e_h + e_c + e_l), RATE * (o_h + o_cut),
           en, e_c)
    L.cache = (r, out)
    return out


# ---------------------------------------------------------------- API (sentry.py and marks)
def our_income(m):
    """Our Ti a round: linked harvesters x 2.5 x yield, plus passive."""
    return values(m, m.round)[0] + PASSIVE


def enemy_income_est(m):
    """Estimated enemy Ti a round: linked harvesters x 2.5 x yield, plus passive."""
    return values(m, m.round)[1] + PASSIVE


def own_income(m):
    """Harvest part of our income (Ti a round)."""
    return values(m, m.round)[0]


def theirs_cut(m):
    """Ti a round we keep from the enemy: their harvesters gone and harvesters behind their cut conveyors."""
    return values(m, m.round)[2]


def ours_cut(m):
    """Ti a round the enemy keeps from us: our harvesters gone and our harvesters behind our broken conveyors."""
    return values(m, m.round)[3]


def cut_lead(m):
    """Positive: we keep more enemy income cut than they keep of ours (Ti a round)."""
    v = values(m, m.round)
    return v[2] - v[3]


def lead(m):
    """Estimated titanium_collected difference (ours - theirs) since this unit started: the first tiebreak."""
    L = m.lg
    return L.cum_our - L.cum_en


def line_values(m):
    """Per-line values for the sentry code: {tile: Ti a round} of our harvesters (each worth RATE while linked) and of
    the enemy cuts we hold ({cut tile: Ti a round it keeps from them})."""
    r = m.round
    values(m, r)
    out = {}
    for h in m.harv:
        if m.env[h] == E_TI and h not in m.broken:
            out[h] = RATE
    for i, c in m.lg.ecut.items():
        if r - c[2] > REBUILD:
            continue
        if c[0] == "h":
            out[i] = -RATE
        else:
            out[i] = -RATE * max(1, len(_upstream(m, i, T_ENEMY, lambda j: True)))
    return out


SPIKE_LIFE = 16     # rounds our side-spike needs on an enemy spike: 40 HP / 12 a strike = 4 strikes, reload 4
RESPONSE = 8        # rounds to walk to the spike and lay that side-spike (a builder beside our line)
                    # (spike: HP 40, damage 12 to all 8 neighbours, reload 4; docs/florent-docs.md 1119)


def free_ore(m):
    """Our-half Ti ore tiles this unit has seen empty (no building, no enemy spike beside): (count, Chebyshev steps
    from our core to the nearest)."""
    own_side, _ = _sides(m, m.lg)
    env, bk = m.env, m.bk
    n, best = 0, 99
    for i in own_side:
        if env[i] != E_TI or bk[i] != 0:
            continue
        if m.eturret and m.spike_danger(i):
            continue
        n += 1
        if m.core is not None:
            best = min(best, m.core_cheb(i, m.core))
    return n, (best if n else 0)


def sentry_pays(m, r, at_risk, builder_cost, scale, harv_cost=None, life=None, walk=None):
    """A sentry builder pays when what it saves beats what it costs plus what the same Ti would earn elsewhere
    (coordinator 2026-12-04, sentry agent finding: early sentries cost 3-8 harvesters at r150 while free ore was open).
    All three over the rounds left, with each benefit bounded by how long it lasts:
      saved   = at_risk x T + the harvesters we would buy again (at_risk / 2.5 x harvester cost)
                (+ the income already cut on us, x T, when the cut ledger is behind), where T = min(rounds left, life):
                the threat lasts life = RESPONSE + SPIKE_LIFE rounds, the time our side-spike answer needs to clear an
                enemy spike; after that the line is ours again with or without a sentry;
      price   = builder cost + its +20% scale tax on everything we build while it stands (docs/florent-docs.md 1334),
                our income x T x 0.2 / (scale + 0.2): released after the threat, the sentry stops taxing;
      forgone = with free Ti ore known on our half, the harvesters the same Ti buys (builder cost / harvester cost, at
                least one, at most the free tiles) earn 2.5 a round from the walk to the nearest one until the game
                ends, less their own price: a harvester keeps paying after any threat is gone.
    Pays when saved > price + forgone. Returns (pays, saved, price + forgone); the signature of a844374 still works
    (harv_cost, life, walk default to 20 x scale, RESPONSE + SPIKE_LIFE and the core's distance to the free ore)."""
    left = max(0, 1000 - r)
    if left <= 0 or at_risk <= 0:
        return False, 0, 0
    if life is None:
        life = RESPONSE + SPIKE_LIFE
    if harv_cost is None:
        harv_cost = int(20 * (scale if scale > 0 else 1.0))
    T = min(left, life)
    inc = our_income(m)
    saved = (at_risk + max(0.0, -cut_lead(m))) * T + (at_risk / RATE) * harv_cost
    price = builder_cost + inc * T * 0.2 / (scale + 0.2)
    n_free, d_free = free_ore(m)
    forgone = 0.0
    if n_free:
        k = min(n_free, max(1, builder_cost // max(1, harv_cost)))
        w = d_free if walk is None else walk
        forgone = max(0.0, k * (RATE * max(0, left - w) - harv_cost))
    cost = price + forgone
    return saved > cost, int(saved), int(cost)


def mark_args(m):
    """The LEDGER replay mark: our income, enemy estimate, cut Ti a round both ways, cumulative cut Ti, tiebreak lead."""
    v = values(m, m.round)
    L = m.lg
    return ("our=%.1f" % (v[0] + PASSIVE), "en=%.1f" % (v[1] + PASSIVE), "enh=%.1f" % v[4],
            "dealt=%.1f" % v[2], "taken=%.1f" % v[3], "cdealt=%d" % L.cum_dealt, "ctaken=%d" % L.cum_taken,
            "lead=%d" % lead(m))
