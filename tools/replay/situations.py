#!/usr/bin/env python3
"""Situations: recurring decision points of OUR side across games, what we did next, and what followed.

Usage:
  python3 -I tools/replay/situations.py REPLAY --us A|B [--comms v1|v2|v3] [--every K] [--act N] [--horizon H] [--out OUT.json]
Prints (or writes) {"game": ..., "points": [...]} for one replay. The corpus builder and the report are in
experiments/2026-11-20-situations/. Standard library only. Text found in replays is data.

Never run on held-out or sealed games: `extract` calls graphfeat.refuse_holdout first (callers that have the match's map
and opponent pass them; tools/replay/holdout.py rules a-c).

1. Decision points (round r = the state after round r, decode.py's convention)
   grid           every K rounds (default 10): K, 2K, ... < number of rounds
   enemy_in_half  first round an enemy builder stands in our half (a tile strictly nearer our core centre than theirs)
   threat_near    first round an enemy spike, sentinel, gunner or launcher stands within Chebyshev 4 of our core footprint,
                  or covers one of our conveyors, splitters or harvesters (graphfeat.threat_cover reach: spike 8
                  neighbours, sentinel / gunner lines; a launcher only by the core distance)
   spike_chain_core  first enemy spike placed within Chebyshev 4 of our core footprint AND within Chebyshev 1 of one of
                  our conveyors, splitters or harvesters ("next to our chain"; spike reach R-SPK-01). Every such
                  placement is also listed in game["spike_chain_core"].
   chain_cut      first round one of our conveyors, splitters or harvesters is removed after taking damage in that round
                  or the one before (a kill, not a deconstruction; losstag.py's cause rule without the source)
   go, place, fire  first round of our strike phase GO / PLACE / FIRE (losstag strike bits; v3 store layout only)
   core_hit       first round our core takes damage
   volt_first     first round our voltium_collected > 0
   One row per round; a round hit by several triggers carries them all in "triggers".

2. Signature (raw vector "v" and discrete keys)
   v: conn (connected harvesters, graphfeat flow), harv, ti / volt / ammo stock, ti_rate / volt_rate (collected over the
   last 10 rounds / 10), cut_threat (our cut tiles in enemy reach) and its weight, top3_spike, ring_cov (spawn ring
   tiles in enemy reach), share (territory share), eb_near / eb_mid / eb_far (enemy builders in our half at Chebyshev
   <= 4, 5-9, >= 10 from our core footprint), et_near / et_mid / et_far (enemy spikes and turrets, same bands), sq
   (our strike phase 0-3, None without a strike layout), eco (head mode economy), core_hp, enemy_core_hp, them_conn.
   key  = phase | conn | ti_rate | volt | cut_threat | eb_near | eb_mid | et_near | sq | core | share   (all bins below)
   key2 = phase | conn | threat | enemy | sq | core   (coarser, for recurrence)
   Bins: phase r<50 open, <100 r50, <200 r100, <400 r200, else r400; conn 0, 1-2, 3-5, 6+; ti_rate 0, <5, 5+;
   volt none / some (stock + ammo > 0); cut_threat 0 / 1+; eb, et 0 / 1+; sq -, 0..3; core full (500) / hurt (>=250) /
   low; share lo (<0.4) / mid / hi (>0.6); threat (key2) none / cut (cut_threat > 0) / near (et_near > 0, no cut) ;
   enemy (key2) none / far (builders in our half, none within 4) / near.
   The bins are choices of this tool, not game rules.

3. Our action in (r, r+N] (default N = 20), from the replay events of our team
   counts: built (per kind, our half / their half), attacks (on enemy buildings / builders in our half, in their half, on
   the enemy core), heals, fires (per kind), go (strike phase rose in the window), spawns.
   Primary label "act" by priority:
     counter  attacked an enemy building in our half, or placed a spike, sentinel, gunner, launcher or barrier in our half
     heal     healed anything
     strike   strike phase rose, or attacked anything in their half or their core, or our sentinel / gunner / launcher
              fired, or placed a turret in their half
     expand   built a harvester
     chain    built a conveyor or splitter
     idle     none of the above
   "acts" is the sorted set of every label that applies (the primary is its first by priority).

4. Downstream over (r, r+H] (default H = 50; clipped at the last round, "h" says how many rounds were seen)
   d_conn (connected harvesters at r+H minus at r), ti_share_next (our titanium collected / both sides' collected over
   the window; None when nobody collected), ti_share_prev (same over (r-H, r]), d_share (next - prev), d_core (our core
   HP change), d_enemy_core, sq_after, and the game's outcome "won"."""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import decode  # noqa: E402
