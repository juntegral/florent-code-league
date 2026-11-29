"""Economy inputs for the theory note, from the top-7 study rows (no new replay decoding).
Usage: python3 -I experiments/2026-11-29-econ-theory/measure.py [sides.jsonl]  ->  measure.txt
Reads experiments/2026-11-29-top7-study/sides.jsonl (already filtered: no scoring/judging map, holdout checked).
Definitions (all from extract.py fields):
  g      = Ti collected per connected-Ti-harvester-round, pooled ratio over r100-r400:
           (ti_coll_at[400]-ti_coll_at[100]) / (10 * sum conn_ti_series samples r110..r400).
  h      = cut hazard per connected-harvester-round, r10-r400: sum of decreases of conn_ti_series between
           10-round samples / (10 * sum of samples). A cut repaired inside 10 rounds is not seen (h is a lower bound).
  rec    = conn_recover (rounds to get back to the pre-drop level; None = never by r400).
  belts  = flow[200].deliv / flow[200].conn_ti (delivering belts per connected Ti harvester), maxlen = max_chain_tiles.
  bank   = ti_bank_at (stock).  spend = sum of base costs of 'built' (base Ti units) per game.
  diff   = own ti_coll_end - opponent ti_coll_end in titanium_collected games (paired by gid).
oresund is left out (degenerate harvester pulsing map), as in recovery.py."""
import collections, json, math, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "2026-11-29-top7-study", "sides.jsonl")
rows = [json.loads(l) for l in open(SRC)]
rows = [r for r in rows if r["map"] != "oresund"]
BASE = {"conveyor": 3, "splitter": 6, "barrier": 3, "mine": 6, "harvester": 20, "spike": 20, "launcher": 20,
        "gunner": 20, "sentinel": 30, "builder_bot": 30, "core": 0}


def med(L):
    L = [x for x in L if x is not None]
    return statistics.median(L) if L else None


def q(L, p):
    L = sorted(x for x in L if x is not None)
    if not L:
        return None
    return L[min(len(L) - 1, int(p * len(L)))]


def f(v, d=2):
    return "-" if v is None else (("%." + str(d) + "f") % v if isinstance(v, float) else str(v))


def stats(L):
    hr = drops = 0
    num = den = 0
    for r in L:
        s = r["conn_ti_series"]
        hr += 10 * sum(s)
        drops += sum(max(0, s[i - 1] - s[i]) for i in range(1, len(s)))
        c = r["ti_coll_at"]
        if r["rounds"] >= 400 and "400" in c and "100" in c:
            num += c["400"] - c["100"]
            den += 10 * sum(s[10:40])
    return hr, drops, (num / den if den else None)


by = collections.defaultdict(list)
for r in rows:
    by[r["team"]].append(r)

out = []
out.append("source %s, sides %d (oresund out)" % (os.path.relpath(SRC, HERE), len(rows)))
out.append("")
out.append("A. per victim team: g (Ti / conn-harvester-round), h (cuts / conn-harvester-round), 1/h, recovery, chains, stock")
out.append("%-14s %4s %6s %8s %7s %6s %7s %6s %6s %6s %6s %6s %6s %7s" % (
    "team", "n", "g", "h", "1/h", "drops", "rec%", "recMd", "belts", "maxln", "bk50", "bk100", "bk200", "spend"))
for t, L in sorted(by.items()):
    hr, dr, g = stats(L)
    rec = [x for r in L for x in r["conn_recover"]]
    got = [x for x in rec if x is not None]
    bl = [r["flow"]["200"]["deliv"] / r["flow"]["200"]["conn_ti"] for r in L
          if "200" in r["flow"] and r["flow"]["200"].get("conn_ti")]
    ml = [r["flow"]["200"]["max_chain_tiles"] for r in L if "200" in r["flow"] and r["flow"]["200"].get("conn_ti")]
    sp = [sum(BASE.get(k, 0) * v for k, v in r["built"].items()) for r in L]
    h = dr / hr if hr else None
    out.append("%-14s %4d %6s %8s %7s %6d %6s%% %6s %6s %6s %6s %6s %6s %7s" % (
        t, len(L), f(g), f(h, 4), f(1 / h, 0) if h else "-", dr, f(100.0 * len(got) / max(1, len(rec)), 0),
        f(med(got), 0), f(med(bl), 1), f(med(ml)), f(med([r["ti_bank_at"].get("50") for r in L])),
        f(med([r["ti_bank_at"].get("100") for r in L])), f(med([r["ti_bank_at"].get("200") for r in L])), f(med(sp))))

