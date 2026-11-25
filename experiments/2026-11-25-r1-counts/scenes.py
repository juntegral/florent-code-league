"""R1 counts, step 2: per v15 game (local instrumented reproduction equal to the server game, run.py), count the R1 scenes of
docs/selection-argument-9.md 14.2 (F7), R1c coverage (F-R1c), design-range misses (F6), re-cut rate (F3) and what the builder did
instead (F5). Facts: replay snapshots (scene.track; snapshot r = state after turn r) + the bot's own log (builder memory of enemy spikes
`ESP`, `lost`, branch `BR` with flags). Round r of a log line = snapshot index r (checked: log pos == snapshot pos).
  python3 -I experiments/2026-11-25-r1-counts/scenes.py [--jobs 4]
Writes out/scenes.jsonl, out/pairs_f6f3.jsonl, out/games.jsonl. Never reads held-out games (run.py ran only what common.load() allowed)."""
import bisect, gzip, json, multiprocessing as mp, os, re, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-relay-diag"))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-cf"))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-counts3"))
import collect  # noqa: E402  (parse; chdir to repo root via common)
import scene  # noqa: E402
import meas3b  # noqa: E402  (walk_path)

SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/r1counts"
WORK = os.path.join(SCR, "work")
OUT = os.path.join(HERE, "out")
CUT = os.path.join(HERE, "..", "2026-11-25-arg9-counts3", "out", "cut_b.jsonl.gz")
EXCLUDE70 = "8b59d180-7c76-4f8a-82d4-b423eafff352_game_4"      # not reproduced by up9/base (baserepro); reproduced here
BR_RX = re.compile(r"BR (\S+) t=(\(\d+,\d+\)|-) ld=(\S+) sq=(\d) eco=(\d) pul=(\d) cull=(\d)")
PT_RX = re.compile(r"\((\d+), ?(\d+)\)")
LOST_RX = re.compile(r"\((\d+), (\d+), (\d+), (\d+)\)")
VIS_B = 20          # builder vision r^2 (doc 958)
VIS_C = 36          # core vision r^2 (doc 897; measured from the nearest tile of the 2x2 footprint, R-CORE-12)
WIN_CUT = 20        # re-cut window (F3)
WIN_VAL = 30        # value window (F5)
BUSY = ("defend", "home_clear", "emergency")


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


class Fake:
    pass


def parse_log(path):
    bl, _core = collect.parse(path)
    recs = defaultdict(dict)      # id -> r -> record
    esp = defaultdict(list)       # id -> [(r, frozenset spikes)]
    for r, i, num, pos, evs in bl:
        rec = recs[i].setdefault(r, {"pos": pos, "num": num, "lost": [], "br": None})
        for e in evs:
            m = BR_RX.match(e)
            if m:
                rec["br"] = m.group(1)
                t = PT_RX.search(m.group(2)) if m.group(2) != "-" else None
                rec["task"] = (int(t.group(1)), int(t.group(2))) if t else None
                rec["ld"] = m.group(3) != "-"
                rec["sq"], rec["eco"], rec["pul"], rec["cull"] = (int(m.group(k)) for k in (4, 5, 6, 7))
            elif e.startswith("ESP "):
                esp[i].append((r, frozenset((int(a), int(b)) for a, b in PT_RX.findall(e[4:]))))
            elif e.startswith("lost "):
                rec["lost"] += [(int(a), int(b), int(c), int(d)) for a, b, c, d in LOST_RX.findall(e)]
    return recs, esp


def esp_at(esp, i, r):
    L = esp.get(i)
    if not L:
        return None
    k = bisect.bisect_right([x[0] for x in L], r) - 1
    return L[k][1] if k >= 0 else None


def occupant(G, r, xy):
    """a non-builder building on xy in snapshot r (core covers 4 tiles): (kind, team) or None."""
    for i, s in scene.at(G, r).items():
        if s[0] == "builder_bot":
            continue
        if s[0] == "core":
            if s[1] <= xy[0] <= s[1] + 1 and s[2] <= xy[1] <= s[2] + 1:
                return (s[0], s[4])
        elif (s[1], s[2]) == xy:
            return (s[0], s[4])
    return None


def core_vis(G, ours, xy):
    cx, cy = G.core[ours]
    return min((xy[0] - cx - dx) ** 2 + (xy[1] - cy - dy) ** 2 for dx in (0, 1) for dy in (0, 1)) <= VIS_C


