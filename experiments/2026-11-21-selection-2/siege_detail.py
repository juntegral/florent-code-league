#!/usr/bin/env python3
"""Detail of calc.py B: every game (v10 and v4d lists of scene_server.games()) in which the enemy placed >= 4 sentinels within
squared distance 32 of our core inside 10 rounds of the first. Per game: our plan's blocking reason (plan.plan_rows) at the
first siege sentinel and its spans since GO; the walking distance model of strike.travel (Manhattan between the cores - 7);
enemy sentinel placement rounds; our core's hp by round from the first; where our squad builders were at the first siege
sentinel (Chebyshev distance to the enemy core block); enemy buildings within Chebyshev 7 of the enemy core at GO.
  python3 -I experiments/2026-11-21-selection-2/siege_detail.py > experiments/2026-11-21-selection-2/siege_detail.txt"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for d in ("2026-11-20-replay-reading", "2026-11-21-v10-local", "2026-11-21-v10-server"):
    sys.path.insert(0, os.path.join(ROOT, "experiments", d))
import plan  # noqa: E402
import rr  # noqa: E402
import scene_server  # noqa: E402

decode = rr.decode


def cheb_block(x, y, ex, ey):
    return max(max(ex - x, 0, x - (ex + 1)), max(ey - y, 0, y - (ey + 1)))


def one(g):
    if g["map"] in scene_server.SEALED or g["map"] in ("oresund", "inari"):
        return None
    try:
        path = rr.open_game(g)
    except rr.Refused:
        return None
    us = g["us"]
    them = "B" if us == "A" else "A"
    D = decode.decode(path, with_entities=True)
    core = next(c for c in D["header"]["cores"] if c["team"] == us)
    ec = next(c for c in D["header"]["cores"] if c["team"] == them)
    cx, cy = core["pos"]
    ex, ey = ec["pos"]
    fp = [(cx + a, cy + b) for a in (0, 1) for b in (0, 1)]
    sent = [e for e in D["events"] if e[1] == "place" and e[3] == them and e[4] == "sentinel"
            and min((e[5] - a) ** 2 + (e[6] - b) ** 2 for a, b in fp) <= 32]
    if not sent or sum(1 for e in sent if e[0] <= sent[0][0] + 10) < 4:
        return None
    r0 = sent[0][0]
    rows = plan.plan_rows(g)
    go = None
    for x in rows[:r0 + 1]:
        if x["phase"] == 1 and go is None:
            go = x["r"]
        if x["phase"] == 0:
            go = None
    sp = [(a, b, v) for a, b, v in plan.spans(rows, "why") if b >= (go if go is not None else r0) and a <= r0 + 15 and (b - a >= 2 or v == "-")]
    hp = [row[us]["core_hp"] for row in D["rounds"]]
    # our builders at r0: Chebyshev distance to the enemy core block
    where = []
    for lf in D["lifetimes"]:
        if lf["team"] != us or lf["kind"] != "builder_bot" or lf["born"] > r0 or (lf["died"] is not None and lf["died"] <= r0):
            continue
        x, y = lf["x"], lf["y"]
        for q in lf.get("path") or []:
            if q[0] > r0:
                break
            x, y = q[1], q[2]
        where.append(cheb_block(x, y, ex, ey))
    return {"ver": g["version"], "opp": g["opponent"], "map": g["map"], "won": g["won"], "end": len(rows) - 1, "r0": r0,
            "sent_rounds": [e[0] for e in sent], "go": go, "why_r0": rows[r0]["why"], "row": rows[r0], "spans": sp,
            "travel_model": max(5, abs(ex - cx) + abs(ey - cy) - 7), "hp": hp[r0:r0 + 16],
            "ours_dist_to_enemy_core": sorted(where),
            "our_sentinels": sum(1 for e in D["events"] if e[1] == "place" and e[3] == us and e[4] == "sentinel"),
            "enemy_core_hp_end": D["rounds"][-1][them]["core_hp"]}


def main():
    import multiprocessing as mp
    with mp.Pool(2) as pool:
        res = [o for o in pool.map(one, scene_server.games()) if o is not None]
    print("siege games %d (won %d)" % (len(res), sum(o["won"] for o in res)))
    for o in res:
        x = o["row"]
        print("v%s %s %s %s end r%d | first siege sentinel r%d, placed at %s | our GO r%s, reason then %s (stock %d, Ti %d, need_ti %.0f, "
              "squad %d, arrived %d) | travel model %d | our builders' Chebyshev distance to the enemy core then %s | our sentinels "
              "placed in the game %d, enemy core hp at the end %d" % (
                  "10" if o["ver"] == 9 else "4d", o["opp"][:10], o["map"], "W" if o["won"] else "L", o["end"], o["r0"], o["sent_rounds"],
                  o["go"], o["why_r0"], x["stock"], x["ti"], x["need_ti"], x["squad"], x["arrived"], o["travel_model"],
                  o["ours_dist_to_enemy_core"], o["our_sentinels"], o["enemy_core_hp_end"]))
        print("     spans since GO:", o["spans"])
        print("     our core hp from the first siege sentinel:", o["hp"])


if __name__ == "__main__":
    main()
