#!/usr/bin/env python3
"""topteam-count (stage 2, count first, no verdict, no bot change): two things the top-10 teams do that our bot lacks.

A. offensive spikes: spikes a side builds that stand beside an enemy building (harvester / belt) or kill one.
B. harvester destroy-and-rebuild (R-CLM-05 "partly", engine notes P21 / P23): a harvester removed without damage
   (cause self_removed, same rule as tools/replay/losstag.py analyze().cause) and a harvester of the same team placed on
   the same tile within 5 rounds.

Games: experiments/2026-11-26-lever-count/lever3_selected.json (group a = us vs a top-10 team, group b = top-10 vs top-10;
the holdout / verdict / sealed filters ran in lever3_select.py). Before every decode this script calls
graphfeat.refuse_holdout and tools/replay/holdout.Holdout.why with BOTH team ids and the map and asserts that the map is
neither sealed nor a verdict map. Replays stay outside the repo. The decode helpers (Game, cause, ring_status, bpos,
live_line) come from experiments/2026-11-26-arg11-count/spike_count.py with RMAX raised so that the whole game is read.

Cost model (MODEL, same as pkg2-count/count_gap.py): cost = floor(base * scale / 100), scale = 100 + sum of the shares of the
team's alive built entities (docs/florent-docs.md:1334, R-SCALE-01/04/05, R-DES-01); not checked against the Ti balance here.

Usage: python3 -I experiments/2026-11-26-topteam-count/topteam_count.py [LIMIT]  -> rows_a.jsonl.gz, rows_b.jsonl.gz (tee to topteam_count_log.txt)
"""
import gzip
import json
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-26-arg11-count"))
import graphfeat as G  # noqa: E402
import holdout as H  # noqa: E402
import spike_count as SC  # noqa: E402

SC.RMAX = 10 ** 6          # read whole games (Game.R = min(N - 1, RMAX))

OUR = SC.OUR
FORBID = SC.FORBID
BASE = {"builder_bot": 30, "harvester": 20, "conveyor": 3, "splitter": 6, "barrier": 3, "gunner": 20, "sentinel": 30,
        "launcher": 20, "spike": 20, "mine": 6}
