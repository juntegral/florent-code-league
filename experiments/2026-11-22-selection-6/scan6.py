#!/usr/bin/env python3
"""Selection argument 6 (D7, the counter-raid on the enemy's delivery lines): per-game counts in OUR games.
Read-only. Counts only; nothing here is a verdict. Games: exactly the list of
experiments/2026-11-22-selection-5/scan5.py (band = games_v11.games() without oresund; top8 = the ring-reach rows whose
opponent is ranked 1-8 in loop/ladder/20261121T233325Z-ladder.json, without oresund).
Order of the checks, per row, BEFORE any decode: (1) sealed map by name, (2) verdict-only map by name (lofoten, samso,
inari: listed, never decoded), (3) tools/replay/holdout.py Holdout.why and graphfeat.refuse_holdout for both team ids
(scan5.refuse). ops/cache/match_info is not read. Two worker processes.

Definitions (us = our side, them = the other; line = conveyor, harvester, splitter):
  touch, t0      as scan5: an enemy spike with a line building of ours alive on its 8 neighbours; t0 = first such round
  conn           harvesters whose stacks reach the core in graphfeat.flow_graph (R-HAR-01, R-CNV-02)
  dry            first round >= t0 at which our conn is 0 (our inflow is passive income only)
  d12            the first round r >= t0 + 11 at which our conn has been 0 for the 12 rounds r-11..r (12 = the rounds a spike needs
                 at most to remove a harvester in its reach: 3 strikes, R-SPK-01, doc:1703); dry_was = our conn was >= 1 before dry
  delivering     enemy line tiles from which their core is reachable in their flow graph
  candidate      a tile where a spike of ours could stand and strike >= 1 delivering enemy line tile: walkable, no
                 building, Chebyshev >= 2 from the enemy 2x2 core block (R-SPK-02), a delivering tile among its 8
                 neighbours (R-SPK-01)
  cut(g)         enemy connected harvesters lost when every delivering tile on the 8 neighbours of g is removed
  covered        g is on the 8 neighbours of a live enemy spike (our spike there is struck: R-SPK-01), or every
                 orthogonal stand tile of g is (the builder is struck: R-SPK-03), or g has no stand tile
  exposed        a candidate with cut >= 1 that is not covered and whose stand tile our builder can reach by a walk over
                 bot-passable tiles (graphfeat.State.bot_passable) that never enters enemy spike reach ("safe walk");
                 dist = that walk's length from our spawn ring (dc) or from our nearest live builder (db) [model: other
                 bots, hidden mines and turret fire ignored]
  rule           the tile rule of the design applied to the replay truth: tiles touching >= 2 enemy line tiles of any kind
                 (the bot cannot tell delivering tiles), uncovered, safe walk; nearest to their core first, then most tiles,
                 then shortest walk; up to 3 spikes, none beside an earlier one; "left" = their conn after each
  greedy k       spikes on exposed candidates, most harvesters cut first, until the enemy conn is 0 (None if it cannot)
  scale          [model] 1 + sum of our live entities' shares (doc:1334; R-SCALE-01, R-SCALE-04); spike cost floor(20 x scale)
  samples        r30, r60, r100, r150, r250, t0, dry, and arr = 20 rounds after our first departure (PREP -> GO, rr.phases);
                 stock = ammo // 2 + voltium (bots/v12/linedef.py:93), for us and for them (e_stock)
  visit          a builder of ours within Chebyshev 2 of a live enemy line tile
  death cause    mine = a mine_triggered event names the builder; spike/gunner/sentinel = an enemy turret of that kind
                 fired at the builder's tile in the round it died or the round before; other = none of these
  our fwd spike  a spike of ours with a live enemy line tile on its 8 neighbours at some round

  python3 -I experiments/2026-11-22-selection-6/scan6.py > experiments/2026-11-22-selection-6/scan6.txt
writes scan6_games.jsonl (one row a game, counts only)."""
import json
import multiprocessing as mp
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-22-selection-5"))
import scan5  # noqa: E402