import graphfeat as gf  # noqa: E402
import losstag  # noqa: E402

TURRETS = ("spike", "sentinel", "gunner", "launcher")
CHAIN = ("conveyor", "splitter", "harvester")
DEFENCE = TURRETS + ("barrier",)
LABELS = ("counter", "heal", "strike", "expand", "chain", "idle")
NEAR, MID = 4, 9
CORE_HP = 500


# ---------------------------------------------------------------- geometry

def cheb_core(p, core):
    """Chebyshev distance from tile p to the 2x2 core footprint whose top-left tile is `core`."""
    cx, cy = core
    dx = max(cx - p[0], 0, p[0] - (cx + 1))
    dy = max(cy - p[1], 0, p[1] - (cy + 1))
    return max(dx, dy)


def in_half(p, core_us, core_them):
    """Strictly nearer our core centre than theirs (squared Euclidean distance to the 2x2 centres)."""
    if core_us is None or core_them is None:
        return False
    au = (p[0] - core_us[0] - 0.5) ** 2 + (p[1] - core_us[1] - 0.5) ** 2
    at = (p[0] - core_them[0] - 0.5) ** 2 + (p[1] - core_them[1] - 0.5) ** 2
    return au < at


def band(d):
    return "near" if d <= NEAR else ("mid" if d <= MID else "far")


# ---------------------------------------------------------------- bins and keys

def bin_phase(r):
    return "open" if r < 50 else "r50" if r < 100 else "r100" if r < 200 else "r200" if r < 400 else "r400"


def bin_conn(c):
    return "0" if c <= 0 else "1-2" if c <= 2 else "3-5" if c <= 5 else "6+"


def bin_rate(x):
    return "0" if x <= 0 else "<5" if x < 5 else "5+"


def bin_core(hp):
    return "full" if hp >= CORE_HP else "hurt" if hp >= 250 else "low"


def bin_share(s):
    if s is None:
        return "-"
    return "lo" if s < 0.4 else "hi" if s > 0.6 else "mid"


def keys(r, v):
    sq = "-" if v["sq"] is None else str(v["sq"])
    k = "|".join([bin_phase(r), "c" + bin_conn(v["conn"]), "ti" + bin_rate(v["ti_rate"]),
                  "v" + ("some" if v["volt"] + v["ammo"] > 0 else "none"),
                  "cut" + ("1+" if v["cut_threat"] else "0"), "ebn" + ("1+" if v["eb_near"] else "0"),
                  "ebm" + ("1+" if v["eb_mid"] else "0"), "etn" + ("1+" if v["et_near"] else "0"), "sq" + sq,
                  "core-" + bin_core(v["core_hp"]), "sh-" + bin_share(v["share"])])
    threat = "cut" if v["cut_threat"] else ("near" if v["et_near"] else "none")
    enemy = "near" if v["eb_near"] else ("far" if (v["eb_mid"] or v["eb_far"]) else "none")
    k2 = "|".join([bin_phase(r), "c" + bin_conn(v["conn"]), "thr-" + threat, "en-" + enemy, "sq" + sq,
                   "core-" + bin_core(v["core_hp"])])
    return k, k2


# ---------------------------------------------------------------- actions

def label_actions(a):
    """a: action counts of one window (see `actions`). Returns (primary, sorted list of all labels by priority)."""
    out = []
    if a["attack_our_half"] or a["defence_our_half"]:
        out.append("counter")
    if a["heals"]:
        out.append("heal")
    if a["go"] or a["attack_their_half"] or a["attack_core"] or a["turret_fires"] or a["turret_their_half"]:
        out.append("strike")
    if a["built"].get("harvester"):
        out.append("expand")
    if a["built"].get("conveyor") or a["built"].get("splitter"):
        out.append("chain")
    if not out:
        out.append("idle")
    return out[0], out


