"""risk (A2) measurements: misfire checks 3.1 (마) from the bot's own detour event + independent replay counts, and the line scene (6.3)."""
import ast
from lib import *


def line_of(g, seat, u, O, r0, log, span=60):
    """The chain plan of builder u for ore O at the first logged plan event with round >= r0 (the bot's own `plan ore=... jobs=` line:
    its 'c' jobs are the line's conveyor tiles, the path the plan chose). Per tile: the first placement of our conveyor/splitter there by u at/after the plan
    round; placed tiles' fate until the last placement + 8 rounds; true spike reach at the plan round; first round the harvester on O is
    connected to our core at/after max(plan round, last placement)."""
    en = other(seat)
    pl = sorted((r, ast.literal_eval(gr[3])) for (r, i, k, gr) in log if k == "plan" and i == u and (int(gr[0]), int(gr[1])) == O and r >= r0)
    res = {"u": u, "ore": O, "r_fire": r0}
    if not pl:
        res["plan"] = None
        return res
    rp, jobs = pl[0]
    tiles = [(x, y) for (kk, x, y) in jobs if kk == "c"]
    res.update({"plan": rp, "n_plan_tiles": len(tiles), "plan_has_harvester_job": any(kk == "h" for (kk, x, y) in jobs)})
    reach = [q for q in tiles if spikes_near(g, rp - 1, q, en) or spikes_near(g, rp, q, en)]
    res["plan_tiles_in_true_spike_reach"] = len(reach)
    placed = {}
    for r in range(rp, min(g.n, rp + span + len(tiles))):
        built = {(x, y) for (b, x, y) in g.ev[r]["builds"] if b == u}
        for (i, kind, x, y, t) in g.ev[r]["placed"]:
            if kind in ("conveyor", "splitter") and t == seat and (x, y) in built and (x, y) in tiles and (x, y) not in placed:
                placed[(x, y)] = (r, i)
    res["n_placed"] = len(placed)
    if not placed:
        res.update({"r_last": None, "killed_by_spike": 0, "killed_other": 0, "first_connected": None})
        return res
    rl = max(r for r, i in placed.values())
    win = rl + 8
    ks = ko = 0; kt = []
    for q, (rp_, i) in placed.items():
        rd = g.died.get(i)
        if rd is not None and rp_ <= rd <= win:
            c = removal_cause(g, i, rd, seat)
            if "spike shot" in c:
                ks += 1; kt.append([rd, q, "spike"])
            else:
                ko += 1; kt.append([rd, q, c[:40]])
    hs = [i for i, s_ in at(g, rp).items() if s_[0] == "harvester" and (s_[1], s_[2]) == O and s_[4] == seat]
    res["harvester_on_O_at_plan"] = bool(hs)
    fc = None
    r1 = max(rp, rl)
    for r in range(r1, g.n):
        if not any(s_[0] == "harvester" and (s_[1], s_[2]) == O and s_[4] == seat for s_ in at(g, r).values()):
            continue
        c, n = chain_connected(g, r, O, seat)
        if c:
            fc = r; break
    cb = chain_connected(g, rp - 1, O, seat)[0] if hs else None
    res.update({"r_last": rl, "window_end": win, "killed_by_spike": ks, "killed_other": ko, "killed": kt[:12], "first_connected": fc,
                "connected_before_plan": cb, "tiles": [list(q) for q in tiles][:60]})
    return res


def analyze(g, seat, fires, log, cache):
    out = {"fires": []}
    det = {(r, i, (int(gr[0]), int(gr[1]))): gr for (r, i, k, gr) in log if k == "detour"}
    for (r0, label, u, O, ch) in sorted(fires):
        O = tuple(O)
        e = {"r": r0, "unit": label, "uid": u, "ore": O}
        gr = det.get((r0, u, O))
        if gr:
            a, b, ha, hb, lim = int(gr[2]), int(gr[3]), int(gr[4]), int(gr[5]), int(gr[6])
            e["log"] = {"len_bfs": a, "len_detour": b, "reach_bfs": ha, "reach_detour": hb, "lim": lim}
            e["chk1_bfs_through_known_range"] = ha > 0
            e["chk2_detour_reach_not_fewer"] = not (hb < ha)
            e["chk3_detour_longer_than_lim"] = b > lim
        else:
            e["log"] = None
        e["line_arm"] = line_of(g, seat, u, O, r0, log)
        out["fires"].append(e)
    return out