rr = scan5.rr
G = scan5.G
SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
VERDICT_MAPS = {"lofoten", "samso", "inari"}
LINE = ("conveyor", "harvester", "splitter")
SHARE = {"builder_bot": 0.20, "gunner": 0.20, "sentinel": 0.20, "launcher": 0.10, "spike": 0.10, "harvester": 0.05,
         "conveyor": 0.01, "splitter": 0.01, "barrier": 0.01, "mine": 0.01}          # doc:1334
SAMPLES = (30, 60, 100, 150, 250)
N4 = G.N4
N8 = G.N8
CORE = G.CORE


def cheb_block(x, y, c):
    return max(max(c[0] - x, 0, x - (c[0] + 1)), max(c[1] - y, 0, y - (c[1] + 1)))


def reach_removed(g, removed):
    rev = {}
    for p, outs in g["edges"].items():
        if p in removed:
            continue
        for q in outs:
            if q not in removed:
                rev.setdefault(q, []).append(p)
    seen = set()
    dq = deque([CORE])
    while dq:
        u = dq.popleft()
        for p in rev.get(u, ()):
            if p not in seen:
                seen.add(p)
                dq.append(p)
    return seen


def bfs(st, sources, ok):
    dist = {}
    dq = deque()
    for p in sources:
        if p not in dist and ok(*p):
            dist[p] = 0
            dq.append(p)
    while dq:
        x, y = dq.popleft()
        dd = dist[(x, y)] + 1
        for dx, dy in N4:
            q = (x + dx, y + dy)
            if q not in dist and ok(*q):
                dist[q] = dd
                dq.append(q)
    return dist


def conn_of(st, team):
    gg = G.flow_graph(st, team)
    reach = G._reach_core(gg)
    return gg, reach, [p for p, k in gg["nodes"].items() if k == "harvester" and p in reach]


def dbin(d):
    return "d2" if d <= 2 else "d3-4" if d <= 4 else "d5-6" if d <= 6 else "d7+"