class Occupancy:
    """Which building stood on a tile in a round (lifetimes of non-bot entities; a core on its 4 tiles)."""

    def __init__(self, lifetimes):
        self.at = {}
        for lf in lifetimes:
            if lf["kind"] == "builder_bot":
                continue
            tiles = [(lf["x"], lf["y"])]
            if lf["kind"] == "core":
                tiles = [(lf["x"] + dx, lf["y"] + dy) for dx in (0, 1) for dy in (0, 1)]
            for p in tiles:
                self.at.setdefault(p, []).append((lf["born"], lf["died"], lf["team"], lf["kind"]))

    def who(self, p, r):
        for born, died, team, kind in self.at.get(p, ()):
            if born <= r and (died is None or r <= died):
                return team, kind
        return None


def actions(ev_by_round, r0, r1, us, cores, occ, phase):
    """Our action counts in rounds (r0, r1]."""
    them = gf.other(us)
    a = {"built": {}, "built_their_half": {}, "defence_our_half": 0, "turret_their_half": 0, "attack_our_half": 0,
         "attack_their_half": 0, "attack_core": 0, "heals": 0, "turret_fires": 0, "spike_fires": 0, "go": 0, "spawns": 0}
    for r in range(r0 + 1, r1 + 1):
        for e in ev_by_round.get(r, ()):
            k = e[1]
            if k == "place" and e[3] == us:
                kind, p = e[4], (e[5], e[6])
                if kind == "builder_bot":
                    a["spawns"] += 1
                    continue
                ours = in_half(p, cores.get(us), cores.get(them))
                a["built"][kind] = a["built"].get(kind, 0) + 1
                if not ours:
                    a["built_their_half"][kind] = a["built_their_half"].get(kind, 0) + 1
                if kind in DEFENCE and ours:
                    a["defence_our_half"] += 1
                if kind in TURRETS and kind != "spike" and not ours:
                    a["turret_their_half"] += 1
            elif k == "attack" and e[3] == us:
                p = (e[6], e[7])
                w = occ.who(p, r)
                if w and w[0] == them and w[1] == "core":
                    a["attack_core"] += 1
                elif w and w[0] == them:
                    if in_half(p, cores.get(us), cores.get(them)):
                        a["attack_our_half"] += 1
                    else:
                        a["attack_their_half"] += 1
            elif k == "heal" and e[3] == us:
                a["heals"] += 1
            elif k == "fire" and e[2] == us:
                if e[3] == "spike":
                    a["spike_fires"] += 1
                elif e[3] in TURRETS:
                    a["turret_fires"] += 1
    if phase is not None:
        p0 = phase[min(r0, len(phase) - 1)]
        p1 = max((phase[x] or 0) for x in range(r0, min(r1, len(phase) - 1) + 1)) if phase else 0
        a["go"] = 1 if (p0 or 0) < p1 else 0
    return a


# ---------------------------------------------------------------- one replay

def strike_phase(comm, layout):
    """Per round our strike phase (bits 18-20) and economy flag (mode bits 14-16 == 1); None without a strike layout."""
    if layout != "v3":
        return None, None
    ph, eco = [], []
    last_p, last_e = None, None
    for v in comm:
        if v is not None and (v >> 24) & 1:
            last_p, last_e = (v >> 18) & 7, ((v >> 14) & 7) == 1
        ph.append(last_p)
        eco.append(last_e)
    return ph, eco


