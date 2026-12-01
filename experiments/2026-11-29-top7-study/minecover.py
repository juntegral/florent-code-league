"""Chain cover by mines (and barriers / spikes): how much of each team's delivering chain has a guard beside it,
how many enemy builders its mines kill, and how many of its belts / harvesters the enemy kills.
Usage: python3 -I experiments/2026-11-29-top7-study/minecover.py [dir with games_index.jsonl] > minecover.jsonl
Per (game, side top-7 or us), at r100 / r200 / r400 (state after that round):
  deliv  = delivering belts + connected harvesters (graphfeat flow graph, tiles that reach the own core),
  m1     = share of those tiles with an own mine within Chebyshev 1, g1 = with an own mine/barrier/spike within Chebyshev 1,
  mines_alive, mines_far = own mines alive with Chebyshev > 4 from the own core footprint (on the lines, not the ring).
Whole game: mine_kills_bots = enemy builders hit by a mine_triggered event of this side's mine (victim died that round or next),
  belts_lost_enemy / harv_lost_enemy = own belts / harvesters that died with damage (not self-removed)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import TOP7, US, blocked  # noqa: E402
import extract as X  # noqa: E402
from siege import cheb_fp  # noqa: E402

G = X.G
GI = sys.argv[1] if len(sys.argv) > 1 else HERE


def main():
    for g in (json.loads(l) for l in open(os.path.join(GI, "games_index.jsonl"))):
        if not g.get("replay") or blocked(g["match_id"], g["map"], [g["A"]["id"], g["B"]["id"]]) or g["map"] == "oresund":
            continue
        sides = [t for t in "AB" if g[t]["id"] in TOP7 or g[t]["id"] == US]
        if not sides:
            continue
        D = X.decode.decode(g["replay"], True)
        life, ev = D["lifetimes"], D["events"]
        N = len(D["rounds"])
        cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
        byid = {l["id"]: l for l in life}
        dmg = {}
        for e in ev:
            if e[1] == "damage":
                dmg.setdefault(e[2], set()).add(e[0])
        out = {t: {"cover": {}} for t in sides}
        want = {r for r in (100, 200, 400) if r < N}
        for st in G.iter_states(g["replay"]):
            if st.r in want:
                for t in sides:
                    gr = G.flow_graph(st, t)
                    reach = G._reach_core(gr)
                    tiles = [p for p, k in gr["nodes"].items() if p in reach and k in ("conveyor", "splitter", "harvester")]
                    own = [(b["x"], b["y"], b["kind"]) for b in st.ents if b["team"] == t and b["kind"] in ("mine", "barrier", "spike")]
                    mines = [(x, y) for x, y, k in own if k == "mine"]
                    m1 = sum(1 for p in tiles if any(X.cheb(p, q) <= 1 for q in mines))
                    g1 = sum(1 for p in tiles if any(X.cheb(p, (x, y)) <= 1 for x, y, k in own))
                    out[t]["cover"][st.r] = {"deliv": len(tiles), "m1": round(m1 / len(tiles), 2) if tiles else None,
                                             "g1": round(g1 / len(tiles), 2) if tiles else None, "mines_alive": len(mines),
                                             "mines_far": sum(1 for q in mines if cheb_fp(q, cores[t]) > 4)}
            if st.r >= max(want or {0}):
                break
        for t in sides:
            o = X.oth(t)
            mk = 0
            for e in ev:
                if e[1] != "mine":
                    continue
                m, v = byid.get(e[2]), byid.get(e[3])
                if m and v and m["team"] == t and v["team"] == o and v["kind"] == "builder_bot" and v["died"] is not None and v["died"] - e[0] <= 1:
                    mk += 1
            lost = lambda kinds: sum(1 for l in life if l["team"] == t and l["kind"] in kinds and l["died"] is not None  # noqa: E731
                                     and l["died"] < N - 1 and (dmg.get(l["id"], set()) & {l["died"], l["died"] - 1}))
            row = {"gid": "%s_%s" % (g["match_id"], g["game"]), "map": g["map"], "team": TOP7.get(g[t]["id"], "us"),
                   "opp": TOP7.get(g[o]["id"], "us" if g[o]["id"] == US else g[o]["name"]), "won": D["result"]["winner"] == t,
                   "rounds": N, "mine_kills_bots": mk, "belts_lost_enemy": lost(("conveyor", "splitter")),
                   "harv_lost_enemy": lost(("harvester",)), "cover": out[t]["cover"]}
            print(json.dumps(row, sort_keys=True))
            sys.stdout.flush()


if __name__ == "__main__":
    main()
