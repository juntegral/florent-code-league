"""Table from killers.jsonl -> killrep.md (same groups as report.py). python3 -I killrep.py
Columns (kills = belts of the side destroyed before r400, all distances; near = Chebyshev <= 4 of the side's core):
  kills/g, near/g, spike%  share of kills with an enemy spike within Chebyshev 1 at the death round,
  stay     median rounds that spike stood after the kill (spike-kills only; to game end when it never died),
  relaid   median rounds to a belt on the tile again (relaid only), never% share never relaid,
  bar%     share of kills followed by a barrier of the side within Chebyshev 1 in 30 rounds,
  esp/g    enemy spikes placed before r400 within Chebyshev 4 of the side's core, elife their median life."""
import collections, json, os, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
WIN = ("O(1)", "we eat rocks", "Merch Trader", "Clankers")


def med(a):
    a = [x for x in a if x is not None]
    return round(st.median(a), 1) if a else None


def main():
    rows = [json.loads(l) for l in open(os.path.join(HERE, "killers.jsonl"))]
    g = collections.defaultdict(list)
    for r in rows:
        X = r["side"]
        team = r["names"][X]
        won = r["ws"] == X
        if r["us"] == X:
            opp = r["names"]["B" if X == "A" else "A"]
            if not won and opp in WIN:
                g[("us-L", r["map"])].append(r)
                g[("us-L", "*")].append(r)
        elif team in WIN and won:
            g[("win", r["map"])].append(r)
            g[("win", "*")].append(r)
            g[("win " + team, "*")].append(r)
    out = ["| 묶음 | 판 | kills/g | near/g | spike% | stay | relaid | never% | bar% | esp/g | elife |", "|---" * 11 + "|"]
    for k in sorted(g, key=lambda k: (k[1], k[0])):
        rs = g[k]
        K = [x for r in rs for x in r["kills"]]
        n = len(rs)
        sp = [x for x in K if x[2]]
        stay = [x[3] if x[3] is not None else 999 for x in sp]
        rel = [x[4] for x in K if x[4] is not None]
        out.append("| %s %s | %d | %.1f | %.1f | %s | %s | %s | %s | %s | %.1f | %s |" % (
            k[0], k[1], n, len(K) / n, sum(1 for x in K if x[1] <= 4) / n,
            round(len(sp) / len(K), 2) if K else None, med(stay), med(rel),
            round(sum(1 for x in K if x[4] is None) / len(K), 2) if K else None,
            round(sum(1 for x in K if x[5]) / len(K), 2) if K else None,
            sum(r["near_spikes"] for r in rs) / n, med([r["near_life"] for r in rs])))
    open(os.path.join(HERE, "killrep.md"), "w").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
