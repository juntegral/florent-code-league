"""Task C: missed-fire scan on all 105 arm games (the arm's own switch only). python3 -I experiments/2026-11-25-arg8-cf/scan.py
'Known to us' = the enemy spike was inside the vision (builder r2 20, core r2 36) of one of our units at the end of some turn <= the round
being judged while alive (lib.first_seen); knowledge from comms and per-builder memory is not modelled (a spike known only through a
report counts as unknown, a spike seen by another builder counts as known to all)."""
import ast, json, multiprocessing as mp, os, sys, traceback
H0 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H0); sys.path.insert(0, os.path.join(H0, "..", "2026-11-25-arg8-material"))
import common, m_hold, m_ring
from lib import *
OUT = os.path.join(H0, "scan"); os.makedirs(OUT, exist_ok=True)


def scan_hold(g, seat, fires, log):
    en = other(seat)
    takes = [(f[0], tuple(f[3])) for f in fires if f[4] == "heal"]
    cache = {}
    sp_ids = [i for i, b in g.born.items() if b[1] == "spike" and b[4] == en]
    rows = []      # (r, H, n_known, reach_ok, uncovered)
    for r in range(1, g.n):
        S = at(g, r - 1)
        harv = [(i, s) for i, s in S.items() if s[0] == "harvester" and s[4] == seat]
        if not harv:
            continue
        sp = [i for i in sp_ids if i in S]
        if not sp:
            continue
        for (hid, hs) in harv:
            H = (hs[1], hs[2])
            near = [i for i in sp if cheb((S[i][1], S[i][2]), H) <= 1 and known_at(g, i, r, seat, cache)]
            if len(near) != 1:
                continue
            reach = set()
            for i in sp:
                if known_at(g, i, r, seat, cache):
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            reach.add((S[i][1] + dx, S[i][2] + dy))
            blk = blockers(g, r - 1)
            stands = [q for q in [(H[0] + dx, H[1] + dy) for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0))] if ok_tile(g, q, blk) and q not in reach]
            if not stands:
                rows.append((r, H, 1, False, False, None)); continue
            bs = [(i, s) for i, s in S.items() if s[0] == "builder_bot" and s[4] == seat]
            best = None
            for (bi, b) in bs:
                m = bfs_len(g, r - 1, (b[1], b[2]), stands)
                if m is not None and hold_in_time(hs[3], 30, m, 1) and (best is None or m < best):
                    best = m
            friend = any((b[1], b[2]) in stands for (bi, b) in bs)
            rows.append((r, H, 1, best is not None, not friend, best))
    # episodes of (H) rounds with reach_ok
    ep = []
    byH = {}
    for (r, H, n, ok, unc, m) in rows:
        if ok:
            byH.setdefault(H, []).append((r, unc))
    for H, L in byH.items():
        L.sort()
        cur = [L[0]]
        for x in L[1:]:
            if x[0] - cur[-1][0] <= 1:
                cur.append(x)
            else:
                ep.append((H, cur)); cur = [x]
        ep.append((H, cur))
    res = {"episodes": [], "scene_rounds": 0, "scene_rounds_uncovered": 0, "missed_rounds": 0, "missed_rounds_uncovered": 0}
    for H, cur in ep:
        r1, r2 = cur[0][0], cur[-1][0]
        fired = [t for t, hh in takes if hh == H and r1 <= t <= r2 + 2]
        mrounds = [r for r, unc in cur if not any(hh == H and r <= t <= r + 2 for t, hh in takes)]
        mr_unc = [r for r, unc in cur if unc and not any(hh == H and r <= t <= r + 2 for t, hh in takes)]
        res["episodes"].append({"H": H, "r_start": r1, "r_end": r2, "rounds": len(cur), "uncovered_rounds": sum(1 for r, u in cur if u),
                                "fires_in_episode": fired[:6], "n_fires": len(fired), "missed_rounds": len(mrounds),
                                "missed_rounds_uncovered": len(mr_unc), "episode_missed_entirely": not fired})
        res["scene_rounds"] += len(cur); res["scene_rounds_uncovered"] += sum(1 for r, u in cur if u)
        res["missed_rounds"] += len(mrounds); res["missed_rounds_uncovered"] += len(mr_unc)
    res["n_episodes"] = len(ep); res["n_takes"] = len(takes)
    res["n_episodes_missed_entirely"] = sum(1 for e in res["episodes"] if e["episode_missed_entirely"])
    res["n_episodes_missed_entirely_uncovered"] = sum(1 for e in res["episodes"] if e["episode_missed_entirely"] and e["uncovered_rounds"] > 0)
    res["takes_outside_scene"] = [t for t, hh in takes if not any(H == hh and e["r_start"] <= t <= e["r_end"] + 2 for H, cur in ep for e in [{"r_start": cur[0][0], "r_end": cur[-1][0]}])]
    return res


