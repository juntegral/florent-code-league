"""Follow-up _b: what happens to the cut harvesters after the spike is gone (a, b) and relocation of vanished spikes (c).
Same population/definitions as meas3.py (part1: enemy spike with >=1 of our chain/harvester beside it already standing at b).
Round convention as meas3 (snapshot r = state after turn r). Reuses common/meas/scene unchanged."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import meas3
from meas3 import cheb, other, LINE, CHAIN, scene, common
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-counts"))
import meas  # noqa: E402

CARD = ((0, -1), (1, 0), (0, 1), (-1, 0))
VEC = scene.VEC


def walk_path(g, r, hxy, team):
    """same walk as scene.chain_connected, returns the list of belt tiles of one shortest path (harvester -> core) or None."""
    S = scene.at(g, r)
    bt = {}
    for i, s in S.items():
        if s[0] in ("conveyor", "splitter", "core") and s[4] == team:
            if s[0] == "core":
                for dx in (0, 1):
                    for dy in (0, 1):
                        bt[(s[1] + dx, s[2] + dy)] = s
            else:
                bt[(s[1], s[2])] = s
    par = {}
    fr = []
    for dx, dy in CARD:
        q = (hxy[0] + dx, hxy[1] + dy)
        s = bt.get(q)
        if s is None:
            continue
        if s[0] == "core":
            return []
        if s[5] in VEC:
            fx, fy = VEC[s[5]]
            if s[0] == "conveyor" and (q[0] + fx, q[1] + fy) == hxy:
                continue
            if s[0] == "splitter" and (q[0] - fx, q[1] - fy) != hxy:
                continue
        par[q] = None
        fr.append(q)
    while fr:
        nx = []
        for q in fr:
            s = bt[q]
            fx, fy = VEC.get(s[5], (0, 0))
            outs = [(q[0] + fx, q[1] + fy)]
            if s[0] == "splitter":
                outs += [(q[0] + fy, q[1] + fx), (q[0] - fy, q[1] - fx)]
            for o in outs:
                t = bt.get(o)
                if t is None or o in par:
                    continue
                if t[0] == "core":
                    path = []
                    c = q
                    while c is not None:
                        path.append(c)
                        c = par[c]
                    return path
                if t[0] == "splitter":
                    gx, gy = VEC.get(t[5], (0, 0))
                    if (o[0] - gx, o[1] - gy) != q:
                        continue
                elif t[0] == "conveyor":
                    gx, gy = VEC.get(t[5], (0, 0))
                    if (o[0] + gx, o[1] + gy) == q:
                        continue
                par[o] = q
                nx.append(o)
        fr = nx
    return None


def analyze(g, ours):
    n = g.n
    opp = other(ours)
    dth = g.died.get
    hpd = [dict() for _ in range(n)]
    for r in range(n):
        for (i, d) in g.ev[r]["hp"]:
            hpd[r][i] = hpd[r].get(i, 0) + d
    line = [dict(id=i, kind=b[1], xy=(b[2], b[3]), b=b[0], d=dth(i)) for i, b in g.born.items() if b[1] in LINE and b[4] == ours]
    spikes = [dict(id=i, xy=(b[2], b[3]), b=b[0], d=dth(i)) for i, b in g.born.items() if b[1] == "spike" and b[4] == opp]
    vt = meas.vis_table(g, ours)
    bpos = [[(s[1], s[2]) for s in g.snaps[r].values() if s[0] == "builder_bot" and s[4] == ours] for r in range(n)]
    # our conveyor/splitter placements per turn
    placed = [[(p[2], p[3]) for p in g.ev[r]["placed"] if p[4] == ours and p[1] in CHAIN] for r in range(n)]
    chg = None
    conn_cache = {}

    def conn(r, h):
        k = (r, h["id"])
        if k not in conn_cache:
            conn_cache[k] = scene.chain_connected(g, r, h["xy"], ours)[0]
        return conn_cache[k]

    def chg_turns():
        c = set()
        for r in range(n):
            ev = g.ev[r]
            if any(p[4] == ours and p[1] in LINE + ("core",) for p in ev["placed"]) or any(st[4] == ours and st[0] in LINE + ("core",) for (_, st) in ev["removed"]):
                c.add(r)
        return sorted(c)

    def occupied(r, xy):
        for i, s in g.snaps[r].items():
            if s[0] != "builder_bot" and (s[1], s[2]) == xy:
                return True
            if s[0] == "core" and s[1] <= xy[0] <= s[1] + 1 and s[2] <= xy[1] <= s[2] + 1:
                return True
        return False

    out_cut = []
    out_reloc = []
    for S in spikes:
        b, d, xy = S["b"], S["d"], S["xy"]
        hi_alive = (d - 1) if d is not None else n - 1
        if hi_alive < b:
            continue
        adj = [m for m in line if cheb(m["xy"], xy) == 1 and m["b"] < b and (m["d"] is None or m["d"] > b)]
        if not adj:
            continue
        # cause (same rule as meas3) only needed for (c): damage on turn d?
        nodmg = None
        if d is not None:
            nodmg = hpd[d].get(S["id"], 0) >= 0
        # (c) relocation
        if d is not None:
            fut = [T for T in spikes if T["id"] != S["id"] and cheb(T["xy"], xy) <= 3]
            after = [T["b"] - d for T in fut if d <= T["b"] <= d + 5]
            near_win = [T["b"] - d for T in fut if d - 5 <= T["b"] <= d + 5]
            out_reloc.append({"sid": S["id"], "xy": list(xy), "b": b, "d": d, "nodmg": nodmg, "life": d - b, "n": n,
                              "new_after": (min(after) if after else None), "n_new_after": len(after),
                              "new_win": (min(near_win, key=abs) if near_win else None),
                              "new_any_later": any(T["b"] > d for T in fut)})
        # (a)(b) cut harvesters
        dd = None
        dead = []
        for m in adj:
            if m["d"] is not None and hpd[m["d"]].get(m["id"], 0) < 0 and (dd is None or m["d"] < dd):
                dd = m["d"]
        if dd is None:
            continue
        dead = [m for m in adj if m["d"] == dd and hpd[dd].get(m["id"], 0) < 0]
        k = dd
        if chg is None:
            chg = chg_turns()
        for h in line:
            if h["kind"] != "harvester" or h["b"] > k - 1 or (h["d"] is not None and h["d"] <= k):
                continue
            if not (conn(k - 1, h) and not conn(k, h)):
                continue
            hd = h["d"]
            lim = hd if hd is not None else n
            rec = None
            for t in chg:
                if t > k and t < lim and conn(t, h):
                    rec = t
                    break
            path = walk_path(g, k - 1, h["xy"], ours) or []
            row = {"sid": S["id"], "hid": h["id"], "hxy": list(h["xy"]), "b": b, "d": d, "k": k, "hd": hd, "n": n, "rec": rec,
                   "dead_tiles": [list(m["xy"]) for m in dead], "path_len": len(path)}
            # (a) category
            if hd is None:
                cat = "never_died"
            elif d is None:
                cat = "died_spike_stood"          # spike never disappeared; harvester died
            elif hd < d:
                cat = "died_before_gone"
            elif hd == d:
                cat = "died_same_round"
            else:
                cat = "died_after_gone"
            row["cat"] = cat
            # (b): alive at d (or at game end if the spike never disappeared)
            ref = d if d is not None else None
            alive_ref = (hd is None) or (d is not None and hd > d)
            row["alive_at_gone"] = alive_ref and d is not None
            if d is not None and alive_ref:
                last = (hd - 1) if hd is not None else n - 1       # last snapshot the harvester stands
                row["rounds_alive_after"] = last - d
                row["still_cut_at_d"] = (rec is None) or (rec > d)
                # builder within Cheb 2 of any dead tile, snapshots d..last
                fb = None
                for r in range(d, last + 1):
                    if any(cheb(p, t) <= 2 for p in bpos[r] for t in dead_xy(dead)):
                        fb = r
                        break
                row["first_builder_near"] = fb
                # builder near the cut point in snapshots k..d-1 (while the spike stood), for context
                row["builder_near_before_gone"] = any(cheb(p, t) <= 2 for r in range(k, d) for p in bpos[r] for t in dead_xy(dead))
                # conveyor placed on a tile of the old path at turns d..last
                ptiles = set(path) | {tuple(m["xy"]) for m in dead}
                fp = None
                for r in range(d, last + 1):
                    if any(q in ptiles for q in placed[r]):
                        fp = r
                        break
                row["first_conv_on_old_path"] = fp
                fp2 = None
                for r in range(k + 1, d):
                    if any(q in ptiles for q in placed[r]):
                        fp2 = r
                        break
                row["conv_on_old_path_while_spike"] = fp2
                # spike tile seen by our units after it disappeared (and seen empty)
                fs = fe = None
                for r in range(d, last + 1):
                    if meas.seen(vt, r, xy):
                        if fs is None:
                            fs = r
                        if fe is None and not occupied(r, xy):
                            fe = r
                    if fs is not None and fe is not None:
                        break
                row["first_seen_tile"], row["first_seen_empty"] = fs, fe
            out_cut.append(row)
    return out_cut, out_reloc


def dead_xy(dead):
    return [m["xy"] for m in dead]