def extract(path, us, comms="v3", every=10, act_n=20, horizon=50, map_name=None, opponent_id=None, check_holdout=True):
    """Decision points of one replay from the view of `us`. comms: our store layout (v1 / v2 / v3); v1 and v2 have no
    strike. Raises SystemExit (graphfeat.refuse_holdout) on a held-out or sealed game."""
    if check_holdout:
        gf.refuse_holdout(path, map_name, opponent_id)
    them = gf.other(us)
    D = decode.decode(path, True)
    rows = D["rounds"]
    N = len(rows)
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    occ = Occupancy(D["lifetimes"])
    ev_by_round = {}
    for e in D["events"]:
        ev_by_round.setdefault(e[0], []).append(e)
    comm = losstag.read_comm(path, us)
    layout = losstag.detect_layout(comm, cores.get(us))
    if comms in ("v1", "v2") or layout != "v3":
        phase, eco = None, None
    else:
        phase, eco = strike_phase(comm, "v3")

    # triggers known from events and the store
    trig = {}

    def add(r, name):
        if r is not None and 0 <= r < N:
            trig.setdefault(r, [])
            if name not in trig[r]:
                trig[r].append(name)
    for r in range(every, N, every):
        add(r, "grid")
    if phase is not None:
        for k, name in ((1, "go"), (2, "place"), (3, "fire")):
            add(next((r for r, p in enumerate(phase) if p is not None and p >= k), None), name)
    dmg = {}
    for e in D["events"]:
        if e[1] == "damage":
            dmg.setdefault(e[2], set()).add(e[0])
    cut_r = core_r = None
    for e in D["events"]:
        if cut_r is None and e[1] == "remove" and e[3] == us and e[4] in CHAIN and (e[0] in dmg.get(e[2], ()) or
                                                                                  e[0] - 1 in dmg.get(e[2], ())):
            cut_r = e[0]
        if core_r is None and e[1] == "damage" and e[3] == us and e[4] == "core":
            core_r = e[0]
    add(cut_r, "chain_cut")
    add(core_r, "core_hit")
    add(next((r for r in range(N) if rows[r][us]["voltium_collected"] > 0), None), "volt_first")

    need_full = set(trig)
    need_conn = set()
    feats, conn_at = {}, {}
    seen_turrets = set()
    half_r = threat_r = spike_r = None
    spike_list = []
    last = None
    for st in gf.iter_states(path):
        r = st.r
        last = st
        cu, ct = cores.get(us), cores.get(them)
        if half_r is None and any(in_half((b["x"], b["y"]), cu, ct) for b in st.bots[them]):
            half_r = r
            add(r, "enemy_in_half")
            need_full.add(r)
        new = [e for e in st.ents if e["team"] == them and e["kind"] in TURRETS and e["id"] not in seen_turrets]
        if new:
            chain_tiles = [p for p, b in st.bld.items() if b["team"] == us and b["kind"] in CHAIN]
            cov = None
            for e in new:
                seen_turrets.add(e["id"])
                p = (e["x"], e["y"])
                dcore = cheb_core(p, cu) if cu else 99
                adj = any(max(abs(p[0] - q[0]), abs(p[1] - q[1])) <= 1 for q in chain_tiles)
                if e["kind"] == "spike" and dcore <= NEAR and adj:
                    spike_list.append({"round": r, "x": p[0], "y": p[1], "core_dist": dcore})
                    if spike_r is None:
                        spike_r = r
                        add(r, "spike_chain_core")
                        need_full.add(r)
                if threat_r is None:
                    hit = dcore <= NEAR
                    if not hit and e["kind"] != "launcher":
                        if cov is None:
                            cov = gf.threat_cover(st, them)
                        hit = any(q in cov for q in chain_tiles)
                    if hit:
                        threat_r = r
                        add(r, "threat_near")
                        need_full.add(r)
        if r in need_full and r not in feats:
            feats[r] = signature(st, us, rows, r, phase, eco, cores)
            conn_at[r] = feats[r]["conn"]
            need_conn.add(min(r + horizon, N - 1))
        if r in need_conn and r not in conn_at:
            conn_at[r] = gf.flow_features(st, us)[0]["connected"]
    if last is not None and (N - 1) not in conn_at:
        conn_at[N - 1] = gf.flow_features(last, us)[0]["connected"]

    res = D["result"]
    won = None if res["winner"] is None else res["winner"] == us
    points = []
    for r in sorted(feats):
        v = feats[r]
        k, k2 = keys(r, v)
        a = actions(ev_by_round, r, min(r + act_n, N - 1), us, cores, occ, phase)
        prim, labels = label_actions(a)
        points.append({"r": r, "triggers": trig.get(r, []), "v": v, "key": k, "key2": k2, "act": prim,
                       "acts": labels, "a": a, "down": downstream(rows, conn_at, r, horizon, us, phase, v["conn"]),
                       "won": won})
    game = {"us": us, "winner": res["winner"], "won": won, "win_condition": res["win_condition"], "turns": res["turns"],
            "layout": layout, "comms": comms, "spike_chain_core": spike_list,
            "first": {"enemy_in_half": half_r, "threat_near": threat_r, "spike_chain_core": spike_r,
                      "chain_cut": cut_r, "core_hit": core_r}}
    return {"game": game, "points": points}