def restored_connected(G, r, hxy, ours, restore):
    """would harvester hxy be connected at snapshot r if the tiles in `restore` [(xy, kind, dir)] were own belts there."""
    snap = dict(scene.at(G, r))
    for n, (xy, kind, dr) in enumerate(restore):
        snap[-1 - n] = (kind, xy[0], xy[1], 20, ours, dr)
    f = Fake()
    f.snaps = [snap]
    f.n = 1
    return scene.chain_connected(f, 0, hxy, ours)[0]


def new_spike_near(G, opp, tiles, hxy, lo, hi, old):
    """enemy spikes (id not in `old`) born in rounds lo..hi, standing within Chebyshev 1 of a tile of `tiles` or of the harvester hxy: [(round, xy)]."""
    out = []
    for i, b in G.born.items():
        if b[1] != "spike" or b[4] != opp or i in old or not (lo <= b[0] <= hi):
            continue
        xy = (b[2], b[3])
        if any(cheb(xy, t) <= 1 for t in tiles) or cheb(xy, hxy) <= 1:
            out.append((b[0], list(xy)))
    return sorted(out)


def fwd_reach(G, r, hxy, team):
    """belt tiles (conveyor/splitter) the harvester's output physically flows through at snapshot r (walk of scene.chain_connected, not stopping at a core)."""
    S = scene.at(G, r)
    bt = {}
    for i, s in S.items():
        if s[0] in ("conveyor", "splitter", "core") and s[4] == team:
            if s[0] == "core":
                for dx in (0, 1):
                    for dy in (0, 1):
                        bt[(s[1] + dx, s[2] + dy)] = s
            else:
                bt[(s[1], s[2])] = s
    seen = set()
    fr = []
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        q = (hxy[0] + dx, hxy[1] + dy)
        s = bt.get(q)
        if s is None or s[0] == "core":
            continue
        if s[5] in scene.VEC:
            fx, fy = scene.VEC[s[5]]
            if s[0] == "conveyor" and (q[0] + fx, q[1] + fy) == hxy:
                continue
            if s[0] == "splitter" and (q[0] - fx, q[1] - fy) != hxy:
                continue
        seen.add(q)
        fr.append(q)
    while fr:
        nx = []
        for q in fr:
            s = bt[q]
            fx, fy = scene.VEC.get(s[5], (0, 0))
            outs = [(q[0] + fx, q[1] + fy)]
            if s[0] == "splitter":
                outs += [(q[0] + fy, q[1] + fx), (q[0] - fy, q[1] - fx)]
            for o in outs:
                t = bt.get(o)
                if t is None or o in seen or t[0] == "core":
                    continue
                if t[0] == "splitter":
                    gx, gy = scene.VEC.get(t[5], (0, 0))
                    if (o[0] - gx, o[1] - gy) != q:
                        continue
                elif t[0] == "conveyor":
                    gx, gy = scene.VEC.get(t[5], (0, 0))
                    if (o[0] + gx, o[1] + gy) == q:
                        continue
                seen.add(o)
                nx.append(o)
        fr = nx
    return seen


def harvesters(G, r, ours):
    return [(i, (s[1], s[2])) for i, s in scene.at(G, r).items() if s[0] == "harvester" and s[4] == ours]


def recut(G, ours, opp, hid, hxy, tiles, t0, t_relay, old_spikes, conn, hor=60):
    """F3: after the base put a belt on the old path at t_relay: reconnected when, cut again within 20 rounds, new enemy spike near."""
    hd = G.died.get(hid)
    rec = None
    for r in range(t_relay, min(G.n, t_relay + hor)):
        if hd is not None and hd <= r:
            break
        if conn(r, hid, hxy):
            rec = r
            break
    out = {"t_relay": t_relay, "rec": rec, "cut_again": None, "cut_again_h_alive": None, "new_spike_before": [], "new_spike_after": []}
    hi = (rec + WIN_CUT) if rec is not None else t_relay + WIN_CUT
    sp = new_spike_near(G, opp, tiles, hxy, t0 + 1, hi, old_spikes)
    out["new_spike_before"] = [s for s in sp if s[0] <= t_relay]
    out["new_spike_after"] = [s for s in sp if s[0] > t_relay]
    if rec is not None:
        again = None
        for r in range(rec + 1, min(G.n, rec + WIN_CUT + 1)):
            if hd is not None and hd <= r:
                break
            if not conn(r, hid, hxy):
                again = r
                break
        out["cut_again"] = again
    return out