out.append("")
out.append("B. hazard on the victim by attacker (h per conn-harvester-round; drops / harvester-rounds)")
pair = collections.defaultdict(list)
for r in rows:
    pair[(r["team"] == "us", r["opp"])].append(r)
out.append("%-8s %-14s %4s %8s %7s %9s" % ("victim", "attacker", "n", "h", "1/h", "hrounds"))
for (isus, opp), L in sorted(pair.items()):
    hr, dr, _ = stats(L)
    out.append("%-8s %-14s %4d %8s %7s %9d" % ("us" if isus else "top", opp, len(L), f(dr / hr, 4) if hr else "-",
                                              f(hr / dr, 0) if dr else "inf", hr))

out.append("")
out.append("C. our stock and ammo (us rows): quantiles p25/p50/p75")
U = by["us"]
for k in ("50", "100", "200", "400"):
    v = [r["ti_bank_at"].get(k) for r in U]
    out.append("  ti_bank r%-4s %s / %s / %s   (n=%d)" % (k, q(v, .25), q(v, .5), q(v, .75), len([x for x in v if x is not None])))
for name in ("volt_coll_end", "ammo_max"):
    v = [r[name] for r in U]
    out.append("  %-13s %s / %s / %s" % (name, q(v, .25), q(v, .5), q(v, .75)))
sh = [sum(v for k, v in r["shots"].items() if k in ("gunner", "sentinel")) for r in U]
amm = [r["shots"].get("gunner", 0) * 4 + r["shots"].get("sentinel", 0) * 10 for r in U]
out.append("  gun+sentinel shots p50 %s, ammo fired p25/p50/p75 %s / %s / %s" % (q(sh, .5), q(amm, .25), q(amm, .5), q(amm, .75)))
fired_share = [a / (2.0 * r["volt_coll_end"]) for a, r in zip(amm, U) if r["volt_coll_end"]]
out.append("  ammo fired / ammo made (2 x Voltium) p25/p50/p75 %s / %s / %s (games with Voltium %d)" % (
    f(q(fired_share, .25)), f(q(fired_share, .5)), f(q(fired_share, .75)), len(fired_share)))
out.append("  first Voltium harvester r p50 %s; first Ti harvester r p50 %s" % (
    med([r["first_v_harv_r"] for r in U]), med([r["first_ti_harv_r"] for r in U])))
for t, L in sorted(by.items()):
    v = [r["volt_coll_end"] for r in L]
    a = [r["shots"].get("gunner", 0) * 4 + r["shots"].get("sentinel", 0) * 10 for r in L]
    out.append("  %-14s Voltium p50 %5s  ammo fired p50 %5s  won-by-core %d/%d  lost-by-core %d/%d" % (
        t, med(v), med(a), sum(1 for r in L if r["won"] and r["cond"] == "core_destroyed"), len(L),
        sum(1 for r in L if not r["won"] and r["cond"] == "core_destroyed"), len(L)))

out.append("")
out.append("D. final collected Ti difference in titanium_collected games (paired by gid)")
g2 = collections.defaultdict(list)
for r in rows:
    g2[r["gid"]].append(r)
diffs = []
for gid, L in g2.items():
    if len(L) == 2 and L[0]["cond"] == "titanium_collected":
        diffs.append(abs(L[0]["ti_coll_end"] - L[1]["ti_coll_end"]))
diffs.sort()
out.append("  games %d, |diff| p10 %s p25 %s p50 %s; share |diff| < 500: %s, < 1000: %s" % (
    len(diffs), q(diffs, .1), q(diffs, .25), q(diffs, .5),
    f(sum(1 for d in diffs if d < 500) / max(1, len(diffs))), f(sum(1 for d in diffs if d < 1000) / max(1, len(diffs)))))
# local density of the signed difference at 0: share of games with |diff| < w, divided by 2w
for w in (250, 500, 1000):
    dens = sum(1 for d in diffs if d < w) / max(1, len(diffs)) / (2.0 * w)
    out.append("  dP(win)/dTi near a tie (w=%d): %.2e per Ti  ->  1 game-loss = %.0f Ti" % (w, dens, 1 / dens if dens else 0))
cd = sum(1 for L in g2.values() if L[0]["cond"] == "core_destroyed")
out.append("  core_destroyed games %d of %d paired" % (cd, len(g2)))
print("\n".join(out))