SHARE = {"builder_bot": 20, "gunner": 20, "sentinel": 20, "harvester": 5, "launcher": 10, "spike": 10,
         "conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1}
BELTS = ("conveyor", "splitter")
CHK = (50, 100, 150, 300)
cheb = SC.cheb
other = SC.other
HOLD = H.Holdout()


def cost_model(g):
    """-> (cost per placed id, per-team list of (round, cost) for every spend incl. attack 2 and heal 1)."""
    scale = {"A": 100, "B": 100}
    cost = {}
    spend = {"A": [], "B": []}
    for e in g.ev:
        k = e[1]
        if k == "place":
            _, _, i, t, kind, x, y, hp = e
            if kind == "core":
                continue
            c = (BASE[kind] * scale[t]) // 100
            scale[t] += SHARE[kind]
            cost[i] = c
            spend[t].append((e[0], c))
        elif k == "remove":
            if e[4] != "core":
                scale[e[3]] -= SHARE[e[4]]
        elif k == "attack":
            spend[e[3]].append((e[0], 2))
        elif k == "heal":
            spend[e[3]].append((e[0], 1))
    return cost, spend


def tile_kind(g, p):
    e = g.env(p)
    return {G.ORE_TI: "ti", G.ORE_V: "volt"}.get(e, "floor")


def side_spikes(g, S, cost):
    """Spikes built by S (attacker) and what they did to D."""
    D = other(S)
    coreS, coreD = g.core[S], g.core[D]
    spikes = [l for l in g.life if l["team"] == S and l["kind"] == "spike"]
    dh = [l for l in g.life if l["team"] == D and l["kind"] == "harvester"]
    dc = [l for l in g.life if l["team"] == D and l["kind"] in BELTS]
    # D buildings killed by a spike: attribute to the earliest-born adjacent alive spike of S (as arg11)
    kills = {}
    dcause = {"harvester": {}, "belt": {}}
    for l in g.life:
        if l["team"] != D or l["kind"] in ("core", "builder_bot") or l["died"] is None:
            continue
        c = g.cause(l["died"], l["id"], D, l["x"], l["y"])
        kk = "harvester" if l["kind"] == "harvester" else ("belt" if l["kind"] in BELTS else None)
        if kk:
            dcause[kk].setdefault(c, []).append(l["died"])
        if c != "spike":
            continue
        ks = [s for s in spikes if cheb((s["x"], s["y"]), (l["x"], l["y"])) == 1 and s["born"] < l["died"]
              and (s["died"] is None or s["died"] >= l["died"])]
        ks.sort(key=lambda s: s["born"])
        if ks:
            kills.setdefault(ks[0]["id"], []).append((l["kind"], l["id"], l["died"]))
    rows = []
    for s in spikes:
        b, sp = s["born"], (s["x"], s["y"])
        end = s["died"] if s["died"] is not None else g.N
        r0 = max(b - 1, 0)

        def nearest(lst):
            best = None
            for l in lst:
                if g.alive(l, r0):
                    d = cheb(sp, (l["x"], l["y"]))
                    best = d if best is None else min(best, d)
            return best
        d_h, d_c = nearest(dh), nearest(dc)
        d_core = min(cheb(sp, q) for q in coreD) if coreD else None
        d_own = min(cheb(sp, q) for q in coreS) if coreS else None
        ring = g.ring_status(sp, r0, S)
        ring_en = {}
        for v in ring.values():
            if v.startswith("enemy:"):
                ring_en[v[6:]] = ring_en.get(v[6:], 0) + 1
        # first contact with an enemy economy building (harvester / belt) at Chebyshev 1 during the spike's life
        contact = None
        tgt = None
        for l in dh + dc:
            if cheb(sp, (l["x"], l["y"])) != 1:
                continue
            lo = max(b, l["born"])
            hi = min(end, l["died"] if l["died"] is not None else g.N)
            if lo >= hi:
                continue
            if contact is None or lo < contact[0]:
                contact = (lo, l["kind"], l["id"])
            if l["kind"] == "harvester" and (tgt is None or lo < tgt[0]):
                tgt = (lo, l)
        row = {"id": s["id"], "b": b, "x": sp[0], "y": sp[1], "tile": tile_kind(g, sp), "cost": cost.get(s["id"]),
               "d_h": d_h, "d_belt": d_c, "d_core": d_core, "d_own": d_own, "ring_en": ring_en,
               "contact": contact[:2] if contact else None,
               "contact_at_birth": bool(contact and contact[0] == b and g.byid[contact[2]]["born"] < b),
               "kills": [(k, i, d) for (k, i, d) in kills.get(s["id"], [])], "died": s["died"]}
        if tgt is not None:
            h = tgt[1]
            hp = (h["x"], h["y"])
            row["tgt_age"] = b - h["born"]
            row["tgt_born_after"] = h["born"] > b
            rr = max(b - 1, h["born"])
            row["tgt_ring_free"] = sum(1 for v in g.ring_status(hp, rr, D).values() if v == "free")
            row["tgt_tile_free_at_birth"] = g.ring_status(hp, h["born"], D).get(sp) == "free"
            row["tgt_ti"] = g.env(hp) == G.ORE_TI
            row["tgt_core_d"] = min(cheb(hp, q) for q in coreD) if coreD else None
            row["tgt_killed_by_spike"] = (h["died"] is not None
                                          and g.cause(h["died"], h["id"], D, hp[0], hp[1]) == "spike")
        # placing builder
        ba = [x for x in g.build_at.get((b, sp[0], sp[1]), []) if x[1] == S]
        if ba:
            bid, _, bx, by = ba[0]
            bl = g.byid.get(bid)
            row["builder"] = bid
            row["b_stand_own"] = min(cheb((bx, by), q) for q in coreS) if coreS else None
            row["b_stand_en"] = min(cheb((bx, by), q) for q in coreD) if coreD else None
            if bl is not None:
                path = bl.get("path", [])
                pos = g.bpos.get(bid, {})
                row["b_age"] = b - bl["born"]
                row["b_moves"] = sum(1 for p in path if p[0] <= b)
                row["b_moves30"] = sum(1 for p in path if b - 30 < p[0] <= b)
                row["b_maxown"] = max([min(cheb(q, c) for c in coreS) for r, q in pos.items() if r <= b] or [0])
                moved = set(p[0] for p in path)
                still = 0
                for r in range(b - 1, max(bl["born"], b - 200) - 1, -1):
                    if r in moved:
                        break
                    still += 1
                row["b_still"] = still           # rounds without a move just before the placing round
                dw = 0
                for r in range(b, max(bl["born"], b - 60) - 1, -1):
                    q = pos.get(r)
                    if q is None or cheb(q, sp) > 2:
                        break
                    dw += 1
                row["b_dwell2"] = dw             # consecutive rounds within Chebyshev 2 of the spike tile, ending at b
        rows.append(row)
    per_b = {}
    for r_ in rows:
        if r_.get("builder") is not None:
            per_b[r_["builder"]] = per_b.get(r_["builder"], 0) + 1
    for r_ in rows:
        if r_.get("builder") is not None:
            r_["b_nspikes"] = per_b[r_["builder"]]
    return rows, dcause


def ring_open(g, D, r):
    """Defender view at round r: harvesters of D alive, with >= 1 / >= 2 free ring tiles (attacker could place a spike)."""
    out = {"alive": 0, "ti": 0, "free1": 0, "free2": 0, "ti_free1": 0, "free_sum": 0}
    for h in g.life:
        if h["team"] != D or h["kind"] != "harvester" or not g.alive(h, r):
            continue
        ti = g.env((h["x"], h["y"])) == G.ORE_TI
        n = sum(1 for v in g.ring_status((h["x"], h["y"]), r, D).values() if v == "free")
        out["alive"] += 1
        out["ti"] += ti
        out["free1"] += n >= 1
        out["free2"] += n >= 2
        out["ti_free1"] += ti and n >= 1
        out["free_sum"] += n
    return out


def side_rebuilds(g, S, cost):
    harv = sorted((l for l in g.life if l["team"] == S and l["kind"] == "harvester"), key=lambda l: l["born"])
    by_tile = {}
    for l in harv:
        by_tile.setdefault((l["x"], l["y"]), []).append(l)
    cache = {}

    def live(r):
        if r not in cache:
            cache[r] = g.live_line(S, r)
        return cache[r]
    rebuilds, selfrem_norebuild = [], []
    ncon = 0
    coreS = g.core[S]
    for l in harv:
        d = l["died"]
        if d is None:
            continue
        p = (l["x"], l["y"])
        if g.cause(d, l["id"], S, p[0], p[1]) != "self_removed":
            continue
        nxt = [h for h in by_tile[p] if d <= h["born"] <= d + 5 and h["id"] != l["id"]]
        ti = g.env(p) == G.ORE_TI
        age = d - l["born"]
        rec = {"d": d, "x": p[0], "y": p[1], "ti": ti, "age_old": age, "phase": age % 4,
               "core_d": min(cheb(p, q) for q in coreS) if coreS else None}
        if not nxt:
            selfrem_norebuild.append(rec)
            continue
        h2 = nxt[0]
        rec["reb"] = h2["born"]
        rec["gap"] = h2["born"] - d
        rec["cost"] = cost.get(h2["id"])
        rec["ti_bal"] = g.D["rounds"][max(d - 1, 0)][S]["titanium"]
        ba = [x for x in g.build_at.get((h2["born"], p[0], p[1]), []) if x[1] == S]
        rec["builder"] = ba[0][0] if ba else None
        if ncon < 80 or d <= 300:
            ncon += 1
            rec["conn_before"] = p in live(max(d - 1, 0))
            rec["conn_after"] = p in live(min(h2["born"], g.N - 1))
        else:
            rec["conn_before"] = rec["conn_after"] = None
        rebuilds.append(rec)
    chk = {}
    for r in CHK:
        if r >= g.N:
            continue
        ln = live(r)
        hv = [h for h in harv if g.alive(h, r)]
        chk[r] = {"harv": len(hv), "conn": sum(1 for h in hv if (h["x"], h["y"]) in ln),
                  "conn_ti": sum(1 for h in hv if (h["x"], h["y"]) in ln and g.env((h["x"], h["y"])) == G.ORE_TI),
                  "ti_bal": g.D["rounds"][r][S]["titanium"]}
    return rebuilds, selfrem_norebuild, chk


def process(sel):
    path = sel["path"]
    assert sel["map"] not in FORBID
    ids = sel["ids"]
    for s in ("A", "B"):
        G.refuse_holdout(path, sel["map"], ids[s])
        assert HOLD.why(sel["match_id"], sel["map"], ids[s]) is None, "holdout"
    g = SC.Game(path)
    cost, spend = cost_model(g)
    out = []
    for S in ("A", "B"):
        D = other(S)
        sp_rows, dcause = side_spikes(g, S, cost)
        rb, norb, chk = side_rebuilds(g, S, cost)
        rw = g.D["rounds"]
        coll = {r: rw[min(r, g.N - 1)][S]["titanium_collected"] for r in (100, 150, 300)}
        coll_end = rw[g.N - 1][S]["titanium_collected"]

        def sp_by(r, S=S):
            return sum(c for (rr, c) in spend[S] if rr <= r)
        orow = {}
        for r in (50, 100, 150):
            if r < g.N:
                orow[r] = ring_open(g, S, r)     # S as the defender (what an enemy would see of S's harvesters)
        hb = lambda R, S=S: sum(1 for l in g.life if l["team"] == S and l["kind"] == "harvester" and l["born"] <= R)  # noqa: E731
        out.append({"group": sel["group"], "match_id": sel["match_id"], "game": sel["game"], "map": sel["map"], "side": S,
                    "is_us": ids[S] == OUR, "team_id": ids[S], "team_name": sel["names"][S], "opp_id": ids[D],
                    "opp_name": sel["names"][D], "version": sel["versions"][S], "rounds": g.N,
                    "spikes": sp_rows, "dcause": dcause, "rebuilds": rb, "selfrem_norebuild": norb, "chk": chk,
                    "ring_of_this_side": orow,
                    "coll": {"r100": coll[100], "r150": coll[150], "r300": coll[300], "end": coll_end},
                    "spent": {"r150": sp_by(150), "r300": sp_by(300), "end": sp_by(10 ** 9)},
                    "harv_built": {"r150": hb(150), "r300": hb(300), "end": hb(10 ** 9)}})
    return out


def safe(sel):
    try:
        return process(sel)
    except SystemExit as e:
        return {"error": "refuse: %s" % e, "sel": sel["match_id"]}
    except Exception as e:  # noqa: BLE001
        import traceback
        return {"error": "%s: %s %s" % (type(e).__name__, e, traceback.format_exc()[-600:]), "sel": sel["match_id"]}


def selections():
    sels = []
    for s in json.load(open(os.path.join(ROOT, "experiments", "2026-11-26-lever-count", "lever3_selected.json"))):
        d = json.load(open(s["feat"]))
        sels.append({"group": s["group"], "path": s["path"], "match_id": s["match_id"], "game": s["game"], "map": s["map"],
                     "ids": {t: d["teams"][t]["team_id"] for t in "AB"}, "names": {t: d["teams"][t]["team_name"] for t in "AB"},
                     "versions": {t: d["teams"][t]["version"] for t in "AB"}})
    return sels


def main():
    sels = selections()
    lim = int(sys.argv[1]) if len(sys.argv) > 1 else None
    if lim:
        sels = sels[:lim]
    n_err = n_rows = 0
    fhs = {g_: gzip.open(os.path.join(HERE, "rows_%s.jsonl.gz" % g_), "wt") for g_ in "ab"}   # split: each file < 5 MB
    with Pool(2) as pool:
        for res in pool.imap_unordered(safe, sels, chunksize=4):
            if isinstance(res, dict):
                n_err += 1
                print("error:", res)
                continue
            for row in res:
                fhs[row["group"]].write(json.dumps(row, separators=(",", ":")) + "\n")
                n_rows += 1
    for f_ in fhs.values():
        f_.close()
    print("games:", len(sels), "rows:", n_rows, "errors:", n_err)
    print("EXIT 1" if n_err else "EXIT 0")


if __name__ == "__main__":
    main()
