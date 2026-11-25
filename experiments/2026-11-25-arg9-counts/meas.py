"""Per-game measurements for counts 1-5 (read-only on replays; replays live in scratch).
Uses experiments/2026-11-25-arg8-cf/scene.py: track() snapshots (state after turn r), chain_connected() (belt walk).
Round convention: snapshot r = state after turn r. Entity born at turn b is in snapshots b.., removed at turn d is
in snapshots < d. A spike in snapshot r-1 can strike in round r (R-SPK-05: first strike the round after it is built)."""
import common  # noqa: F401  (sets sys.path)
import scene
from scene import cheb

NB8 = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0)]
CHAIN = ("conveyor", "splitter")


def other(t):
    return "B" if t == "A" else "A"


def inflow(tic, team, ns=(20, 50, 100)):
    """first round r0 with titanium_collected > 0; delivered per round over the next N rounds (r0+1..r0+N)."""
    s = [x[team] for x in tic]
    r0 = next((r for r, v in enumerate(s) if v > 0), None)
    out = {"r0": r0, "n_rounds": len(s)}
    if r0 is None:
        return out
    out["first_stack"] = s[r0]
    for n in ns:
        out["d%d" % n] = (s[r0 + n] - s[r0]) / float(n) if r0 + n < len(s) else None
    return out


def vis_table(g, team):
    """per turn: our (x, y, r2, is_core) vision units (approximation of lib.vis_units, computed once)."""
    out = []
    for t in range(g.n):
        L = []
        for i, s in g.snaps[t].items():
            if s[4] != team:
                continue
            if s[0] == "builder_bot":
                L.append((s[1], s[2], 20, 0))
            elif s[0] == "core":
                L.append((s[1], s[2], 36, 1))
        out.append(L)
    return out


def seen(vt, t, xy):
    for (x, y, r2, core) in vt[t]:
        if core:
            d = min((xy[0] - (x + dx)) ** 2 + (xy[1] - (y + dy)) ** 2 for dx in (0, 1) for dy in (0, 1))
        else:
            d = (xy[0] - x) ** 2 + (xy[1] - y) ** 2
        if d <= r2:
            return True
    return False


def merge(iv):
    iv = sorted(iv)
    out = []
    for lo, hi in iv:
        if out and lo <= out[-1][1] + 1:
            out[-1][1] = max(out[-1][1], hi)
        else:
            out.append([lo, hi])
    return out


