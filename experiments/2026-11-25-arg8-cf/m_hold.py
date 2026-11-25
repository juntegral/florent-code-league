"""hold (C1) measurements on one game: misfire checks 3.1 (마) and scene facts. See README for exact definitions."""
from lib import *


def hheal(g, r, hxy, team):
    n = 0
    for (b, x, y) in g.ev[r]["heals"]:
        if (x, y) == hxy and at(g, r).get(b, [None] * 5)[4] == team:
            n += 1
    return n


def harv_at(g, r, xy, team):
    for i, s in at(g, r).items():
        if s[0] == "harvester" and (s[1], s[2]) == xy and s[4] == team:
            return i, s
    return None


def analyze(g, seat, fires, log, cache):
    en = other(seat)
    takes = [f for f in fires if f[4] == "heal"]
    keeps = [f for f in fires if f[4] == "keep"]
    out = {"takes": [], "keeps": []}
    log_take = {(r, i): groups for (r, i, k, groups) in log if k == "take"}
    rel = [(r, i, k, gr) for (r, i, k, gr) in log if k == "release"]
    prev_take = {}
    for (r0, label, u, H, ch) in sorted(takes):
        H = tuple(H)
        e = {"r": r0, "unit": label, "uid": u, "H": H}
        lt = log_take.get((r0, u))
        e["log_take"] = {"m": int(lt[2]), "hp": int(lt[3])} if lt else None
        pv, nw = at(g, r0 - 1), at(g, r0)
        sp_p = spikes_near(g, r0 - 1, H, en)
        sp_n = spikes_near(g, r0, H, en)
        allsp = sorted(set(sp_p) | set(sp_n))
        kn = [s for s in allsp if known_at(g, s, r0, seat, cache)]
        e["spikes_true_prev"], e["spikes_true_now"], e["spikes_known_approx"] = len(sp_p), len(sp_n), len(kn)
        e["spike_births"] = sorted(g.born[s][0] for s in allsp)
        e["chk1_spike_adjacent"] = bool(allsp)
        e["chk1_known_approx"] = bool(kn)
        e["chk2_two_or_more_true"] = len(allsp) >= 2
        e["chk2_two_or_more_known"] = len(kn) >= 2
        # stand tiles
        blk = blockers(g, r0 - 1)
        sp_all = [i for i, s in nw.items() if s[0] == "spike" and s[4] == en]
        reach = set()
        for i in sp_all:
            s = nw[i]
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    reach.add((s[1] + dx, s[2] + dy))
        stands = [(H[0] + dx, H[1] + dy) for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0))]
        stands = [q for q in stands if ok_tile(g, q, blk) and q not in reach]
        e["stands"] = stands
        upos = (pv[u][1], pv[u][2]) if u in pv else (nw[u][1], nw[u][2]) if u in nw else None
        e["builder_pos_prev"] = upos
        mw = bfs_len(g, r0 - 1, upos, stands) if (upos and stands) else None
        e["m_walk"] = mw
        mb = e["log_take"]["m"] if e["log_take"] else mw
        # first heal of H by u
        hr = None
        for r in range(r0, min(g.n, r0 + 40)):
            if any(b == u and (x, y) == H for (b, x, y) in g.ev[r]["heals"]):
                hr = r; break
        e["first_heal_round"] = hr
        e["deadline"] = None if mb is None else r0 + mb + 2
        hid = harv_at(g, r0 - 1, H, seat) or harv_at(g, r0, H, seat)
        e["H_hp_prev"] = hid[1][3] if hid else None
        hpmin = None
        if hid:
            hpmin = min(at(g, r)[hid[0]][3] for r in range(r0 - 1, min(g.n, (e["deadline"] or r0) + 1)) if hid[0] in at(g, r))
        e["H_hp_min_to_deadline"] = hpmin
        if hr is not None and hr <= (e["deadline"] or 0):
            e["chk3_heal_in_time"] = "yes"
        elif hpmin is not None and hpmin > 30 - HEAL_HP:
            e["chk3_heal_in_time"] = "not due (H hp > max-4 to the deadline)"
        else:
            e["chk3_heal_in_time"] = "no"
        # stand tile at heal time: builder position then and Chebyshev to spikes
        if hr is not None:
            snap = at(g, hr)
            up = (snap[u][1], snap[u][2]) if u in snap else None
            spk = [s for s in snap.values() if s[0] == "spike" and s[4] == en]
            e["heal_stand"] = {"pos": up, "orth_to_H": up is not None and abs(up[0] - H[0]) + abs(up[1] - H[1]) == 1,
                               "min_cheb_to_spike": min([cheb(up, (s[1], s[2])) for s in spk] or [None]) if up else None}
            e["chk3_stand_cheb_ge2"] = e["heal_stand"]["min_cheb_to_spike"] is None or e["heal_stand"]["min_cheb_to_spike"] >= 2
        # episode end
        sp_ids = set(allsp)
        r_end = {}
        hidv = hid[0] if hid else None
        for r in range(r0 + 1, g.n):
            sn = at(g, r)
            if hidv is not None and hidv not in sn and "H_gone" not in r_end:
                r_end["H_gone"] = r
            if "spikes_gone" not in r_end and not spikes_near(g, r, H, en):
                r_end["spikes_gone"] = r
            if "u_dead" not in r_end and u not in sn:
                r_end["u_dead"] = r
            if len(r_end) >= 3:
                break
        e["end_true"] = r_end
        relr = [(r, gr[2]) for (r, i, k, gr) in rel if i == u and (int(gr[0]), int(gr[1])) == H and r >= r0]
        e["release_log"] = relr[0] if relr else None
        nxt = [(r, k) for (r, i, k, gr) in log if i == u and r > r0 and k == "release"]
        # how the removed spikes vanished
        causes = {}
        for s in sp_ids:
            rd = g.died.get(s)
            if rd is not None:
                causes[str(s % 100000)] = [rd, removal_cause(g, s, rd, seat)]
            else:
                causes[str(s % 100000)] = [None, "alive at game end"]
        e["spike_fates"] = causes
        ends = [("H_gone", r_end.get("H_gone")), ("spikes_gone", r_end.get("spikes_gone")), ("u_dead", r_end.get("u_dead"))]
        if relr:
            ends.append(("released:" + relr[0][1], relr[0][0]))
        ends = [(k, v) for k, v in ends if v is not None]
        endk, endr = min(ends, key=lambda t: t[1]) if ends else ("ongoing at game end", g.n - 1)
        e["end"] = [endk, endr]
        e["rounds_held"] = endr - r0
        rq = min(endr, e["deadline"] if e["deadline"] is not None else endr, g.n - 1)
        sq = at(g, rq).get(u)
        e["dist_to_stand_at_min_end_deadline"] = [rq, bfs_len(g, rq, (sq[1], sq[2]), stands) if (sq and stands) else None]
        if e["chk3_heal_in_time"] == "no" and e["deadline"] is not None and endr <= e["deadline"]:
            e["chk3_heal_in_time"] = "n/a (episode ended at %d: %s, before the deadline)" % (endr, endk)
        # chk4: stays after spikes/H gone more than one reload cycle
        rc = min([v for k, v in r_end.items() if k in ("H_gone", "spikes_gone")] or [None]) if any(k in r_end for k in ("H_gone", "spikes_gone")) else None
        if rc is not None:
            rl = relr[0][0] if relr else None
            snap0 = at(g, rc)
            stay = None
            if u in snap0:
                p0 = (snap0[u][1], snap0[u][2])
                acts = [g.acts.get(seat, {}).get(str(r), {}).get(str(u)) for r in range(rc + 1, min(g.n, rc + 6))]
                still = all(u in at(g, r) and (at(g, r)[u][1], at(g, r)[u][2]) == p0 for r in range(rc + 1, min(g.n, rc + 6)))
                healed = any(hheal(g, r, H, seat) for r in range(rc + 1, min(g.n, rc + 6)))
                stay = {"rc": rc, "released_at": rl, "release_within_5": rl is not None and rl <= rc + 5, "same_tile_5": still,
                        "acts_rc+1..rc+5": acts}
            e["chk4_after_end"] = stay
            e["chk4_misfire"] = bool(stay and not stay["release_within_5"] and stay["same_tile_5"] and not any(stay["acts_rc+1..rc+5"]))
        else:
            e["chk4_after_end"] = None; e["chk4_misfire"] = False
        # chain connectivity during the hold
        conn = []
        for r in range(r0, min(g.n, endr + 1)):
            if hidv is not None and hidv not in at(g, r):
                break
            c, n = chain_connected(g, r, H, seat)
            conn.append(c)
        e["chain_rounds"] = len(conn)
        e["chain_connected_rounds"] = sum(conn)
        e["chain_connected_at_take"] = conn[0] if conn else None
        e["chain_first_disconnected"] = (r0 + conn.index(False)) if False in conn else None
        # Ti spent healing H (1 Ti per heal, R-HEAL-01) in [r0, end]
        e["heals_on_H"] = sum(hheal(g, r, H, seat) for r in range(r0, min(g.n, endr + 1)))
        e["heals_on_H_by_u"] = sum(1 for r in range(r0, min(g.n, endr + 1)) for (b, x, y) in g.ev[r]["heals"] if b == u and (x, y) == H)
        # scene: s = birth of the earliest adjacent spike; r_eval = max(s+9, r_fire)+4
        if allsp:
            s0 = min(g.born[s][0] for s in allsp)
            e["s"] = s0
            e["r_eval"] = max(s0 + 9, r0) + 4
        last = prev_take.get(H)
        e["first_take_of_H_scene"] = last is None or r0 - last > 40
        prev_take[H] = r0
        out["takes"].append(e)
    for (r0, label, u, T, ch) in sorted(keeps):
        T = tuple(T)
        # H = the tile u last took before r0
        hs = [t for t in out["takes"] if t["uid"] == u and t["r"] <= r0]
        k = {"r": r0, "unit": label, "uid": u, "alert_tile": T, "H": hs[-1]["H"] if hs else None}
        if hs:
            H = hs[-1]["H"]
            hid = harv_at(g, r0, H, seat)
            k["H_alive"] = bool(hid)
            k["spikes_adjacent_true"] = len(spikes_near(g, r0, H, en))
            k["released_by_log_before"] = any(i == u and r < r0 and (int(gr[0]), int(gr[1])) == H for (r, i, kk, gr) in rel if kk == "release" and r >= hs[-1]["r"])
        out["keeps"].append(k)
    return out