def scan_ring(g, seat, fires, log):
    en = other(seat)
    fp = m_ring.first_ti_plan(g, log)
    res = {"first_ti_plan": None, "n_fires": len(fires)}
    if not fp:
        return res
    rp, u, O, jobs = fp
    cr = m_ring.core_ring(g, seat)
    conv = {(x, y) for (k, x, y) in jobs if k == "c"}
    free = [q for q in m_ring.ring_tiles(g, O) if g.env.get(q) == 0 and q not in cr and q not in conv and m_ring.occ(g, rp - 1, q) is None]
    sp = spikes_near(g, rp - 1, O, en)
    fired = [f for f in fires if tuple(f[3]) == O and abs(f[0] - rp) <= 2]
    res["first_ti_plan"] = {"round": rp, "uid": u, "ore": O, "free_ring_tiles": len(free), "free": free, "enemy_spike_adjacent_true": len(sp),
                            "price_rule_k_le_6_base_costs": len(free) <= 6, "fired_within_2": bool(fired),
                            "barrier_jobs_in_plan": sum(1 for (k, x, y) in jobs if k == "b")}
    res["scene"] = len(free) >= 1 and not sp
    res["miss"] = res["scene"] and not fired
    res["fires_any_tile"] = [[f[0], tuple(f[3])] for f in fires]
    return res


def scan_risk(g, seat, fires, log):
    en = other(seat)
    cache = {}
    det = {(r, i, (int(gr[0]), int(gr[1]))) for (r, i, k, gr) in log if k == "detour"}
    plans = []
    for (r, i, k, gr) in log:
        if k != "plan":
            continue
        O = (int(gr[0]), int(gr[1]))
        jobs = ast.literal_eval(gr[3])
        tiles = [(x, y) for (kk, x, y) in jobs if kk == "c"]
        if not tiles:
            continue
        sps = [s for s in spikes_near_any(g, r - 1, tiles, en)]
        known = [s for s in sps if known_at(g, s, r, seat, cache)]
        # tiles in the reach of a known spike
        kt = [q for q in tiles if any(cheb(q, (g.born[s][2], g.born[s][3])) <= 1 for s in known)]
        d = (r, i, O) in det
        plans.append({"r": r, "uid": i, "ore": O, "n_tiles": len(tiles), "tiles_in_known_reach": len(kt), "detour_fired": d,
                      "scene": d or len(kt) > 0})
    res = {"n_plans": len(plans), "scenes": [p for p in plans if p["scene"]], "n_fires": len(fires)}
    res["n_scene_plans"] = len(res["scenes"]); res["n_scene_fired"] = sum(1 for p in res["scenes"] if p["detour_fired"])
    res["n_scene_missed"] = res["n_scene_plans"] - res["n_scene_fired"]
    return res


def spikes_near_any(g, r, tiles, en):
    out = set()
    for i, s in at(g, r).items():
        if s[0] == "spike" and s[4] == en and any(cheb((s[1], s[2]), q) <= 1 for q in tiles):
            out.add(i)
    return out


def one(g):
    try:
        gid = g["gid"]
        f = json.load(open(os.path.join(common.HERE, "fires", gid + ".json")))
        W = os.path.join(common.WORK, gid)
        ga = track(os.path.join(W, "local.replay26"), g["seat"], with_acts=False)
        log = parse_log(os.path.join(W, "armlog.err"))
        fn = {"hold": scan_hold, "ring": scan_ring, "risk": scan_risk}[g["arm"]]
        r = fn(ga, g["seat"], f.get("fires", []), log)
        r.update({"gid": gid, "arm": g["arm"], "team": g["team"], "map": g["map"], "seat": g["seat"], "n_rounds": ga.n})
        json.dump(r, open(os.path.join(OUT, gid + ".json"), "w"), indent=1, default=str)
        return gid, None
    except Exception:
        return g["gid"], traceback.format_exc()[-500:]


if __name__ == "__main__":
    gs, _ = common.load()
    gs = [g for g in gs if g["arm"] in ("hold", "ring", "risk") and not g["holdout"]]
    print("$ python3 -I experiments/2026-11-25-arg8-cf/scan.py (%d games)" % len(gs), flush=True)
    with mp.Pool(4) as pool:
        for gid, err in pool.imap_unordered(one, gs):
            print("EXIT 1 " + gid + " " + err if err else "ok " + gid[:8] + gid[-2:], flush=True)
