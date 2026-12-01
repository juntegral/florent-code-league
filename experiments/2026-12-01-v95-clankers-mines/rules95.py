"""Rule table from the mines95.py census (docs/build-v95-clankers-mines-2026-12-01.md section 1).
  python3 -I rules95.py CENSUS.jsonl"""
import json
import sys
from collections import Counter, defaultdict

L = [json.loads(l) for l in open(sys.argv[1])]
G = {o["gid"]: o for o in L if o["kind"] == "game"}
M = [o for o in L if o["kind"] == "mine"]
S = [o for o in L if o["kind"] == "spike"]


def q(xs):
    xs = sorted(xs)
    n = len(xs)
    return "min %s p10 %s p25 %s med %s p75 %s max %s" % (xs[0], xs[n // 10], xs[n // 4], xs[n // 2], xs[3 * n // 4], xs[-1]) if xs else "-"


def b(o, k):
    v = o[k]
    return v if isinstance(v, bool) or v is None else v > 0


def share(xs, k):
    c = Counter(b(o, k) for o in xs)
    n = len(xs)
    return "%d/%d (%.0f%%)" % (c[True], n, 100.0 * c[True] / n) if n else "-"


print("games %d  mines %d (%.2f/game, games with >=1: %d)  spikes %d (%.1f/game)" % (
    len(G), len(M), len(M) / len(G), sum(1 for g in G.values() if g["n_mines"]), len(S), len(S) / len(G)))
print("\n== MINES ==")
print("half", dict(Counter(o["half"] for o in M)))
print("fate", dict(Counter(o["fate"] for o in M)), "victims", dict(Counter(o["victim"] for o in M if o["fate"] == "triggered")))
print("round", q([o["r"] for o in M]))
print("cheb to THEIR core", q([o["d_their"] for o in M]), "| to OUR core", q([o["d_our"] for o in M]))
for k in ["their_belt_adj", "their_harv_adj", "ore_adj", "walked40", "walked_ever", "landing", "our_any_adj", "placer_thrown"]:
    print("  %-15s %s" % (k, share(M, k)))
print("trigger delay (rounds after laying)", q([o["fate_r"] - o["r"] for o in M if o["fate"] == "triggered"]))
print("our builders killed by Clankers mines: %d in %d games; per map:" % (
    sum(g["our_bb_killed_by_mine"] for g in G.values()), sum(1 for g in G.values() if g["our_bb_killed_by_mine"])))
pm = defaultdict(lambda: [0, 0, 0, 0])
for g in G.values():
    x = pm[g["map"]]
    x[0] += 1
    x[1] += g["n_mines"]
    x[2] += g["our_bb_killed_by_mine"]
    x[3] += g["res"] == 1
for m, x in sorted(pm.items()):
    sp = [o for o in S if o["map"] == m and o["half"] == "us"]
    print("  %-10s games %2d W %2d  mines/g %.1f  our builders killed by mine/g %.2f  their spikes in our half/g %.1f" % (
        m, x[0], x[3], x[1] / x[0], x[2] / x[0], len(sp) / x[0]))
for m in ("sognefjord", "fano", "hallands", "gotland"):
    c = Counter((o["us"], o["x"], o["y"]) for o in M if o["map"] == m)
    print("  most repeated mine tiles", m, c.most_common(6))

print("\n== SPIKES in OUR half ==")
U = [o for o in S if o["half"] == "us"]
K = [o for o in U if o["kills"]]
print("n %d (%.1f/game); killed something %d; kills %s" % (len(U), len(U) / len(G), len(K),
      dict(Counter(k for o in U for k, v in o["kills"].items() for _ in range(v)))))
print("round", q([o["r"] for o in U]))
print("cheb to OUR core", q([o["d_our"] for o in U]))
for k in ["our_belt_adj", "our_harv_adj", "our_any_adj", "ore_adj", "landing", "walked40", "placer_thrown"]:
    print("  %-14s all %-18s killers %s" % (k, share(U, k), share(K, k)))


def cat(o):
    if o["our_harv_adj"]:
        return "1 next to our harvester"
    if o["our_belt_adj"]:
        return "2 next to our conveyor"
    if o["ore_adj"]:
        return "3 next to ore (no building of ours)"
    return "4 none of these"


c = defaultdict(lambda: [0, 0, 0, 0])
for o in U:
    x = c[cat(o)]
    x[0] += 1
    x[1] += sum(o["kills"].values())
    x[2] += o["kills"].get("harvester", 0)
    x[3] += o["kills"].get("conveyor", 0) + o["kills"].get("splitter", 0)
for k in sorted(c):
    print("  %-38s n %5d  kills %5d  harvesters %4d  belts %5d" % (k, *c[k]))
print("first-kill delay", q([o["first_kill_r"] - o["r"] for o in K]))
print("life (rounds to removal, 1000 if alive)", q([(o["fate_r"] or 1000) - o["r"] for o in U]))
rb = Counter(min(o["r"] // 50, 8) * 50 for o in U)
print("by round bin", sorted(rb.items()))

print("\n== JOSEKI TEST: are the tiles fixed per (map, our seat)? ==")
print("fixed tile = a tile used in >= 50% of that cell's games (cells with >= 6 games)")
cells = defaultdict(set)
for g in G.values():
    cells[(g["map"], g["us"])].add(g["gid"])
for kind, half in (("mine", "them"), ("spike", "us")):
    tot_fixed = tot = 0
    for (m, s), gids in sorted(cells.items()):
        if len(gids) < 6:
            continue
        xs = [o for o in L if o["kind"] == kind and o["half"] == half and o["map"] == m and o["us"] == s]
        if not xs:
            continue
        per = defaultdict(set)
        for o in xs:
            per[(o["x"], o["y"])].add(o["gid"])
        fixed = {t for t, gs in per.items() if len(gs) >= 0.5 * len(gids)}
        nf = sum(1 for o in xs if (o["x"], o["y"]) in fixed)
        tot_fixed += nf
        tot += len(xs)
        firsts = sorted(min(o["r"] for o in xs if o["gid"] == g) for g in gids if any(o["gid"] == g for o in xs))
        if kind == "spike":
            print("  spike %-10s %s games %2d  per game %.1f  first r med %s  on fixed tiles %d/%d  fixed %s" % (
                m, s, len(gids), len(xs) / len(gids), firsts[len(firsts) // 2], nf, len(xs), sorted(fixed)[:8]))
    print("%s (%s half): %d/%d (%.0f%%) on fixed tiles" % (kind, half, tot_fixed, tot, 100.0 * tot_fixed / max(1, tot)))
