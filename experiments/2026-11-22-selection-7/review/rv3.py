#!/usr/bin/env python3
"""Review of selection argument 7, check of P5 / R2 / 13 item 2: are the W1 "walks that lead to no work" and the TURN label
made by builders that are away from home (the strike squad walks to the enemy core: bots/v13/strike.py, squad of up to 3,
excluded from ore assignment at bots/v13/core_unit.py:552-554)? Same games and refusals as count7.py (count7.game_list():
sealed and verdict maps dropped by name and held-out games refused before any decoding). Two worker processes.
  python3 -I experiments/2026-11-22-selection-7/review/rv3.py > experiments/2026-11-22-selection-7/review/rv3.txt
Per game, rounds 1-100, builder-rounds of builders alive the whole round (check7.py's classes, look-ahead 10):
  act / walk_work / walk_other / idle, each split by where the builder stands at the end of the round:
  home = walk distance to our core block <= to theirs (count7.walk_bfs from the core rings), away = otherwise
Per count7 sample round r <= 100: builders of ours away at r (joined to the count7 label of that sample).
first_away = first round a builder of ours stands within Chebyshev 7 of the enemy core block (strike rally_dist 7)."""
import json, os, sys
import multiprocessing as mp
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import count7 as C  # noqa: E402
G = C.G

def one(args):
    g, row = args
    us, them = g["us"], C.other(g["us"])
    D = C.decode.decode(g["path"], with_entities=True)
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    birth = {lf["id"]: lf.get("born") for lf in D["lifetimes"]}
    acts = {}
    for e in D["events"]:
        if e[1] in ("build_action", "heal", "attack") and e[3] == us and e[0] <= 125:
            acts.setdefault(e[2], set()).add(e[0])
    du = de = None
    prev = {}
    hist = {}
    away_at = {}
    first_away = None
    for st in G.iter_states(g["path"]):
        r = st.r
        if r > 100 or st.core[us] is None or st.core[them] is None:
            break
        if du is None:
            du = C.walk_bfs(st, C.ring(cores[us]))
            de = C.walk_bfs(st, C.ring(cores[them]))
        n_away = 0
        for b in st.bots[us]:
            p = (b["x"], b["y"])
            away = du.get(p, 10 ** 6) > de.get(p, 10 ** 6)
            n_away += away
            if first_away is None and C.cheb_block(p[0], p[1], cores[them]) <= 7:
                first_away = r
            if b["id"] in prev and (birth.get(b["id"]) is None or birth[b["id"]] < r):
                hist.setdefault(b["id"], []).append((r, prev[b["id"]] != p, away))
            prev[b["id"]] = p
        if r in C.SAMPLES:
            away_at[r] = n_away
    use = Counter()
    for bid, h in hist.items():
        A = acts.get(bid, set())
        for r, mv, away in h:
            if r in A:
                k = "act"
            elif mv:
                k = "walk_work" if any(r < a <= r + 10 for a in A) else "walk_other"
            else:
                k = "idle"
            use[(k, "away" if away else "home")] += 1
    lab = {}
    for k, v in row["samples"].items():
        r = int(k)
        if r <= 100 and r in away_at:
            lab[r] = (v["lab"]["main"], away_at[r])
    h = row["half"]
    cls = "pit" if h["pit"] else ("near" if h["D"] is not None and h["D"] <= 20 else "far")
    return {"gid": g["gid"], "pop": row["pop"], "won": row["won"], "map": row["map"], "cls": cls,
            "use": {"%s|%s" % k: n for k, n in use.items()}, "lab": lab, "first_away": first_away}

def main():
    games, refused = C.game_list()
    byid = {g["gid"]: g for g in games}
    rows = [json.loads(l) for l in open(os.path.join(HERE, "..", "count7_games.jsonl"))]
    jobs = [(byid[r["gid"]], r) for r in rows if r["gid"] in byid]
    print("refused before decoding:", json.dumps(refused, sort_keys=True))
    print("games", len(jobs))
    with mp.Pool(2) as pool:
        res = list(pool.imap_unordered(one, jobs, chunksize=4))
    print("\nA. W1 builder-round use by where the builder stands (shares of all builder-rounds of the group)")
    for p in ("band", "top8"):
        for c in ("near", "far"):
            for w in (True, False):
                gs = [x for x in res if x["pop"] == p and x["cls"] == c and x["won"] == w]
                tot = Counter()
                for x in gs:
                    tot.update(x["use"])
                n = sum(tot.values())
                if not n:
                    continue
                wo = tot["walk_other|home"] + tot["walk_other|away"]
                print("  %-4s %-4s %s games %3d  walk_other %.2f (home %.2f, away %.2f)  walk_work %.2f (away %.2f)  act %.2f  idle %.2f  share of walk_other that is away %.2f" % (
                    p, c, "W" if w else "L", len(gs), wo / n, tot["walk_other|home"] / n, tot["walk_other|away"] / n,
                    (tot["walk_work|home"] + tot["walk_work|away"]) / n, tot["walk_work|away"] / n,
                    (tot["act|home"] + tot["act|away"]) / n, (tot["idle|home"] + tot["idle|away"]) / n, wo and tot["walk_other|away"] / wo))
    print("\nB. first round a builder of ours is within Chebyshev 7 of the enemy core block (W1 only; None = not in W1)")
    for p in ("band", "top8"):
        for c in ("near", "far"):
            for w in (True, False):
                gs = [x for x in res if x["pop"] == p and x["cls"] == c and x["won"] == w]
                fa = sorted(x["first_away"] for x in gs if x["first_away"] is not None)
                if gs:
                    print("  %-4s %-4s %s games %3d  reached in W1 %3d  median round %s" % (
                        p, c, "W" if w else "L", len(gs), len(fa), fa[len(fa) // 2] if fa else None))
    print("\nC. W1 TURN samples with >= 1 builder of ours in the enemy half")
    for p in ("band", "top8"):
        for c in ("near", "far"):
            n = a = 0
            for x in res:
                if x["pop"] != p or x["cls"] != c:
                    continue
                for r, (L, k) in x["lab"].items():
                    if L == "TURN":
                        n += 1
                        a += k >= 1
            print("  %-4s %-4s TURN samples %5d  with a builder away %5d (%.2f)" % (p, c, n, a, a / n if n else 0))
    print("  by sample round (all non-pit): " + "  ".join(
        "r%d %.2f" % (r, (lambda v: sum(1 for k in v if k >= 1) / len(v) if v else 0)(
            [x["lab"][r][1] for x in res if x["cls"] != "pit" and r in x["lab"] and x["lab"][r][0] == "TURN"]))
        for r in (10, 25, 50, 75, 100)))

if __name__ == "__main__":
    main()