def analyze(g, G, recs, esp):
    ours, opp = g["seat"], ("B" if g["seat"] == "A" else "A")
    cache = {}

    def conn(r, hid, hxy):
        k = (r, hid)
        if k not in cache:
            cache[k] = scene.chain_connected(G, r, hxy, ours)[0]
        return cache[k]

    def alive(i, r):
        return i in scene.at(G, r)

    own_line = ("conveyor", "splitter")
    # --- conveyor deaths
    deaths = sorted((G.died[i], i, b) for i, b in G.born.items() if b[1] == "conveyor" and b[4] == ours and i in G.died and G.died[i] >= 1)
    nth = defaultdict(int)
    rows = []
    ctx = {"conv_deaths": len(deaths), "conv_deaths_damage": 0}
    for r_d, i, b in deaths:
        T = (b[2], b[3])
        cause = scene.removal_cause(G, i, r_d, True)
        dmg = cause.startswith("damage")
        if dmg:
            ctx["conv_deaths_damage"] += 1
            nth[T] += 1
        prev = scene.at(G, r_d - 1)
        dr = prev[i][5] if i in prev else None
        truth_sp = [(s, (e[1], e[2])) for s, e in prev.items() if e[0] == "spike" and e[4] == opp and cheb((e[1], e[2]), T) <= 1]
        holders = []
        for bi, s in prev.items():
            if s[0] != "builder_bot" or s[4] != ours:
                continue
            st = esp_at(esp, bi, r_d)
            if st and any(cheb(p, T) <= 1 for p in st):
                holders.append(bi)
        if not holders and not truth_sp:
            continue
        row = {"gid": g["gid"], "team": g["team"], "map": g["map"], "seat": g["seat"], "tile": list(T), "r_d": r_d, "cause": cause[:40],
               "damage": dmg, "nth_loss": nth[T] if dmg else None, "dir": dr, "truth_spike_at_loss": [list(x[1]) for x in truth_sp],
               "n_holders": len(holders)}
        # H cut by this loss
        Hs = []        # harvesters whose output flows through T at r_d-1 (structural; the chain need not have been connected)
        for hid, hxy in harvesters(G, r_d - 1, ours):
            if T in fwd_reach(G, r_d - 1, hxy, ours):
                Hs.append((hid, hxy))
        row["n_H_feed"] = len(Hs)
        Hs_alive = [(h, x) for h, x in Hs if alive(h, r_d)]
        row["H_alive_loss"] = bool(Hs_alive)
        Hs_cut = [(h, x) for h, x in Hs_alive if conn(r_d - 1, h, x) and not conn(r_d, h, x)]
        row["cut_this"] = bool(Hs_cut)                 # the chain was delivering at r_d-1 and this loss (with the same-turn ones) cut it
        Hs_alive = Hs_cut + [hx for hx in Hs_alive if hx not in Hs_cut]
        row["H_xy"] = list(Hs_alive[0][1]) if Hs_alive else (list(Hs[0][1]) if Hs else None)
        row["core_vis_T"] = core_vis(G, ours, T)
        row["core_vis_spikes"] = all(core_vis(G, ours, x[1]) for x in truth_sp) if truth_sp else None
        # truth clear: first round the tile is empty and no enemy spike alive within Chebyshev 1
        r_t = None
        for r in range(r_d + 1, G.n):
            if occupant(G, r - 1, T):
                row["truth_occupied"] = [r, occupant(G, r - 1, T)]
                break
            if not any(e[0] == "spike" and e[4] == opp and cheb((e[1], e[2]), T) <= 1 for e in scene.at(G, r - 1).values()):
                r_t = r
                break
        row["r_truth_clear"] = r_t
        row["H_alive_truth_clear"] = bool(r_t is not None and any(alive(h, r_t - 1) for h, _ in Hs))
        # builder clear
        cands = []
        for cb in holders:
            res = ("never", None, None)
            for r in range(r_d + 1, G.n):
                if not alive(cb, r - 1):
                    res = ("builder_dead", r, None)
                    break
                oc = occupant(G, r - 1, T)
                if oc:
                    res = ("occupied", r, oc)
                    break
                ps = scene.at(G, r - 1)[cb]
                if (ps[1] - T[0]) ** 2 + (ps[2] - T[1]) ** 2 <= VIS_B and r in recs[cb]:
                    st = esp_at(esp, cb, r)
                    if st is not None and not any(cheb(p, T) <= 1 for p in st):
                        res = ("clear", r, None)
                        break
            c = {"cb": cb, "end": res[0], "r_c": res[1] if res[0] == "clear" else None, "end_r": res[1], "occ": res[2]}
            if res[0] == "clear":
                r_c = res[1]
                lo = [r for r in range(r_d, r_c + 1) if r in recs[cb] and any((k, tm, x, y) == (2, 1, T[0], T[1]) for k, tm, x, y in recs[cb][r]["lost"])]
                c["r_loss_seen"] = lo[0] if lo else None
                if not lo:
                    c["know"] = "not_seen"
                else:
                    rl = lo[0]
                    st = esp_at(esp, cb, rl)
                    rc_ = recs[cb][rl]
                    if not (st and any(cheb(p, T) <= 1 for p in st)):
                        c["know"] = "no_spike_mem_at_sight"
                    elif rc_.get("ld"):
                        c["know"] = "busy:ld"
                    elif rc_.get("sq") or rc_.get("eco") or rc_.get("pul") or rc_.get("cull"):
                        c["know"] = "busy:" + next(n for n in ("sq", "eco", "pul", "cull") if rc_.get(n))
                    elif rc_.get("br") in BUSY:
                        c["know"] = "busy:" + rc_["br"]
                    else:
                        c["know"] = "free"
                rc2 = recs[cb][r_c]
                c["free_at_clear"] = (not rc2.get("ld") and not (rc2.get("sq") or rc2.get("eco") or rc2.get("pul") or rc2.get("cull")) and rc2.get("br") not in BUSY)
            cands.append(c)
        row["cands"] = [{k: v for k, v in c.items()} for c in cands]
        clears = [c for c in cands if c["end"] == "clear"]
        best = None
        if clears:
            kn = [c for c in clears if c.get("know") == "free"]
            best = min(kn or clears, key=lambda c: (c["r_c"], c["cb"]))
        row["best"] = best
        row["clear_ends"] = sorted(set(c["end"] for c in cands))
        # per-scene facts at the builder clear
        if best:
            r_c, cb = best["r_c"], best["cb"]
            row["r_c"] = r_c
            row["delay"] = r_c - r_d
            row["H_alive_clear"] = any(alive(h, r_c - 1) for h, _ in Hs_alive)
            hh = [(h, x) for h, x in Hs_alive if alive(h, r_c - 1)]
            row["still_cut_at_clear"] = any(not conn(r_c - 1, h, x) for h, x in hh) if hh else None
            row["truth_spike_at_clear"] = [list((e[1], e[2])) for e in scene.at(G, r_c - 1).values()
                                           if e[0] == "spike" and e[4] == opp and cheb((e[1], e[2]), T) <= 1]
            row["core_vis_T_clear"] = row["core_vis_T"]
            # F6 at the clear round (only for an H that was delivering at r_d-1: the path is that shortest path)
            hc = [(h, x) for h, x in hh if conn(r_d - 1, h, x)]
            if hc:
                h, x = hc[0]
                path = meas3b.walk_path(G, r_d - 1, x, ours) or []
                S = scene.at(G, r_c - 1)
                S0 = scene.at(G, r_d - 1)
                info = {(e[1], e[2]): (e[0], e[5]) for e in S0.values() if e[0] in own_line and e[4] == ours}
                miss = [t for t in path if not any(e[0] in own_line and e[4] == ours and (e[1], e[2]) == t for e in S.values())]
                row["f6_path_len"] = len(path)
                row["f6_missing"] = [list(m) for m in miss]
                row["f6_other_missing"] = len([m for m in miss if m != T])
                row["f6_restoreT_connects"] = restored_connected(G, r_c - 1, x, ours, [(T, "conveyor", dr)]) if dr else None
                row["f6_restoreAll_connects"] = restored_connected(G, r_c - 1, x, ours, [(m, info[m][0], info[m][1]) for m in miss if m in info])
                row["f6_missing_all_empty"] = all(occupant(G, r_c - 1, m) is None for m in miss)
            # F5: what the scene builder did at r_c, and the nearest free builder
            rc = recs[cb][r_c]
            row["f5_scene_builder"] = value_of(G, ours, conn, recs, cb, r_c, rc)
            S = scene.at(G, r_c - 1)
            goals = [(T[0] + dx, T[1] + dy) for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0))]
            bestn = None
            for bi, s in S.items():
                if s[0] != "builder_bot" or s[4] != ours or r_c not in recs.get(bi, {}):
                    continue
                q = recs[bi][r_c]
                free = not q.get("ld") and not (q.get("sq") or q.get("eco") or q.get("pul") or q.get("cull")) and q.get("br") not in BUSY
                if not free:
                    continue
                dist = scene.bfs_len(G, r_c - 1, (s[1], s[2]), goals)
                if dist is None:
                    continue
                if bestn is None or (dist, bi) < (bestn[0], bestn[1]):
                    bestn = (dist, bi)
            if bestn:
                v = value_of(G, ours, conn, recs, bestn[1], r_c, recs[bestn[1]][r_c])
                v["dist"] = bestn[0]
                v["is_scene_builder"] = bestn[1] == cb
                row["f5_nearest_free"] = v
        # F3: base re-laid this tile later
        relay = None
        for r in range(r_d + 1, G.n):
            if any(p[2:4] == T and p[4] == ours and p[1] == "conveyor" for p in G.ev[r]["placed"]):
                relay = r
                break
        row["base_relaid_T"] = relay
        if relay is not None and Hs_alive:
            h, x = Hs_alive[0]
            row["f3"] = recut(G, ours, opp, h, x, [T], r_d, relay, set(s for s, _ in truth_sp), conn)
        rows.append(row)
    # broader F3: every chain that was delivering and was cut by damage deaths in one turn (H alive): reconnected by any means within 200 rounds,
    # cut again within 20 rounds, new enemy spike near the dead tiles or H
    grp = defaultdict(list)
    for r in rows:
        if r["damage"] and r["cut_this"] and r["H_xy"]:
            grp[(tuple(r["H_xy"]), r["r_d"])].append(r)
    cutev = []
    for (hxy, r_d), L in grp.items():
        hid = next((h for h, x in harvesters(G, r_d - 1, ours) if x == hxy), None)
        if hid is None:
            continue
        old = set()
        for r in L:
            for x in r["truth_spike_at_loss"]:
                for i, s in scene.at(G, r_d - 1).items():
                    if s[0] == "spike" and (s[1], s[2]) == tuple(x):
                        old.add(i)
        e = recut(G, ours, opp, hid, hxy, [tuple(r["tile"]) for r in L], r_d, r_d + 1, old, conn, hor=200)
        e.update({"gid": g["gid"], "team": g["team"], "hxy": list(hxy), "r_d": r_d, "n_tiles": len(L)})
        cutev.append(e)
    ctx["cutev"] = cutev
    return rows, ctx, conn


