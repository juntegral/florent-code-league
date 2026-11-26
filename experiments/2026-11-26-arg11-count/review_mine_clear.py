#!/usr/bin/env python3
"""Review of argument 11 (independent reviewer, 2026-11-26): do top teams clear the defender's mines before placing a spike?
Counts only; group b games (top 10 vs top 10) of spike_count.py's selections, same filters (refuse_holdout with both team
ids and the forbidden-map assert before each decode).

Per attacking team (team name of the side E that attacks side S's mines): S mines placed <= r300 and how they ended in the
window (triggered by a bot of E / removed by an E builder attack (R-MIN-02) / removed by an E spike strike (R-MIN-03) /
other / standing), and for the mines removed by an E builder attack or spike strike: an E building placed on that tile within
10 rounds (kind; spike = clear-then-place), and whether the mine was in the ring (Chebyshev 1) of a live S harvester then.
Usage: python3 -I experiments/2026-11-26-arg11-count/review_mine_clear.py > review_mine_clear_log.txt"""
import os
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spike_count as SC  # noqa: E402


def process(sel):
    if sel["group"] != "b":
        return None
    assert sel["map"] not in SC.FORBID
    for s in ("A", "B"):
        SC.G.refuse_holdout(sel["path"], sel["map"], sel["ids"][s])
    g = SC.Game(sel["path"])
    R = g.R
    trig = set(e[2] for e in g.ev if e[1] == "mine")   # [round, "mine", mine id, victim id, x, y]
    out = []
    for S in ("A", "B"):
        E = SC.other(S)
        c = Counter()
        for m in g.life:
            if m["team"] != S or m["kind"] != "mine" or m["born"] > R:
                continue
            c["mines"] += 1
            q = (m["x"], m["y"])
            ring = any(h["team"] == S and h["kind"] == "harvester" and SC.cheb((h["x"], h["y"]), q) == 1 and g.alive(h, m["born"])
                       for h in g.life)
            if ring:
                c["ring_mines"] += 1
            if m["died"] is None or m["died"] > R:
                c["standing"] += 1
                continue
            if m["id"] in trig:
                end = "triggered"
            else:
                end = g.cause(m["died"], m["id"], S, q[0], q[1])
            c["end_" + end] += 1
            if end in ("builder", "spike"):
                nxt = next((l for l in g.occ.get(q, ()) if l["team"] == E and m["died"] <= l["born"] <= m["died"] + 10), None)
                k = nxt["kind"] if nxt is not None else "none"
                c["%s_then_%s" % (end, k)] += 1
                if ring:
                    c["ring_%s" % end] += 1
                    c["ring_%s_then_%s" % (end, k)] += 1
        out.append({"att": sel["names"][E], "c": dict(c)})
    return out


def safe(sel):
    try:
        return process(sel)
    except SystemExit as e:
        return {"error": "refuse: %s" % e}
    except Exception as e:  # noqa: BLE001
        return {"error": "%s: %s" % (type(e).__name__, e)}


def main():
    print("$ python3 -I experiments/2026-11-26-arg11-count/review_mine_clear.py")
    by = defaultdict(Counter)
    games = Counter()
    err = 0
    with Pool(2) as pool:
        for res in pool.imap_unordered(safe, SC.selections(), chunksize=4):
            if res is None:
                continue
            if isinstance(res, dict):
                err += 1
                print("error:", res)
                continue
            for r in res:
                by[r["att"]].update(r["c"])
                games[r["att"]] += 1
    tot = Counter()
    for a in by:
        tot.update(by[a])
    print("all attackers: %s" % dict(sorted(tot.items())))
    for a, c in sorted(by.items(), key=lambda kv: -kv[1]["mines"]):
        rb = c["ring_builder"]
        print("- attacker %s (%d sides): defender mines %d (in a harvester ring %d); removed by its builder attacks %d (ring %d, then its spike within 10 rounds %d), by its spike strikes %d, triggered %d" % (
            a, games[a], c["mines"], c["ring_mines"], c["end_builder"], rb, c["ring_builder_then_spike"], c["end_spike"], c["end_triggered"]))
    print("errors:", err)
    print("EXIT 1" if err else "EXIT 0")


if __name__ == "__main__":
    main()
