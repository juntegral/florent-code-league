#!/usr/bin/env python3
"""Review of argument 11 (independent reviewer, 2026-11-26): how often our own later builds land on tiles that the M1 ring
would hold a mine on. Counts only; same games and filters as spike_count.py (refuse_holdout with both team ids and the
forbidden-map assert before each decode).

Our sides (U, U20, W as in ring_ti.py; sides that reached r150). For each our Ti harvester born <= r150, the ring tiles free
at birth+10 (ring_ti.py's free10; mines of the modelled M1 ring, complete at T_ring = born + 2k). Counted per game:
  ore      ring tiles that are ore (Ti / Voltium)
  later    ring tiles on which we built something after T_ring while that harvester was alive (in the real game, no mines):
           by kind (harvester = a later harvester on a ring ore tile, conveyor = a chain through the ring, other)
In the bot as it is, a tile with our own mine has bkind K_MINE (bots/v15/mapmem.py:26-31): nav walks only bkind 0
(bots/v15/nav.py:82,105,147,169), standable() is bkind 0 / conveyor / splitter (bots/v15/builder.py:574-580), and do_task
ends a task on an ore with a non-harvester building of ours as R_BLOCKED other_bld (bots/v15/builder.py:797-799).
Usage: python3 -I experiments/2026-11-26-arg11-count/review_ring_use.py > review_ring_use_log.txt"""
import os
import sys
from collections import Counter
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spike_count as SC  # noqa: E402


def process(sel):
    assert sel["map"] not in SC.FORBID
    for s in ("A", "B"):
        SC.G.refuse_holdout(sel["path"], sel["map"], sel["ids"][s])
    us = next((s for s in ("A", "B") if sel["ids"][s] == SC.OUR), None)
    if us is None or not (sel["group"] == "a" or sel["window"]):
        return None
    g = SC.Game(sel["path"])
    if g.N <= 150:
        return None
    R = g.R
    c = Counter()
    seen = set()
    mine_tiles = []
    for h in g.life:
        if h["team"] != us or h["kind"] != "harvester" or h["born"] > 150 or g.env((h["x"], h["y"])) != SC.G.ORE_TI:
            continue
        p = (h["x"], h["y"])
        st = g.ring_status(p, min(h["born"] + 10, R), us)
        free = [q for q, v in st.items() if v == "free"]
        tr = h["born"] + 2 * len(free)
        hend = h["died"] if h["died"] is not None else R + 1
        c["rings"] += 1 if free else 0
        c["mines"] += len(free)
        for q in free:
            e = g.env(q)
            if e in (SC.G.ORE_TI, getattr(SC.G, "ORE_V", None)):
                c["ore"] += 1
            if e == SC.G.ORE_TI:
                c["ore_ti"] += 1
            mine_tiles.append(q)
            for l in g.occ.get(q, ()):
                if l["team"] == us and tr < l["born"] < hend and l["born"] <= R and (q, l["id"]) not in seen:
                    seen.add((q, l["id"]))
                    k = l["kind"] if l["kind"] in ("harvester", "conveyor") else "other"
                    c["later_" + k] += 1
    return {"group": sel["group"], "window": sel["window"], "version": sel["versions"][us], "c": dict(c)}


def safe(sel):
    try:
        return process(sel)
    except SystemExit as e:
        return {"error": "refuse: %s" % e}
    except Exception as e:  # noqa: BLE001
        return {"error": "%s: %s" % (type(e).__name__, e)}


def main():
    print("$ python3 -I experiments/2026-11-26-arg11-count/review_ring_use.py")
    rows, err = [], 0
    with Pool(2) as pool:
        for res in pool.imap_unordered(safe, SC.selections(), chunksize=4):
            if res is None:
                continue
            if "error" in res:
                err += 1
                print("error:", res)
                continue
            rows.append(res)
    sets = {"U": [r for r in rows if r["group"] == "a"],
            "U20": [r for r in rows if r["group"] == "a" and (r["version"] or 0) >= 20],
            "W": [r for r in rows if r["window"]]}
    keys = ("rings", "mines", "ore", "ore_ti", "later_harvester", "later_conveyor", "later_other")
    for k, ss in sets.items():
        n = len(ss)
        t = Counter()
        g1 = Counter()
        for r in ss:
            t.update(r["c"])
            for kk in ("later_harvester", "later_conveyor"):
                if r["c"].get(kk):
                    g1[kk] += 1
        print("%s: games %d; per game %s; games with a later harvester on a ring tile %d, with a later conveyor on a ring tile %d" % (
            k, n, ", ".join("%s %.2f" % (kk, t[kk] / n) for kk in keys), g1["later_harvester"], g1["later_conveyor"]))
    print("errors:", err)
    print("EXIT 1" if err else "EXIT 0")


if __name__ == "__main__":
    main()
