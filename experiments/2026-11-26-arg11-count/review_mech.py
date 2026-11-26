#!/usr/bin/env python3
"""Review of argument 11 (independent reviewer, 2026-11-26): mechanism counts the argument did not make. Counts only.

Same games and the same filters as spike_count.py (its selections(); graphfeat.refuse_holdout with both team ids and the
forbidden-map assert run BEFORE each decode, in process()). Window r0-300, state after round r.

Part 1, our spike-killed Ti harvesters (died <= r150; sets U, U20, W as in ring_ti.py) under an M1 ring modelled as: mines on
the ring tiles free at birth+10 (ring_ti.py's free10), ring complete at T_ring = born + 2k (k = free10; the argument's 2k
model, 3.1), never re-laid. The first killer spike (tile sp, born b) is put in one class, in this order:
  early     b <= T_ring (the ring is not complete when the spike is placed)
  notfree   sp was not free at birth+10 (a building stood there that was gone by b: e1-type)
  cleared   sp free at birth+10, and another enemy spike at Chebyshev 1 of sp fired in [T_ring, b-1] (R-MIN-03: that strike
            would have removed the mine on sp; e2-type)
  blocked   the rest: the mine on sp would still stand at b (R-MIN-07: the placement fails)
  For "blocked": the placing builder's stand tile is a ring tile free at birth+10 (it would have stepped on a mine, R-MIN-08).
Part 2, top teams (T, both sides of group b): Ti harvesters born <= r140 by ring state at birth+10 (free10 = 0 or > 0, own
  mines in the ring 0 or >= 1): share with an enemy spike placed at Chebyshev 1 after birth+10; for those with mines, whether
  that spike's tile held one of its mines at birth+10, and how that mine ended (triggered by a bot / removed by damage).
Part 3, R-MIN-10: our gunner shots (U20, W; r <= r300) whose line from the gunner to its target crosses a tile that the
  modelled M1 ring would hold a mine on at that round (a ring tile, free at birth+10, of our Ti harvester alive with
  T_ring <= r, and still empty in the game at r): such a shot would be blocked by our own mine.
Usage: python3 -I experiments/2026-11-26-arg11-count/review_mech.py > review_mech_log.txt"""
import gzip
import json
import os
import sys
from collections import Counter
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spike_count as SC  # noqa: E402

N8 = SC.N8
cheb = SC.cheb
RT = 150


def sgn(v):
    return (v > 0) - (v < 0)


def side(g, S, sets):
    E = SC.other(S)
    R = g.R
    out = {"p1": [], "p2": [], "p3": Counter()}
    spikesE = [l for l in g.life if l["team"] == E and l["kind"] == "spike" and l["born"] <= R]
    harvS = [l for l in g.life if l["team"] == S and l["kind"] == "harvester" and l["born"] <= R and g.env((l["x"], l["y"])) == SC.G.ORE_TI]
    fireE = {}
    for r, lst in g.fires.items():
        for (ft, fk, fx, fy, tx, ty) in lst:
            if ft == E and fk == "spike":
                fireE.setdefault((fx, fy), set()).add(r)
    ringinfo = []
    for h in harvS:
        p = (h["x"], h["y"])
        r10 = min(h["born"] + 10, R)
        st10 = g.ring_status(p, r10, S)
        free = set(q for q, v in st10.items() if v == "free")
        tr = h["born"] + 2 * len(free)
        ringinfo.append((h, p, free, tr, st10))
        died = h["died"] if (h["died"] is not None and h["died"] <= R) else None
        cause = g.cause(died, h["id"], S, p[0], p[1]) if died is not None else None
        if "us" in sets and cause == "spike" and died <= RT:
            ks = [s for s in spikesE if cheb((s["x"], s["y"]), p) == 1 and s["born"] < died and (s["died"] is None or s["died"] >= died)]
            ks.sort(key=lambda s: s["born"])
            if not ks:
                continue
            s = ks[0]
            sp, b = (s["x"], s["y"]), s["born"]
            if b <= tr:
                c = "early"
            elif sp not in free:
                c = "notfree"
            else:
                clr = any(o["id"] != s["id"] and cheb((o["x"], o["y"]), sp) == 1 and
                          any(tr <= rr <= b - 1 for rr in fireE.get((o["x"], o["y"]), ()))
                          for o in spikesE)
                c = "cleared" if clr else "blocked"
            stand_mine = None
            if c == "blocked":
                ba = [x for x in g.build_at.get((b, sp[0], sp[1]), []) if x[1] == E]
                if ba:
                    st = (ba[0][2], ba[0][3])
                    stand_mine = st in free
            out["p1"].append({"c": c, "stand_mine": stand_mine, "age": b - h["born"], "k": len(free)})
        if "T" in sets and h["born"] <= 140:
            mines = set(q for q, v in st10.items() if v == "own:mine")
            hend = died if died is not None else R + 1
            adj = [s for s in spikesE if cheb((s["x"], s["y"]), p) == 1 and s["born"] >= r10 and s["born"] < hend]
            adj.sort(key=lambda s: s["born"])
            row = {"free0": not free, "mines": len(mines), "exposed": bool(adj), "on_mine": None, "mine_end": None}
            if adj and mines:
                sp = (adj[0]["x"], adj[0]["y"])
                if sp in mines:
                    row["on_mine"] = True
                    ml = next((l for l in g.occ.get(sp, ()) if l["kind"] == "mine" and l["team"] == S and g.alive(l, r10)), None)
                    if ml is not None and ml["died"] is not None:
                        if ml["id"] in set(e[2] for e in g.ev if e[1] == "mine"):   # [round, "mine", mine id, victim id, x, y]
                            row["mine_end"] = "triggered"
                        else:
                            row["mine_end"] = g.cause(ml["died"], ml["id"], S, sp[0], sp[1])
                else:
                    row["on_mine"] = False
            out["p2"].append(row)
    if "us" in sets:
        for r, lst in g.fires.items():
            if r > R:
                continue
            for (ft, fk, fx, fy, tx, ty) in lst:
                if ft != S or fk != "gunner":
                    continue
                vx, vy = sgn(tx - fx), sgn(ty - fy)
                tiles = []
                q = (fx + vx, fy + vy)
                n = 0
                while q != (tx, ty) and n < 4:
                    tiles.append(q)
                    q = (q[0] + vx, q[1] + vy)
                    n += 1
                tgt = g.bld((tx, ty), r)
                tk = (tgt["kind"] if tgt is not None and tgt["team"] == E else "other")
                blocked = False
                for (h, p, free, tr, _) in ringinfo:
                    if not g.alive(h, r) or tr > r:
                        continue
                    if any(t in free and g.bld(t, r) is None for t in tiles):
                        blocked = True
                        break
                out["p3"]["shots"] += 1
                out["p3"]["shots_" + tk] += 1
                if blocked:
                    out["p3"]["blocked"] += 1
                    out["p3"]["blocked_" + tk] += 1
    return out