def expose(st, us, them, row, ec, oc, cu):
    """The enemy's delivering line and where a spike of ours could cut it, at this round."""
    gg, reach, ch = conn_of(st, them)
    conn = len(ch)
    espk = [(e["x"], e["y"]) for e in st.ents if e["team"] == them and e["kind"] == "spike"]
    cov = set()
    for (x, y) in espk:
        for dx, dy in N8:
            cov.add((x + dx, y + dy))
    tur = G.threat_cover(st, them)
    kinds = {}
    for e in st.ents:
        if e["team"] == us:
            kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
    scale = 1.0 + sum(SHARE.get(k, 0) * n for k, n in kinds.items())
    out = {"r": st.r, "conn": conn, "conn_v": sum(1 for p in ch if st.env(*p) == G.ORE_V), "deliv": len(reach),
           "entr": sum(1 for p in reach if CORE in gg["edges"].get(p, ())), "espikes": len(espk),
           "ecorner": sum(1 for (x, y) in espk if cheb_block(x, y, ec) == 1),
           "eturrets": sum(1 for e in st.ents if e["team"] == them and e["kind"] in ("gunner", "sentinel")),
           "ebots": len(st.bots[them]), "ubots": len(st.bots[us]), "ti": row[us]["titanium"], "scale": round(scale, 2),
           "ammo": row[us]["ammo"], "volt": row[us]["voltium"], "stock": row[us]["ammo"] // 2 + row[us]["voltium"],
           "e_stock": row[them]["ammo"] // 2 + row[them]["voltium"], "e_ti": row[them]["titanium"], "uconn": cu,
           "spike_cost": int(20 * scale)}
    d2 = [(x, y) for x in range(ec[0] - 2, ec[0] + 4) for y in range(ec[1] - 2, ec[1] + 4)
          if cheb_block(x, y, ec) == 2 and st.walkable(x, y)]
    out["d2_tiles"] = len(d2)
    out["d2_cov"] = sum(1 for p in d2 if p in cov)
    if conn == 0:
        out.update({"cand": 0, "exp": 0})
        return out
    safe = lambda x, y: st.bot_passable(x, y) and (x, y) not in cov
    ring = G.spawn_ring(st, us)
    dc = bfs(st, ring, safe)
    dc_any = bfs(st, ring, st.bot_passable)
    db = bfs(st, [(e["x"], e["y"]) for e in st.bots[us]], safe)
    cands = []
    seen = set()
    for (x, y) in reach:
        for dx, dy in N8:
            g = (x + dx, y + dy)
            if g in seen:
                continue
            seen.add(g)
            if not st.walkable(*g) or g in st.bld or cheb_block(g[0], g[1], ec) < 2:
                continue
            hit = set((g[0] + ax, g[1] + ay) for ax, ay in N8) & reach
            if not hit:
                continue
            left = reach_removed(gg, hit)
            cut = conn - sum(1 for p in ch if p in left)
            stands_all = [(g[0] + ax, g[1] + ay) for ax, ay in N4 if st.bot_passable(g[0] + ax, g[1] + ay)]
            stands = [s for s in stands_all if s not in cov]
            covered = g in cov or not stands
            dcs = min((dc[s] for s in stands if s in dc), default=None)
            dbs = min((db[s] for s in stands if s in db), default=None)
            dca = min((dc_any[s] for s in stands_all if s in dc_any), default=None)
            cands.append({"g": g, "hit": hit, "cut": cut, "n": len(hit), "cov": covered, "dc": dcs, "db": dbs, "dca": dca,
                          "d": cheb_block(g[0], g[1], ec), "do": cheb_block(g[0], g[1], oc),
                          "tur": g in tur or (bool(stands) and all(s in tur for s in stands))})
    # the bot's rule (docs/selection-argument-6.md 5.2): it does not know which tiles deliver, so it counts every enemy
    # line tile it has seen. Rule tiles = legal empty tiles touching >= 2 enemy line tiles (any), not covered, safe walk;
    # order: nearest to their core, then most tiles touched, then shortest walk; a later spike not beside an earlier one
    eline = set(p for p, b in st.bld.items() if b["team"] == them and b["kind"] in LINE)
    rule = []
    seen2 = set()
    for (x, y) in eline:
        for dx, dy in N8:
            g = (x + dx, y + dy)
            if g in seen2:
                continue
            seen2.add(g)
            if not st.walkable(*g) or g in st.bld or cheb_block(g[0], g[1], ec) < 2 or g in cov:
                continue
            hit_all = set((g[0] + ax, g[1] + ay) for ax, ay in N8) & eline
            if len(hit_all) < 2:
                continue
            stands = [(g[0] + ax, g[1] + ay) for ax, ay in N4 if st.bot_passable(g[0] + ax, g[1] + ay) and (g[0] + ax, g[1] + ay) not in cov]
            dcs = min((dc[s] for s in stands if s in dc), default=None)
            if dcs is None:
                continue
            rule.append((cheb_block(g[0], g[1], ec), -len(hit_all), dcs, g, hit_all))
    rule.sort(key=lambda t: t[:4])
    out["rule_n"] = len(rule)
    if rule:
        placed = []
        removed = set()
        steps = []
        for d_, n_, dcs, g, hit_all in rule:
            if len(placed) >= 3:
                break
            if any(max(abs(g[0] - q[0]), abs(g[1] - q[1])) <= 1 for q in placed):
                continue
            placed.append(g)
            removed |= hit_all
            rs = reach_removed(gg, removed)
            steps.append({"left": sum(1 for p in ch if p in rs), "d": d_, "n": -n_, "dc": dcs})
        out["rule"] = steps
    cutting = [c for c in cands if c["cut"] >= 1]
    exp = [c for c in cutting if not c["cov"] and c["dc"] is not None]
    out["cand"] = len(cands)
    out["cutting"] = len(cutting)
    out["cutting_cov"] = sum(1 for c in cutting if c["cov"])
    out["cutting_unreach"] = sum(1 for c in cutting if not c["cov"] and c["dc"] is None)
    out["exp"] = len(exp)
    out["exp_tur"] = sum(1 for c in exp if c["tur"])
    out["exp_bins"] = {}
    for c in exp:
        out["exp_bins"][dbin(c["d"])] = out["exp_bins"].get(dbin(c["d"]), 0) + 1
    if cutting:
        b = max(cutting, key=lambda c: (c["cut"], -c["d"]))
        out["best_all"] = {"cut": b["cut"], "d": b["d"], "cov": b["cov"], "dca": b["dca"]}
    d2c = [c for c in cutting if c["d"] == 2]
    out["d2_cutting"] = len(d2c)
    out["d2_exp"] = sum(1 for c in d2c if not c["cov"] and c["dc"] is not None)
    out["d2_best"] = max((c["cut"] for c in d2c if not c["cov"] and c["dc"] is not None), default=0)
    if exp:
        b = max(exp, key=lambda c: (c["cut"], -c["dc"]))
        out["best_exp"] = {"cut": b["cut"], "d": b["d"], "do": b["do"], "dc": b["dc"], "db": b["db"], "dca": b["dca"], "n": b["n"], "tur": b["tur"]}
        nr = min(exp, key=lambda c: (c["dc"], -c["cut"]))
        out["near_exp"] = {"cut": nr["cut"], "d": nr["d"], "do": nr["do"], "dc": nr["dc"], "db": nr["db"], "dca": nr["dca"], "n": nr["n"], "tur": nr["tur"]}
        # greedy: spikes on exposed candidates until the enemy conn is 0
        removed = set()
        k = 0
        left = conn
        walk = 0
        steps = []
        while left > 0 and k < 8:
            best = None
            for c in exp:
                if c["hit"] <= removed:
                    continue
                rs = reach_removed(gg, removed | c["hit"])
                l2 = sum(1 for p in ch if p in rs)
                if l2 < left and (best is None or (l2, c["dc"]) < (best[0], best[1]["dc"])):
                    best = (l2, c)
            if best is None:
                break
            removed |= best[1]["hit"]
            left = best[0]
            k += 1
            walk = max(walk, best[1]["dc"])
            steps.append(left)
        out["greedy"] = {"k": k, "left": left, "max_dc": walk, "after": steps}
    return out