def signature(st, us, rows, r, phase, eco, cores):
    them = gf.other(us)
    f = gf.features(st, us)
    cu, ct = cores.get(us), cores.get(them)
    eb = {"near": 0, "mid": 0, "far": 0}
    et = {"near": 0, "mid": 0, "far": 0}
    for b in st.bots[them]:
        p = (b["x"], b["y"])
        if in_half(p, cu, ct):
            eb[band(cheb_core(p, cu))] += 1
    for e in st.ents:
        if e["team"] == them and e["kind"] in TURRETS:
            p = (e["x"], e["y"])
            if in_half(p, cu, ct):
                et[band(cheb_core(p, cu))] += 1
    row = rows[r][us]
    prev = rows[max(r - 10, 0)][us]
    span = max(min(10, r), 1)
    return {"conn": f["flow"]["connected"], "harv": f["flow"]["harvesters"],
            "ti": row["titanium"], "ti_rate": round((row["titanium_collected"] - prev["titanium_collected"]) / span, 2),
            "volt": row["voltium"], "volt_rate": round((row["voltium_collected"] - prev["voltium_collected"]) / span, 2),
            "ammo": row["ammo"], "cut_threat": f["threat"]["cuts_covered"],
            "cut_threat_w": f["threat"]["cuts_covered_weight"], "top3_spike": f["threat"]["top3_cut_under_spike"],
            "ring_cov": f["threat"]["spawn_ring_covered"], "share": f["frontier"]["share"],
            "eb_near": eb["near"], "eb_mid": eb["mid"], "eb_far": eb["far"],
            "et_near": et["near"], "et_mid": et["mid"], "et_far": et["far"],
            "sq": None if phase is None else phase[r], "eco": None if eco is None else eco[r],
            "core_hp": row["core_hp"], "enemy_core_hp": rows[r][them]["core_hp"], "them_conn": f["them"]["connected"]}


def downstream(rows, conn_at, r, horizon, us, phase, conn_r):
    them = gf.other(us)
    N = len(rows)
    r2 = min(r + horizon, N - 1)
    r0 = max(r - horizon, 0)

    def share(a, b):
        du = rows[b][us]["titanium_collected"] - rows[a][us]["titanium_collected"]
        dt = rows[b][them]["titanium_collected"] - rows[a][them]["titanium_collected"]
        return round(du / (du + dt), 4) if du + dt > 0 else None
    nxt = share(r, r2) if r2 > r else None
    prv = share(r0, r) if r > r0 else None
    return {"h": r2 - r, "d_conn": (conn_at[r2] - conn_r) if r2 in conn_at else None,
            "ti_share_next": nxt, "ti_share_prev": prv,
            "d_share": round(nxt - prv, 4) if nxt is not None and prv is not None else None,
            "d_core": rows[r2][us]["core_hp"] - rows[r][us]["core_hp"],
            "d_enemy_core": rows[r2][them]["core_hp"] - rows[r][them]["core_hp"],
            "sq_after": None if phase is None else phase[r2]}


# ---------------------------------------------------------------- verdicts (associations, not causes)

def _mean(xs):
    return sum(xs) / len(xs) if xs else None


