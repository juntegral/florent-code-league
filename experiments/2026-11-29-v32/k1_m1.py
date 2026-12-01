"""K1 wrongly-on count m1 of local games (fact): mines of our side at Chebyshev 2 of our core block whose 8 neighbours hold
no tile of a delivering titanium line (a belt forward of a connected Ti harvester, or that harvester: graphfeat flow graph)
in any of the rounds [placed - 8, placed] (the m1 rule of docs/verdict-arg13.md 14).
  python3 -I experiments/2026-11-29-v32/k1_m1.py ROWS.jsonl   (rows of run_safety.sh)"""
import json, os, sys
from collections import deque
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import graphfeat as G  # noqa: E402


def deliv(st, team):
    g = G.flow_graph(st, team)
    reach = G._reach_core(g)
    hs = [p for p, k in g["nodes"].items() if k == "harvester" and p in reach and st.env(*p) == G.ORE_TI]
    out = set(hs)
    dq = deque(hs)
    while dq:
        u = dq.popleft()
        for q in g["edges"].get(u, ()):
            if q != G.CORE and q in reach and q not in out:
                out.add(q)
                dq.append(q)
    return out


def one(path, team):
    hist = []
    mines = {}
    core = None
    bad = tot = 0
    for st in G.iter_states(path):
        if core is None and st.core[team] is not None:
            core = (st.core[team]["x"], st.core[team]["y"])
        hist.append(deliv(st, team))
        if len(hist) > 9:
            hist.pop(0)
        for p, b in st.bld.items():
            if b["team"] == team and b["kind"] == "mine" and b["id"] not in mines and core is not None:
                d = max(max(core[0] - p[0], 0, p[0] - (core[0] + 1)), max(core[1] - p[1], 0, p[1] - (core[1] + 1)))
                mines[b["id"]] = d
                if d != 2:
                    continue
                tot += 1
                nb = set((p[0] + dx, p[1] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1))
                if not any(nb & h for h in hist):
                    bad += 1
    return tot, bad


def main():
    print("$ python3 -I experiments/2026-11-29-v32/k1_m1.py %s" % sys.argv[1])
    agg = {}
    for l in open(sys.argv[1]):
        r = json.loads(l)
        tot, bad = one(r["replay"], r["seat"])
        t = "v31" if r["tag"].startswith("v31") else r["tag"]
        a = agg.setdefault(t, [0, 0])
        a[0] += tot
        a[1] += bad
        print("%-12s %-9s seat %s  ring2 mines %d  m1 %d" % (r["tag"], r["map"], r["seat"], tot, bad))
    for t, (tot, bad) in sorted(agg.items()):
        print("%s: ring2 mines %d, m1 (no delivering line tile beside in [t-8, t]) %d" % (t, tot, bad))


if __name__ == "__main__":
    main()