def value_of(G, ours, conn, recs, bi, r_c, rc):
    """what builder bi did in round r_c (branch label, task ore) and whether that task's ore got a delivering harvester within 30 rounds."""
    v = {"builder": bi, "br": rc.get("br"), "task": list(rc["task"]) if rc.get("task") else None, "ld": bool(rc.get("ld"))}
    if rc.get("br") == "task" and rc.get("task"):
        O = tuple(rc["task"])

        def hv(r):
            for i, s in scene.at(G, r).items():
                if s[0] == "harvester" and s[4] == ours and (s[1], s[2]) == O:
                    return i
            return None
        i0 = hv(r_c - 1)
        if i0 is not None and conn(r_c - 1, i0, O):
            v["val"] = "already_delivering"
        else:
            placed = deliv = None
            for r in range(r_c, min(G.n, r_c + WIN_VAL + 1)):
                i = hv(r)
                if i is not None and placed is None:
                    placed = r
                if i is not None and conn(r, i, O):
                    deliv = r
                    break
            v["val"] = "delivering_in_30" if deliv is not None else ("placed_not_delivering" if placed is not None else "no_harvester")
            v["t_deliv"] = (deliv - r_c) if deliv is not None else None
    else:
        v["val"] = "not_ore_task"
    return v


def pair_rows(g, G, rows_cut, conn):
    ours, opp = g["seat"], ("B" if g["seat"] == "A" else "A")
    out = []
    own_line = ("conveyor", "splitter")
    for p in rows_cut:
        hxy = tuple(p["hxy"])
        k, d = p["k"], p["d"]
        dead = [tuple(t) for t in p["dead_tiles"]]
        path = meas3b.walk_path(G, k - 1, hxy, ours) or []
        S0 = scene.at(G, k - 1)
        ptiles = [t for t in dict.fromkeys(path) if any(e[0] in own_line and e[4] == ours and (e[1], e[2]) == t for e in S0.values())]
        S = scene.at(G, d)
        missing = [t for t in ptiles if not any(e[0] in own_line and e[4] == ours and (e[1], e[2]) == t for e in S.values())]
        info = {}
        for e in S0.values():
            if e[0] in own_line and e[4] == ours:
                info[(e[1], e[2])] = (e[0], e[5])
        restore_each = {}
        for t in missing:
            if t in info:
                restore_each[t] = restored_connected(G, d, hxy, ours, [(t, info[t][0], info[t][1])])
        restore_all = restored_connected(G, d, hxy, ours, [(t, info[t][0], info[t][1]) for t in missing if t in info]) if missing else None
        row = {"gid": g["gid"], "team": g["team"], "map": g["map"], "hxy": list(hxy), "k": k, "d": d, "n_dead": len(dead), "n_dead_off_path": len([t for t in dead if t not in set(ptiles)]), "n_path_tiles": len(ptiles), "missing_all_empty": all(occupant(G, d, m) is None for m in missing),
               "n_missing_at_d": len(missing), "restore_any_single_connects": any(restore_each.values()) if restore_each else False,
               "restore_all_missing_connects": restore_all, "first_conv_on_old_path": p.get("first_conv_on_old_path"), "rec": p.get("rec")}
        fp = p.get("first_conv_on_old_path")
        if fp is not None:
            old = {p["sid"]}
            row["f3"] = recut(G, ours, opp, p["hid"], hxy, dead, d, fp, old, conn)
        out.append(row)
    return out