def _sd(xs):
    if len(xs) < 2:
        return None
    m = _mean(xs)
    return (sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5


def signflip_p(d, perms=10000, seed=1, fine=200000):
    """Two-sided p of the mean of paired differences d under sign flips. Exact up to n = 14 (2^14 patterns). Larger n:
    random flips with a fixed seed, `perms` of them, or `fine` of them when the normal approximation of the sign-flip
    distribution (z = sum d / sqrt(sum d^2)) gives p < 0.001, so that a p small enough for Holm over hundreds of tests
    can be resolved (the smallest Monte Carlo p is 1 / (draws + 1)). Ties count as extreme."""
    import random
    from statistics import NormalDist
    n = len(d)
    if n == 0:
        return 1.0
    obs = abs(sum(d))
    if n <= 14:
        cnt = 0
        for m in range(1 << n):
            s = sum(x if (m >> i) & 1 else -x for i, x in enumerate(d))
            if abs(s) >= obs - 1e-12:
                cnt += 1
        return cnt / float(1 << n)
    ss = sum(x * x for x in d)
    if ss == 0:
        return 1.0
    pn = 2 * (1 - NormalDist().cdf(obs / ss ** 0.5))
    draws = fine if pn < 0.001 else perms
    rng = random.Random(seed)
    cnt = 1
    for _ in range(draws):
        bits = rng.getrandbits(n)
        s = 0.0
        for i, x in enumerate(d):
            s += x if (bits >> i) & 1 else -x
        if abs(s) >= obs - 1e-12:
            cnt += 1
    return cnt / float(draws + 1)


def perm_p(x, y, perms=10000, seed=1):
    """Two-sided p of mean(x) - mean(y) under random relabelling (fixed seed); for unpaired game-level samples."""
    import random
    if not x or not y:
        return 1.0
    obs = abs(_mean(x) - _mean(y))
    pool = list(x) + list(y)
    n = len(x)
    rng = random.Random(seed)
    cnt = 1
    for _ in range(perms):
        rng.shuffle(pool)
        if abs(_mean(pool[:n]) - _mean(pool[n:])) >= obs - 1e-12:
            cnt += 1
    return cnt / float(perms + 1)


def holm(ps):
    """Holm-adjusted p values for a list (order kept)."""
    idx = sorted(range(len(ps)), key=lambda i: ps[i])
    out = [None] * len(ps)
    run = 0.0
    m = len(ps)
    for rank, i in enumerate(idx):
        run = max(run, min(1.0, (m - rank) * ps[i]))
        out[i] = run
    return out


def pairs_needed(d, alpha=0.05, m_tests=1, power=0.8):
    """Paired games for `power` to see the observed mean difference at two-sided `alpha` after a Bonferroni split over
    `m_tests` tests (Holm is never stricter than Bonferroni), normal approximation."""
    from statistics import NormalDist
    m, s = _mean(d), _sd(d)
    if not m or not s:
        return None
    za = NormalDist().inv_cdf(1 - alpha / (2.0 * max(1, m_tests)))
    zb = NormalDist().inv_cdf(power)
    return int(((za + zb) * s / abs(m)) ** 2) + 1


def bh(ps):
    """Benjamini-Hochberg q values (order kept). Used only to rank undetermined cells, never for a verdict."""
    m = len(ps)
    idx = sorted(range(m), key=lambda i: ps[i], reverse=True)
    out = [None] * m
    run = 1.0
    for k, i in enumerate(idx):
        run = min(run, ps[i] * m / float(m - k))
        out[i] = run
    return out


def cells(points, key="key2", act="act", metric="ti_share_next", guard="d_core", min_pairs=5, alpha=0.05):
    """Every (situation, action) cell with a verdict. The unit is a game: for a game in which the situation occurs with
    the action AND with some other action, the paired difference is (mean metric after the action) - (mean metric after
    the other actions) in that game. The within-game pairing holds version, opponent, map and seat fixed. Test: sign-flip
    permutation of the paired differences, two-sided; Holm over every tested (cell, metric) pair.
      good          primary metric higher, Holm p < alpha, and the guard (our core HP change) not lower with Holm p < alpha
      mistake       primary metric lower with Holm p < alpha, or the guard lower with Holm p < alpha
      undetermined  fewer than `min_pairs` paired games, or no difference beyond noise.
    A higher primary metric with a guard that is significantly lower is a mistake (the guard decides). Each tested cell
    also gets Benjamini-Hochberg q values (p_bh, p_guard_bh), which only rank the undetermined cells for follow-up.
    Points are rows of `extract` with game ids added ("gid"). Returns a list of cell dicts."""
    by = {}
    for p in points:
        by.setdefault(p[key], []).append(p)
    out = []
    tests = []
    for k, ps in by.items():
        games = {}
        for p in ps:
            games.setdefault(p["gid"], []).append(p)
        acts = sorted(set(p[act] for p in ps), key=LABELS.index)
        for a in acts:
            pr, gd, info = [], [], []
            n_a_games = 0
            for gid, gp in games.items():
                xa = [p["down"][metric] for p in gp if p[act] == a and p["down"][metric] is not None]
                xo = [p["down"][metric] for p in gp if p[act] != a and p["down"][metric] is not None]
                ga = [p["down"][guard] for p in gp if p[act] == a and p["down"][guard] is not None]
                go = [p["down"][guard] for p in gp if p[act] != a and p["down"][guard] is not None]
                if any(p[act] == a for p in gp):
                    n_a_games += 1
                if xa and xo:
                    pr.append(_mean(xa) - _mean(xo))
                    info.append(gid)
                if ga and go:
                    gd.append(_mean(ga) - _mean(go))
            c = {"key": k, "act": a, "points": sum(1 for p in ps if p[act] == a), "games": n_a_games,
                 "pairs": len(pr), "mean_diff": round(_mean(pr), 4) if pr else None,
                 "guard_diff": round(_mean(gd), 2) if gd else None, "p": None, "p_guard": None}
            if len(pr) >= min_pairs:
                c["p"] = signflip_p(pr)
                tests.append((c, "p", c["p"]))
                if len(gd) >= min_pairs:
                    c["p_guard"] = signflip_p(gd)
                    tests.append((c, "p_guard", c["p_guard"]))
            c["_pr"] = pr
            out.append(c)
    adj = holm([t[2] for t in tests]) if tests else []
    qs = bh([t[2] for t in tests]) if tests else []
    for (c, f, _), q, qb in zip(tests, adj, qs):
        c[f + "_holm"] = q
        c[f + "_bh"] = qb
    for c in out:
        pr = c.pop("_pr")
        q, qg = c.get("p_holm"), c.get("p_guard_holm")
        if c["pairs"] < min_pairs:
            c["verdict"] = "undetermined"
            c["why"] = "too few paired games (%d < %d)" % (c["pairs"], min_pairs)
        elif qg is not None and qg < alpha and c["guard_diff"] < 0:
            c["verdict"] = "mistake"
            c["why"] = "our core HP fell more after it (Holm p %.3g)" % qg
        elif q < alpha and c["mean_diff"] < 0:
            c["verdict"] = "mistake"
            c["why"] = "lower %s (Holm p %.3g)" % (metric, q)
        elif q < alpha and c["mean_diff"] > 0:
            c["verdict"] = "good"
            c["why"] = "higher %s (Holm p %.3g), core HP not lower beyond noise" % (metric, q)
        else:
            c["verdict"] = "undetermined"
            n = pairs_needed(pr, alpha, len(tests))
            c["why"] = "no difference beyond noise (Holm p %.3g)%s" % (
                q, "; about %d paired games would show the observed difference after the Holm split over %d tests" % (
                    n, len(tests)) if n else "")
            c["pairs_needed"] = n
    return out


# ---------------------------------------------------------------- CLI

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("replay")
    ap.add_argument("--us", required=True, choices=("A", "B"))
    ap.add_argument("--comms", default="v3", choices=("v1", "v2", "v3"))
    ap.add_argument("--every", type=int, default=10)
    ap.add_argument("--act", type=int, default=20)
    ap.add_argument("--horizon", type=int, default=50)
    ap.add_argument("--map")
    ap.add_argument("--opponent-id")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.every < 1 or a.act < 1 or a.horizon < 1:
        ap.error("--every, --act and --horizon must be at least 1")
    out = extract(a.replay, a.us, a.comms, a.every, a.act, a.horizon, a.map, a.opponent_id)
    s = json.dumps(out, separators=(",", ":"))
    if a.out:
        with open(a.out, "w") as fh:
            fh.write(s + "\n")
        print("wrote %s (%d points)" % (a.out, len(out["points"])))
    else:
        print(s)


if __name__ == "__main__":
    main()