def one(g):
    path = rr.replay_path(g)
    D = rr.decode.decode(path, with_entities=True)
    us = g["us"]
    them = "B" if us == "A" else "A"
    rows = D["rounds"]
    N = len(rows)
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    core, ecore = cores[us], cores[them]
    life = D["lifetimes"]
    ours = [lf for lf in life if lf["team"] == us and lf["kind"] in LINE]
    eline = [lf for lf in life if lf["team"] == them and lf["kind"] in LINE]
    espikes = [lf for lf in life if lf["team"] == them and lf["kind"] == "spike"]
    t0 = None
    for s in espikes:
        s_end = s["died"] if s["died"] is not None else N
        near = [o for o in ours if max(abs(o["x"] - s["x"]), abs(o["y"] - s["y"])) <= 1
                and o["born"] < s_end and (o["died"] is None or o["died"] > s["born"])]
        if near:
            t = max(s["born"], min(o["born"] for o in near))
            t0 = t if t0 is None else min(t0, t)
    ph, layout, mode = rr.phases(path, us, core)
    ph = [(p or 0) for p in ph] + [0] * max(0, N - len(ph))
    go = next((r for r in range(1, N) if ph[r] >= 1 and ph[r - 1] == 0), None)
    fire = next((r for r in range(N) if ph[r] >= 3), None)
    # states
    conn_us = []
    samples = {}
    dry = None
    dry_was = None
    d12 = None
    for st in G.iter_states(path):
        r = st.r
        cu = len(conn_of(st, us)[2])
        conn_us.append(cu)
        tags = []
        if r in SAMPLES:
            tags.append("r%d" % r)
        if t0 is not None and r == t0:
            tags.append("t0")
        if go is not None and r == go + 20:
            tags.append("arr")
        if t0 is not None and dry is None and r >= t0 and cu == 0:
            dry = r
            dry_was = max(conn_us) >= 1
            tags.append("dry")
        if t0 is not None and d12 is None and r >= t0 + 11 and not any(conn_us[-12:]):
            d12 = r
            tags.append("d12")
        if tags and st.core[us] is not None and st.core[them] is not None:      # not in the round a core falls
            ex = expose(st, us, them, rows[r], ecore, core, cu)
            for t in tags:
                samples[t] = ex
    # enemy line intervals by tile
    iv = {}
    for lf in eline:
        iv.setdefault((lf["x"], lf["y"]), []).append((lf["born"], lf["died"] if lf["died"] is not None else N + 1))

    def eline_at(x, y, r):
        return any(b <= r < d for b, d in iv.get((x, y), ()))

    ev_r = {}
    for e in D["events"]:
        if e[1] in ("mine", "fire", "heal", "attack"):
            ev_r.setdefault(e[0], []).append(e)
    # our builders: visits to the enemy line, deaths and causes
    bl = {"n": 0, "visitors": 0, "first_visit": None, "visit_dead20": {}, "deaths": {}}
    for lf in life:
        if lf["team"] != us or lf["kind"] != "builder_bot":
            continue
        bl["n"] += 1
        end = lf["died"] if lf["died"] is not None else N
        pos = {}
        x, y = lf["x"], lf["y"]
        pi = 0
        path_ = lf.get("path", [])
        visit = None
        for r in range(lf["born"], end + 1):
            while pi < len(path_) and path_[pi][0] <= r:
                x, y = path_[pi][1], path_[pi][2]
                pi += 1
            if visit is None:
                for dx in (-2, -1, 0, 1, 2):
                    for dy in (-2, -1, 0, 1, 2):
                        if eline_at(x + dx, y + dy, r):
                            visit = r
                            break
                    if visit is not None:
                        break
        cause = None
        if lf["died"] is not None:
            r = lf["died"]
            lx, ly = lf["last_x"], lf["last_y"]
            if any(e[1] == "mine" and e[3] == lf["id"] for e in ev_r.get(r, ())):
                cause = "mine"
            else:
                for q in (r, r - 1):
                    for e in ev_r.get(q, ()):
                        if e[1] == "fire" and e[2] == them and (e[6], e[7]) == (lx, ly):
                            cause = e[3]
                            break
                    if cause:
                        break
            cause = cause or "other"
            side = "enemy" if cheb_block(lx, ly, ecore) < cheb_block(lx, ly, core) else "home"
            key = side + ":" + cause
            bl["deaths"][key] = bl["deaths"].get(key, 0) + 1
        if visit is not None:
            bl["visitors"] += 1
            bl["first_visit"] = visit if bl["first_visit"] is None else min(bl["first_visit"], visit)
            if lf["died"] is not None and lf["died"] - visit <= 20:
                bl["visit_dead20"][cause] = bl["visit_dead20"].get(cause, 0) + 1
    # our spikes beside the enemy line
    fwd = []
    for s in life:
        if s["team"] != us or s["kind"] != "spike":
            continue
        s_end = s["died"] if s["died"] is not None else N
        near = [o for o in eline if max(abs(o["x"] - s["x"]), abs(o["y"] - s["y"])) <= 1
                and o["born"] < s_end and (o["died"] is None or o["died"] > s["born"])]
        if not near:
            continue
        kills = sum(1 for o in near if o["died"] is not None and s["born"] < o["died"] <= s_end)
        heals = 0
        atk = 0
        tfire = {}
        for r in range(s["born"], s_end + 1):
            for e in ev_r.get(r, ()):
                if e[1] == "heal" and e[3] == them and max(abs(e[6] - s["x"]), abs(e[7] - s["y"])) <= 1:
                    heals += 1
                elif e[1] == "attack" and e[3] == them and (e[6], e[7]) == (s["x"], s["y"]):
                    atk += 1
                elif e[1] == "fire" and e[2] == them and (e[6], e[7]) == (s["x"], s["y"]):
                    tfire[e[3]] = tfire.get(e[3], 0) + 1
        fwd.append({"born": s["born"], "died": s["died"], "d": cheb_block(s["x"], s["y"], ecore), "do": cheb_block(s["x"], s["y"], core), "near": len(near),
                    "kills": kills, "eheals": heals, "eatk": atk, "efire": tfire})
    # enemy heals by the kind of the building healed
    eheal = {}
    bidx = {}
    for lf in life:
        if lf["team"] == them and lf["kind"] not in ("builder_bot",):
            if lf["kind"] == "core":
                for dx in (0, 1):
                    for dy in (0, 1):
                        bidx.setdefault((lf["x"] + dx, lf["y"] + dy), []).append((-1, N + 1, "core"))
            else:
                bidx.setdefault((lf["x"], lf["y"]), []).append((lf["born"], lf["died"] if lf["died"] is not None else N + 1, lf["kind"]))
    for r, evs in ev_r.items():
        for e in evs:
            if e[1] == "heal" and e[3] == them:
                k = next((kk for b, d, kk in bidx.get((e[6], e[7]), ()) if b <= r < d), "none")
                k = "line" if k in LINE else k
                eheal[k] = eheal.get(k, 0) + 1
    res = D["result"]
    return {"gid": g["gid"], "pop": g["pop"], "tag": g["tag"], "opp": g["opp"], "map": g["map"], "won": g["won"],
            "also_band": g.get("also_band", False), "rounds": N, "wc": res["win_condition"], "layout": layout,
            "t0": t0, "dry": dry, "dry_was": dry_was, "d12": d12, "go": go, "fire": fire,
            "conn_max_pre": max(conn_us[:t0 + 1]) if t0 is not None else None,
            "conn_at": {str(r): conn_us[r] for r in SAMPLES if r < N},
            "ti_max_after_t0": max(rows[r][us]["titanium"] for r in range(t0, min(N, t0 + 41))) if t0 is not None else None,
            "samples": samples, "builders": bl, "fwd": fwd, "eheal": eheal,
            "espikes_total": len(espikes), "emines": sum(1 for lf in life if lf["team"] == them and lf["kind"] == "mine")}