def process(sel):
    assert sel["map"] not in SC.FORBID
    for s in ("A", "B"):
        SC.G.refuse_holdout(sel["path"], sel["map"], sel["ids"][s])
    us = None
    tset = sel["group"] == "b"
    for s in ("A", "B"):
        if sel["ids"][s] == SC.OUR:
            us = s
    want = []
    if us is not None and (sel["group"] == "a" or sel["window"]):
        want.append((us, ("us",)))
    if tset:
        want += [("A", ("T",)), ("B", ("T",))]
    if not want:
        return []
    g = SC.Game(sel["path"])
    if g.N <= 150:
        return []
    res = []
    for S, sets in want:
        o = side(g, S, sets)
        o["p3"] = dict(o["p3"])
        res.append({"sets": sets, "group": sel["group"], "window": sel["window"], "version": sel["versions"][S], **o})
    return res


def safe(sel):
    try:
        return process(sel)
    except SystemExit as e:
        return {"error": "refuse: %s" % e}
    except Exception as e:  # noqa: BLE001
        return {"error": "%s: %s" % (type(e).__name__, e)}


def pct(a, b):
    return "%d/%d (%.0f%%)" % (a, b, 100.0 * a / b) if b else "0/0"


def main():
    print("$ python3 -I experiments/2026-11-26-arg11-count/review_mech.py")
    sels = SC.selections()
    rows, err = [], 0
    with Pool(2) as pool:
        for res in pool.imap_unordered(safe, sels, chunksize=4):
            if isinstance(res, dict):
                err += 1
                print("error:", res)
                continue
            rows.extend(res)
    with gzip.open(os.path.join(HERE, "review_mech_rows.jsonl.gz"), "wt") as fh:
        for r in rows:
            fh.write(json.dumps(r, separators=(",", ":")) + "\n")
    sets = {"U": [r for r in rows if "us" in r["sets"] and r["group"] == "a"],
            "U20": [r for r in rows if "us" in r["sets"] and r["group"] == "a" and (r["version"] or 0) >= 20],
            "W": [r for r in rows if "us" in r["sets"] and r["window"]]}
    print("## part 1: our spike-killed Ti harvesters (<= r150) under the modelled M1 ring")
    for k, ss in sets.items():
        p1 = [x for r in ss for x in r["p1"]]
        c = Counter(x["c"] for x in p1)
        bl = [x for x in p1 if x["c"] == "blocked"]
        sm = sum(1 for x in bl if x["stand_mine"])
        print("%s: sides %d, kills %d: %s; blocked with the placing builder standing on a ring mine tile %s" % (
            k, len(ss), len(p1), ", ".join("%s %s" % (n, pct(c[n], len(p1))) for n in ("early", "notfree", "cleared", "blocked")),
            pct(sm, len(bl))))
    print("## part 2: top teams (T) Ti harvesters born <= r140, by ring state at birth+10")
    p2 = [x for r in rows if "T" in r["sets"] for x in r["p2"]]
    for f0 in (True, False):
        for m in (True, False):
            g = [x for x in p2 if x["free0"] == f0 and (x["mines"] > 0) == m]
            print("- free10 %s, own mines in ring %s: harvesters %d, enemy spike at Cheb 1 placed after birth+10 %s" % (
                "= 0" if f0 else "> 0", ">= 1" if m else "= 0", len(g), pct(sum(1 for x in g if x["exposed"]), len(g))))
    ex = [x for x in p2 if x["exposed"] and x["mines"] > 0]
    om = [x for x in ex if x["on_mine"]]
    print("- exposed with mines: first adjacent spike on a tile that held its mine at birth+10 %s; how that mine ended %s" % (
        pct(len(om), len(ex)), dict(Counter(x["mine_end"] for x in om))))
    print("## part 3: our gunner shots crossing a modelled ring-mine tile (R-MIN-10)")
    for k in ("U20", "W"):
        t = Counter()
        for r in sets[k]:
            t.update(r["p3"])
        print("%s: gunner shots %d (at enemy spikes %d), crossing a modelled ring mine %s (at enemy spikes %s)" % (
            k, t["shots"], t["shots_spike"], pct(t["blocked"], t["shots"]), pct(t["blocked_spike"], t["shots_spike"])))
    print("errors:", err)
    print("EXIT 1" if err else "EXIT 0")


if __name__ == "__main__":
    main()