def one(gid_team):
    gid, team, seat, mp_, arm = gid_team
    g = {"gid": gid, "team": team, "seat": seat, "map": mp_, "arm": arm}
    work = os.path.join(WORK, gid)
    recs, esp = parse_log(os.path.join(work, "diag.err"))
    G = scene.track(os.path.join(work, "diag.replay26"), seat, with_acts=False)
    rows, ctx, conn = analyze(g, G, recs, esp)
    key = gid
    cutrows = [r for r in CUTROWS.get(key.replace("_game_", "_"), [])]
    prs = pair_rows(g, G, cutrows, conn)
    return gid, team, mp_, ctx, rows, prs, G.n


CUTROWS = {}


def main():
    run_dir = os.path.join(HERE, "runs")
    runs = [json.load(open(os.path.join(run_dir, f))) for f in sorted(os.listdir(run_dir))]
    assert all(r["fidelity_first_divergence"] is None for r in runs), "non-null fidelity"
    for l in gzip.open(CUT, "rt"):
        r = json.loads(l)
        if r["version"] == 15 and r["alive_at_gone"] and r.get("still_cut_at_d"):
            CUTROWS.setdefault(r["gid"], []).append(r)
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 4
    args = [(r["gid"], r["team"], r["seat"], r["map"], r["arm"]) for r in runs]
    os.makedirs(OUT, exist_ok=True)
    fs = open(os.path.join(OUT, "scenes.jsonl"), "w")
    fp = open(os.path.join(OUT, "pairs_f6f3.jsonl"), "w")
    fg = open(os.path.join(OUT, "games.jsonl"), "w")
    with mp.Pool(jobs) as pool:
        for gid, team, m_, ctx, rows, prs, n in pool.imap_unordered(one, args):
            fg.write(json.dumps({"gid": gid, "team": team, "map": m_, "n_rounds": n, **ctx, "excluded70": gid == EXCLUDE70, "n_rows": len(rows)}) + "\n")
            for r in rows:
                fs.write(json.dumps(r) + "\n")
            for r in prs:
                fp.write(json.dumps(r) + "\n")
            print(gid[:8], gid[-6:], team[:12], m_, "rows", len(rows), "pairs", len(prs), flush=True)
    print("$ python3 -I experiments/2026-11-25-r1-counts/scenes.py --jobs %d" % jobs)


if __name__ == "__main__":
    main()
