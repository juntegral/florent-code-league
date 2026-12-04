"""Early predictors of the result: bins -> games, win rate; best single split accuracy.

  python3 -I experiments/2026-12-04-variance/predict.py FEAT.jsonl [--vers 135,136,...]"""
import json
import sys
from collections import Counter, defaultdict


def load(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def val(g, R, k):
    c = g["cp"].get(str(R))
    if c is None:
        return None
    return c.get(k)


def ratio(g, R):
    c = g["cp"].get(str(R))
    if c is None:
        return None
    return (c["tc_us"] + 10) / (c["tc_them"] + 10)


def hit_by(g, R):
    f = g["first_core_hit"]
    return int(f is not None and f <= R)


PRED = [
    ("conn_us@100", lambda g: val(g, 100, "conn_us"), [0, 1, 2, 3, 4]),
    ("conn_us@150", lambda g: val(g, 150, "conn_us"), [0, 1, 2, 3, 4, 5]),
    ("conn_us@200", lambda g: val(g, 200, "conn_us"), [0, 1, 2, 3, 4, 6]),
    ("conn_us-conn_them@150", lambda g: None if val(g, 150, "conn_us") is None else val(g, 150, "conn_us") - val(g, 150, "conn_them"), [-3, -1, 0, 1, 3]),
    ("tc_us@100", lambda g: val(g, 100, "tc_us"), [0, 200, 300, 400, 500]),
    ("tc_us@200", lambda g: val(g, 200, "tc_us"), [0, 400, 700, 1000, 1500]),
    ("tc ratio us/them@100", lambda g: ratio(g, 100), [0, 0.7, 0.9, 1.1, 1.5]),
    ("tc ratio us/them@200", lambda g: ratio(g, 200), [0, 0.7, 0.9, 1.1, 1.5]),
    ("tc ratio us/them@400", lambda g: ratio(g, 400), [0, 0.7, 0.9, 1.1, 1.5]),
    ("enemy spikes our half@100", lambda g: val(g, 100, "espk_half"), [0, 1, 2, 3]),
    ("enemy spikes our half@200", lambda g: val(g, 200, "espk_half"), [0, 1, 2, 4]),
    ("enemy spikes by our line@150", lambda g: val(g, 150, "espk_line"), [0, 1, 2]),
    ("our line pieces lost by 200", lambda g: val(g, 200, "line_lost"), [0, 1, 4, 8, 15]),
    ("raid kills by 100", lambda g: val(g, 100, "raid_kills"), [0, 1, 3, 6, 10]),
    ("raid kills by 200", lambda g: val(g, 200, "raid_kills"), [0, 1, 3, 6, 10, 20]),
    ("raid kills - line lost by 200", lambda g: None if val(g, 200, "raid_kills") is None else val(g, 200, "raid_kills") - val(g, 200, "line_lost"), [-50, -5, 0, 1, 5, 10]),
    ("our builders dead by 200", lambda g: val(g, 200, "bdead_us"), [0, 1, 2, 4]),
    ("our builders alive@200", lambda g: val(g, 200, "bld_us"), [0, 3, 5, 7, 9]),
    ("enemy sentinels@200", lambda g: val(g, 200, "sent_them"), [0, 1, 2, 4]),
    ("enemy sentinels@300", lambda g: val(g, 300, "sent_them"), [0, 1, 2, 4]),
    ("core hit by 200", lambda g: hit_by(g, 200), [0, 1]),
    ("core hit by 400", lambda g: hit_by(g, 400), [0, 1]),
    ("our core hp@300", lambda g: val(g, 300, "hp_us"), [0, 1, 300, 500]),
]


def binof(v, edges):
    b = None
    for e in edges:
        if v >= e:
            b = e
    return b


def table(G, name, f, edges):
    rows = defaultdict(lambda: [0, 0])
    miss = [0, 0]
    for g in G:
        v = f(g)
        if v is None:
            miss[0] += 1
            miss[1] += g["win"]
            continue
        b = binof(v, edges)
        rows[b][0] += 1
        rows[b][1] += g["win"]
    out = []
    for i, e in enumerate(edges):
        if e in rows:
            n, w = rows[e]
            hi = edges[i + 1] if i + 1 < len(edges) else None
            lab = (">=%s" % e) if hi is None else ("[%s,%s)" % (e, hi))
            out.append("%s n=%d W%%=%d" % (lab, n, round(100 * w / n)))
    if miss[0]:
        out.append("ended before: n=%d W%%=%d" % (miss[0], round(100 * miss[1] / miss[0])))
    # best single threshold accuracy (either direction)
    vs = sorted((f(g), g["win"]) for g in G if f(g) is not None)
    best = 0
    for t in sorted({v for v, _ in vs}):
        a = sum(1 for v, w in vs if (v >= t) == bool(w))
        best = max(best, a, len(vs) - a)
    acc = round(100 * best / len(vs)) if vs else 0
    base = round(100 * max(sum(w for _, w in vs), len(vs) - sum(w for _, w in vs)) / len(vs)) if vs else 0
    return "%-32s %s | best split acc %d%% (base %d%%, n=%d)" % (name, "; ".join(out), acc, base, len(vs))


def main():
    G = load(sys.argv[1])
    if "--vers" in sys.argv:
        vs = set(sys.argv[sys.argv.index("--vers") + 1].split(","))
        G = [g for g in G if g["ver"] in vs]
    if "--opp" in sys.argv:
        G = [g for g in G if g["opp"] == sys.argv[sys.argv.index("--opp") + 1]]
    if "--seat" in sys.argv:
        G = [g for g in G if g["seat"] == sys.argv[sys.argv.index("--seat") + 1]]
    print("games", len(G), "wins", sum(g["win"] for g in G))
    for opp in sorted({g["opp"] for g in G}):
        s = [g for g in G if g["opp"] == opp]
        print("  %-9s %d/%d" % (opp, sum(g["win"] for g in s), len(s)), dict(Counter(g["wc"] for g in s if not g["win"])))
    for mp in sorted({g["map"] for g in G}):
        s = [g for g in G if g["map"] == mp]
        print("  %-9s %d/%d" % (mp, sum(g["win"] for g in s), len(s)))
    print()
    for name, f, edges in PRED:
        print(table(G, name, f, edges))


if __name__ == "__main__":
    main()
