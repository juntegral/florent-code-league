#!/usr/bin/env python3
"""Selection argument 7, check of the TURN label (written after tables7.txt showed that most W1 builder-rounds are moves:
a builder with no task explores, so "no free builder" may hide wandering). Same games and refusals as count7.py
(the game list is count7_games.jsonl, made only from games count7.game_list() let through).
Per game, W1 (rounds 1-100), builder-rounds of builders alive the whole round:
  act         the builder built, healed or attacked (decode events)
  walk_work   it moved, and it acts within the next 10 rounds (10 = a modelling choice: the median chain length of a
              free ore in the TURN samples is below 10 conveyors, tables7.txt T6 c_min; sensitivity 5 and 20 printed)
  walk_other  it moved and does not act within the next 10 rounds (exploring, returning, standing off)
  idle        it neither moved nor acted
Per TURN / LOGIC sample (count7 labels, main rule): harvesters of ours at r and at r + 20 (decode rows "kinds").
  python3 -I experiments/2026-11-22-selection-7/check7.py > experiments/2026-11-22-selection-7/check7.txt"""
import json
import multiprocessing as mp
import os
import statistics as stt
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import count7 as C  # noqa: E402

G = C.G
decode = C.decode


def one(args):
    g, row = args
    us = g["us"]
    D = decode.decode(g["path"], with_entities=True)
    rows = D["rounds"]
    N = len(rows)
    birth = {lf["id"]: lf.get("born") for lf in D["lifetimes"]}
    acts = {}
    for e in D["events"]:
        if e[1] in ("build_action", "heal", "attack") and e[3] == us and e[0] <= 125:
            acts.setdefault(e[2], set()).add(e[0])
    prev = {}
    moved = {}
    for st in G.iter_states(g["path"]):
        r = st.r
        if r > 100 or st.core[us] is None:
            break
        for b in st.bots[us]:
            p = (b["x"], b["y"])
            if b["id"] in prev and (birth.get(b["id"]) is None or birth[b["id"]] < r):
                moved.setdefault(b["id"], []).append((r, prev[b["id"]] != p))
            prev[b["id"]] = p
    out = {k: Counter() for k in (5, 10, 20)}
    for bid, hist in moved.items():
        A = acts.get(bid, set())
        for r, mv in hist:
            for k in out:
                if r in A:
                    out[k]["act"] += 1
                elif mv:
                    out[k]["walk_work" if any(r < a <= r + k for a in A) else "walk_other"] += 1
                else:
                    out[k]["idle"] += 1
    grow = {}
    for k, v in row["samples"].items():
        r = int(k)
        if r > 100 or v["lab"]["main"] not in ("TURN", "LOGIC"):
            continue
        h0 = rows[min(r, N - 1)][us]["kinds"].get("harvester", 0)
        h1 = rows[min(r + 20, N - 1)][us]["kinds"].get("harvester", 0)
        grow.setdefault(v["lab"]["main"], []).append(h1 - h0)
    return {"gid": g["gid"], "pop": row["pop"], "won": row["won"], "map": row["map"],
            "use": {str(k): dict(v) for k, v in out.items()}, "grow": grow}


def main():
    games, _ = C.game_list()
    byid = {g["gid"]: g for g in games}
    rows = [json.loads(l) for l in open(os.path.join(HERE, "count7_games.jsonl"))]
    jobs = [(byid[r["gid"]], r) for r in rows if r["gid"] in byid]
    print("games", len(jobs), "of", len(rows))
    with mp.Pool(2) as pool:
        res = list(pool.imap_unordered(one, jobs, chunksize=4))
    for k in ("5", "10", "20"):
        print("\nW1 builder-round use, look-ahead %s rounds" % k)
        for p in ("band", "top8"):
            for w in (True, False):
                for m in sorted(set(x["map"] for x in res)) + ["ALL"]:
                    gs = [x for x in res if x["pop"] == p and x["won"] == w and (m == "ALL" or x["map"] == m)]
                    tot = Counter()
                    for x in gs:
                        tot.update(x["use"][k])
                    n = sum(tot.values())
                    if not n or (k != "10" and m != "ALL"):
                        continue
                    print("  %-4s %s %-9s games %3d  " % (p, "W" if w else "L", m, len(gs)) +
                          "  ".join("%s %.2f" % (c, tot[c] / n) for c in ("act", "walk_work", "walk_other", "idle")))
    print("\nharvesters built in the 20 rounds after a W1 sample, by label (median, mean, share with >= 1)")
    for p in ("band", "top8"):
        for w in (True, False):
            for L in ("TURN", "LOGIC"):
                xs = [d for x in res if x["pop"] == p and x["won"] == w for d in x["grow"].get(L, [])]
                if xs:
                    print("  %-4s %s %-5s samples %5d  median %s  mean %.2f  >=1 %.2f" % (
                        p, "W" if w else "L", L, len(xs), stt.median(xs), sum(xs) / len(xs), sum(1 for d in xs if d >= 1) / len(xs)))


if __name__ == "__main__":
    main()
