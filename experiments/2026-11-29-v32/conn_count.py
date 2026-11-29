"""Connected-Ti count of local games (fact, not a gate): for each replay and our seat, the Ti harvesters (harvester of our
team on an ORE_TI tile) connected to our core at r150 (graphfeat.flow_graph + _reach_core, the lever of
experiments/2026-11-26-lever-count), at the last round, the Ti harvesters built by r150 that were never connected by
r150 ("orphans"), and our timed-out turns and max unit-turn exec time (bot_output).
  python3 -I experiments/2026-11-29-v32/conn_count.py ROWS.jsonl   (rows: {"replay", "seat", "tag", "map", "seed"})"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402
import graphfeat as G  # noqa: E402


def one(path, seat):
    d = decode.decode(path, True)
    team = {lf["id"]: lf["team"] for lf in d["lifetimes"]}
    tle, mx = 0, 0
    for turn in decode.read_replay(path).get("turns", []):
        for u in turn.get("updates", []):
            bo = u.get("bot_output")
            if bo is not None and team.get(bo.get("id", 0)) == seat:
                tle += 1 if bo.get("tled") else 0
                mx = max(mx, bo.get("exec_time_us", 0))
    ever, conn_ever, c150, clast, last = set(), set(), None, 0, 0
    for st in G.iter_states(path):
        g = G.flow_graph(st, seat)
        reach = G._reach_core(g)
        ti = [p for p, k in g["nodes"].items() if k == "harvester" and st.env(*p) == G.ORE_TI]
        ids = {p: st.bld[p]["id"] for p in ti}
        cn = [p for p in ti if p in reach]
        if st.r is not None and st.r <= 150:
            ever |= set(ids[p] for p in ti)
            conn_ever |= set(ids[p] for p in cn)
        if st.r == 150:
            c150 = len(cn)
        clast = len(cn)
        last = st.r
    return {"c150": c150, "clast": clast, "last": last, "ti_by150": len(ever), "orphan_by150": len(ever - conn_ever),
            "tle": tle, "max_us": mx}


def main():
    rows = [json.loads(l) for l in open(sys.argv[1])]
    agg = {}
    print("$ python3 -I experiments/2026-11-29-v32/conn_count.py %s" % sys.argv[1])
    for r in rows:
        o = one(r["replay"], r["seat"])
        print("%-5s %-9s seed %-2s seat %s  c150 %-4s clast %-3s (r%-4s) ti_by150 %-3s orphan_by150 %-3s tle %d max_us %d" % (
            r["tag"], r["map"], r["seed"], r["seat"], o["c150"], o["clast"], o["last"], o["ti_by150"], o["orphan_by150"],
            o["tle"], o["max_us"]))
        a = agg.setdefault(r["tag"], {"n": 0, "c150": 0, "n150": 0, "ti": 0, "orph": 0, "tle": 0, "mx": 0})
        a["n"] += 1
        if o["c150"] is not None:
            a["c150"] += o["c150"]
            a["n150"] += 1
        a["ti"] += o["ti_by150"]
        a["orph"] += o["orphan_by150"]
        a["tle"] += o["tle"]
        a["mx"] = max(a["mx"], o["max_us"])
    for t, a in sorted(agg.items()):
        print("%s: games %d, mean c150 %.2f over %d games reaching r150, Ti by r150 %d, orphans by r150 %d, timed-out turns %d, max unit-turn %d us" % (
            t, a["n"], a["c150"] / max(1, a["n150"]), a["n150"], a["ti"], a["orph"], a["tle"], a["mx"]))


if __name__ == "__main__":
    main()