def main():
    H, games = scan5.game_list()
    print("$ python3 -I experiments/2026-11-22-selection-6/scan6.py")
    jobs = []
    refused = {}
    for g in games:
        if g["map"] in SEALED:
            refused["sealed map (not decoded)"] = refused.get("sealed map (not decoded)", 0) + 1
            continue
        if g["map"] in VERDICT_MAPS:
            refused["verdict-only map (not decoded)"] = refused.get("verdict-only map (not decoded)", 0) + 1
            continue
        why = scan5.refuse(H, g)
        if why:
            key = why.split(":")[0][:40]
            refused[key] = refused.get(key, 0) + 1
            continue
        jobs.append(g)
    assert not any(g["map"] in VERDICT_MAPS or g["map"] in SEALED for g in jobs)
    with mp.Pool(2) as pool:
        out = pool.map(one, jobs, chunksize=4)
    print("games listed %d, not decoded %d %s, decoded %d" % (len(games), sum(refused.values()), json.dumps(refused, sort_keys=True), len(out)))
    print("maps decoded: %s" % json.dumps(sorted(set(o["map"] for o in out))))
    with open(os.path.join(HERE, "scan6_games.jsonl"), "w") as fh:
        for o in out:
            fh.write(json.dumps(o, sort_keys=True, default=list) + "\n")
    print("rows written to scan6_games.jsonl; tables: tables6.py")
    print("EXIT lines: none")


if __name__ == "__main__":
    main()
