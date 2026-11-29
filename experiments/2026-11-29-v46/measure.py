"""Local econ signature of a set of fcode games (v46 build, spec A of experiments/2026-11-29-top7-study/README.md 5).
Usage: python3 -I experiments/2026-11-29-v46/measure.py DIR [DIR...]   (DIR holds <A>-<B>-<map>.replay + .json)
Per game and side: connected Ti harvesters (graphfeat.flow_features, the study's definition) at r50/r100/r200/r300,
drops and recoveries (the study's extract.recover on the r10..r400 series), blackout (0 for 50+ rounds in r50..r400).
Summary per bot name: means, recovery share, blackout share, wins. Map names are only the allowed local ones."""
import collections, glob, json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat as G  # noqa: E402
BAN = {"sognefjord", "aland", "andoya", "gotland", "varanger", "lofoten", "samso", "inari"}
SER = tuple(range(10, 401, 10))


def recover(series):
    drops, rec = 0, []
    for i in range(1, len(series)):
        if series[i][1] < series[i - 1][1]:
            drops += 1
            lvl = series[i - 1][1]
            j = next((j for j in range(i, len(series)) if series[j][1] >= lvl), None)
            rec.append(series[j][0] - series[i - 1][0] if j is not None else None)
    return drops, rec


def game(rp):
    a, b, m = os.path.basename(rp)[:-7].split("-")[:3]
    assert m not in BAN
    js = rp[:-7] + ".json"
    win = None
    try:
        J = json.load(open(js))
        win = J.get("winner")
    except Exception:
        J = {}
    ser = {"A": [], "B": []}
    last = 0
    for st in G.iter_states(rp):
        last = st.r
        if st.r in SER:
            for t in "AB":
                _, conn = G.flow_features(st, t)
                ser[t].append((st.r, sum(1 for p in conn if st.env(*p) == G.ORE_TI)))
    out = []
    for t, name in (("A", a), ("B", b)):
        s = ser[t]
        d = dict(s)
        run = best = 0
        for r, v in s:
            if r < 50:
                continue
            run = run + 1 if v == 0 else 0
            best = max(best, run)
        dr, rec = recover(s)
        out.append({"bot": name, "opp": b if t == "A" else a, "map": m, "seat": t, "c50": d.get(50, 0), "c100": d.get(100, 0),
                    "c200": d.get(200, 0), "c300": d.get(300, 0), "drops": dr, "rec": sum(1 for x in rec if x is not None),
                    "bo": best * 10, "won": win == t or win == name, "rounds": last, "winner": win})
    return out


def main():
    rows = []
    for D in sys.argv[1:]:
        for rp in sorted(glob.glob(os.path.join(D, "*.replay"))):
            rows += game(rp)
    for r in rows:
        print("%-6s vs %-6s %-9s %s c50=%d c100=%d c200=%d c300=%d drops=%d rec=%d bo=%d won=%s rounds=%d" % (
            r["bot"], r["opp"], r["map"], r["seat"], r["c50"], r["c100"], r["c200"], r["c300"], r["drops"], r["rec"], r["bo"],
            r["won"], r["rounds"]))
    by = collections.defaultdict(list)
    for r in rows:
        by[(r["bot"], r["opp"])].append(r)
    print("\n%-14s %3s %6s %6s %6s %8s %6s %5s" % ("bot/opp", "n", "c100", "c200", "c300", "recov%", "bo50%", "wins"))
    for k, L in sorted(by.items()):
        n = len(L)
        dr = sum(r["drops"] for r in L)
        print("%-14s %3d %6.2f %6.2f %6.2f %7.0f%% %5.0f%% %5d" % (
            "%s/%s" % k, n, sum(r["c100"] for r in L) / n, sum(r["c200"] for r in L) / n, sum(r["c300"] for r in L) / n,
            100.0 * sum(r["rec"] for r in L) / max(1, dr), 100.0 * sum(1 for r in L if r["bo"] >= 50) / n,
            sum(1 for r in L if r["won"])))


if __name__ == "__main__":
    main()