def analyze(G, ours):
    g = G
    opp = other(ours)
    n = g.n
    res = {"n": n, "winner": g.result.get("winner") if isinstance(g.result, dict) else None}
    res["inflow_us"] = inflow(g.tic, ours)
    res["inflow_them"] = inflow(g.tic, opp)
    # ---- lifetimes
    def dth(i):
        return g.died.get(i)
    spikes = {}      # tile -> [(id, team, birth, death)]
    mine = []        # our conveyor/splitter/harvester
    for i, b in g.born.items():
        r, kind, x, y, t = b
        if kind == "spike":
            spikes.setdefault((x, y), []).append((i, t, r, dth(i)))
        elif t == ours and kind in CHAIN + ("harvester",):
            mine.append((i, kind, x, y, r, dth(i)))
    # per-turn spike-shot targets by shooter team; hp deltas per entity per turn
    shot_t = [dict() for _ in range(n)]       # (tx,ty) -> set(shooter team)
    for r in range(n):
        for (fx, fy, tx, ty) in g.ev[r]["shots"]:
            for (sid, st, sb, sd) in spikes.get((fx, fy), ()):
                if sb <= r - 1 and (sd is None or sd > r - 1):
                    shot_t[r].setdefault((tx, ty), set()).add(st)
    hpd = [dict() for _ in range(n)]
    for r in range(n):
        for (i, d) in g.ev[r]["hp"]:
            hpd[r][i] = hpd[r].get(i, 0) + d
    vt = vis_table(g, ours)
    seen_cache = {}

    def first_seen(sp):
        sid, st, sb, sd = sp
        if sid not in seen_cache:
            xy = None
            for tile, L in spikes.items():
                if any(q[0] == sid for q in L):
                    xy = tile
            fs = None
            for t in range(max(sb, 0), min(sd if sd is not None else n, n)):
                if seen(vt, t, xy):
                    fs = t
                    break
            seen_cache[sid] = fs
        return seen_cache[sid]

    # ---- exposure rows (count 2)
    rows = []
    for (i, kind, x, y, bb, bd) in mine:
        iv, ivk = [], []
        for dx, dy in NB8:
            for sp in spikes.get((x + dx, y + dy), ()):
                if sp[1] != opp:
                    continue
                lo = max(bb, sp[2]) + 1
                hi = min(bd if bd is not None else n - 1, sp[3] if sp[3] is not None else n - 1)
                if lo > hi:
                    continue
                iv.append((lo, hi))
                fs = first_seen(sp)
                if fs is not None:
                    lok = max(lo, fs + 1)
                    if lok <= hi:
                        ivk.append((lok, hi))
        if not iv:
            continue
        iv, ivk = merge(iv), merge(ivk)
        expo = sum(h - l + 1 for l, h in iv)
        expk = sum(h - l + 1 for l, h in ivk)
        # hit turns: building lost hp in a turn when an enemy spike shot its tile
        hits = hitsk = 0
        for l, h in iv:
            for r in range(l, h + 1):
                if opp in shot_t[r].get((x, y), ()) and hpd[r].get(i, 0) < 0:
                    hits += 1
        for l, h in ivk:
            for r in range(l, h + 1):
                if opp in shot_t[r].get((x, y), ()) and hpd[r].get(i, 0) < 0:
                    hitsk += 1
        cause = None
        died_known = False
        if bd is not None:
            inexp = any(l <= bd <= h for l, h in iv)
            sh = opp in shot_t[bd].get((x, y), ()) and hpd[bd].get(i, 0) < 0
            att = any((a[1], a[2]) == (x, y) for a in g.ev[bd]["attacks"])
            tur = any((f[2], f[3]) == (x, y) for f in g.ev[bd]["shots"]) and not sh
            if inexp and sh:
                cause = "spike+builder" if att else "spike"
                died_known = any(l <= bd <= h for l, h in ivk)
            elif hpd[bd].get(i, 0) < 0 or att or tur:
                cause = "other_damage"
            else:
                cause = "no_damage"
        ore = g.env.get((x, y)) if kind == "harvester" else None
        rows.append({"id": i, "kind": kind, "x": x, "y": y, "birth": bb, "death": bd, "ore": ore,
                     "expo": expo, "expo_known": expk, "hits": hits, "hits_known": hitsk, "cause": cause,
                     "spike_death_known": died_known, "first_expo": iv[0][0]})
    res["expo_rows"] = rows
    # ---- connectivity series for our harvesters at change turns
    chg = set()
    for r in range(n):
        ev = g.ev[r]
        if any(p[4] == ours and p[1] in CHAIN + ("harvester", "core") for p in ev["placed"]) or \
           any(st[4] == ours and st[0] in CHAIN + ("harvester", "core") for (_, st) in ev["removed"]):
            chg.add(r)
    chg = sorted(chg)
    harv = [m for m in mine if m[1] == "harvester"]
    conn = {}       # hid -> {turn: bool} at change turns while alive (turn >= birth)
    for (i, kind, x, y, bb, bd) in harv:
        d = {}
        for r in chg:
            if r >= bb and (bd is None or r < bd):
                d[r] = scene.chain_connected(g, r, (x, y), ours)[0]
        # also state at birth turn
        if bb not in d and bb < n:
            d[bb] = scene.chain_connected(g, bb, (x, y), ours)[0]
        conn[i] = d
    res["_conn"] = conn
    harv_by_id = {m[0]: m for m in harv}

    def conn_at(i, r):
        d = conn[i]
        ks = [k for k in d if k <= r]
        return d[max(ks)] if ks else None

    # ---- count 3: harvesters with an enemy spike beside
    c3 = []
    for rr in rows:
        if rr["kind"] != "harvester":
            continue
        i = rr["id"]
        m = harv_by_id[i]
        t0 = rr["first_expo"] - 1          # first snapshot with the spike beside (alive harvester)
        c0 = conn_at(i, t0)
        bd = m[5]
        end = bd if bd is not None else n
        cut_t = None
        ks = sorted(k for k in conn[i] if k > t0 and k < end)
        for k in ks:
            if not conn[i][k]:
                cut_t = k
                break
        reconnect = None
        if c0 is False:
            for k in ks:
                if conn[i][k]:
                    reconnect = k
                    break
        c3.append({"id": i, "ore": rr["ore"], "t0": t0, "conn_t0": c0, "cut_t": cut_t, "death": bd, "n": n,
                   "reconnect": reconnect, "death_cause": rr["cause"]})
    res["c3"] = c3
    # ---- count 4: line cuts (conn True -> False, harvester alive) and harvester losses
    ti_h = [m for m in harv if g.env.get((m[2], m[3])) == 2]
    tr = []      # all transitions of titanium harvesters: (turn, hid, kind)
    for m in ti_h:
        i = m[0]
        prev = None
        for k in sorted(conn[i]):
            c = conn[i][k]
            if prev is not None and c != prev:
                tr.append((k, i, "cut" if prev and not c else "join"))
            elif prev is None and c and k == m[4]:
                tr.append((k, i, "join"))
            prev = c
        if m[5] is not None and prev:
            tr.append((m[5], i, "lost"))
    tr.sort()
    tic = [x[ours] for x in g.tic]

    def win(r):
        if r - 13 < 0 or r + 12 > len(tic) - 1:
            return None
        before = (tic[r - 1] - tic[r - 13]) / 12.0
        after = (tic[r + 12] - tic[r]) / 12.0
        return before, after

    c4 = []
    for (k, i, kd) in tr:
        if kd == "join":
            continue
        # cause from turn k's events: our removed chain buildings (or the harvester itself) with hp loss in that turn
        spk = dmg = False
        nrem = 0
        for (j, st) in g.ev[k]["removed"]:
            if st[4] == ours and (st[0] in CHAIN or j == i):
                nrem += 1
                if hpd[k].get(j, 0) < 0:
                    dmg = True
                    if opp in shot_t[k].get((st[1], st[2]), ()):
                        spk = True
        cause = "spike" if spk else ("other_damage" if dmg else "own")
        if kd == "lost" and cause == "own":
            kd = "lost_self"
        w = win(k)
        kb = sum(1 for m2 in ti_h if conn_at(m2[0], k - 1) and m2[4] <= k - 1 and (m2[5] is None or m2[5] > k - 1))
        others = [t2 for t2 in tr if t2[0] != k and abs(t2[0] - k) <= 12 and t2[1] != i]
        c4.append({"turn": k, "hid": i, "kind": kd, "spike": spk, "cause": cause, "removed": nrem, "win": w,
                   "k_before": kb, "isolated": not others})
    res["c4"] = c4
    # control windows: every 12th round after first delivery, no transition within +-12 rounds
    r0 = res["inflow_us"].get("r0")
    ctl = []
    if r0 is not None:
        trt = [t[0] for t in tr]
        for r in range(max(r0 + 13, 13), len(tic) - 13, 12):
            if any(abs(t - r) <= 12 for t in trt):
                continue
            w = win(r)
            if w:
                ctl.append(w)
    res["ctl"] = ctl
    # ---- count 5: first titanium harvester of ours
    if ti_h:
        f = sorted(ti_h, key=lambda m: (m[4], m[0]))[0]
        i, kind, x, y, bb, bd = f
        first_beside, spb = None, None
        for dx, dy in NB8:
            for sp in spikes.get((x + dx, y + dy), ()):
                if sp[1] != opp:
                    continue
                lo = max(bb, sp[2])        # first snapshot where both exist
                hi = min(bd - 1 if bd is not None else n - 1, (sp[3] - 1) if sp[3] is not None else n - 1)
                if lo <= hi and (first_beside is None or lo < first_beside):
                    first_beside, spb = lo, sp
        row = next((q for q in rows if q["id"] == i), None)
        res["c5"] = {"hid": i, "xy": [x, y], "birth": bb, "death": bd, "first_beside": first_beside,
                     "died_spike": bool(row and row["cause"] and row["cause"].startswith("spike")),
                     "died_cause": row["cause"] if row else (None if bd is None else "no_spike_exposure"),
                     "n_ti_harv": len(ti_h)}
    else:
        res["c5"] = None
    return res
