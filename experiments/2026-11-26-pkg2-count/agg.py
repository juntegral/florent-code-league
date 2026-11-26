#!/usr/bin/env python3
"""pkg2-count aggregation (no verdict): tables from count_rows.jsonl.gz.
Sample: games (group a = us vs top-10, group b = top-10 vs top-10) where BOTH sides have the r150 checkpoint (game longer than 150 rounds).
Group a is split into 'us' and 'opp' (same games). Group b sides are pooled ('b').
Usage: python3 -I experiments/2026-11-26-pkg2-count/agg.py [--ver LO HI]  (version band of OUR side in group a)"""
import gzip
import json
import os
import statistics as S
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in gzip.open(os.path.join(HERE, "count_rows.jsonl.gz"), "rt")]
LO, HI = 0, 99
if "--ver" in sys.argv:
    i = sys.argv.index("--ver")
    LO, HI = int(sys.argv[i + 1]), int(sys.argv[i + 2])
idx = {(r["match_id"], r["game"], r["side"]): r for r in rows}


def oth(r):
    return idx[(r["match_id"], r["game"], "B" if r["side"] == "A" else "A")]


def ok(r):
    return "150" in r["R"] and "150" in oth(r)["R"]


A = [r for r in rows if r["group"] == "a" and ok(r)]
us = [r for r in A if r["is_us"] and LO <= r["version"] <= HI]
opp = [oth(r) for r in us]
B = [r for r in rows if r["group"] == "b" and ok(r)]
print("band: our version %d-%d" % (LO, HI))
print("games a: %d (us sides %d, opp sides %d); b sides %d" % (len(us), len(us), len(opp), len(B)))
GROUPS = (("us", us), ("opp", opp), ("b", B))
CAUSES = ("spike", "turret", "builder", "mine", "pit", "other", "self_removed")
CATS = ("harvester", "conveyor", "barrier", "gunner", "sentinel", "spike", "launcher", "builder", "mine", "attack", "heal")


def mean(rs, f, R):
    v = [f(r["R"][R]) for r in rs if R in r["R"]]
    return S.mean(v) if v else float("nan")


def tab(title, items, R_list=("50", "100", "150"), fmt="%.2f"):
    print("\n### " + title)
    print("| item | " + " | ".join("%s r%s" % (g, R) for R in R_list for g, _ in GROUPS) + " |")
    print("|---|" + "---|" * (len(R_list) * len(GROUPS)))
    for name, f in items:
        print("| %s | " % name + " | ".join(fmt % mean(rs, f, R) for R in R_list for _, rs in GROUPS) + " |")


tab("1. builders (per side, mean)", [
    ("alive", lambda x: x["builders_alive"]), ("built", lambda x: x["builders_built"]),
    ("lost: spike", lambda x: x["builders_lost"]["spike"]), ("lost: turret", lambda x: x["builders_lost"]["turret"]),
    ("lost: builder attack", lambda x: x["builders_lost"]["builder"]), ("lost: mine", lambda x: x["builders_lost"]["mine"]),
    ("lost: other damage", lambda x: x["builders_lost"]["other"]),
    ("removed, no damage (self_removed)", lambda x: x["builders_lost"]["self_removed"]),
    ("builder-rounds (born+1..min(died-1,r))", lambda x: x["builder_rounds"])])
print("\nbuilder spawn timing (spawn round of the k-th builder incl. the round-0 one; mean over sides that reached it)")
print("| k | us | opp | b |\n|---|---|---|---|")
for k in range(1, 9):
    cells = []
    for g, rs in GROUPS:
        v = [r["spawn_rounds_first12"][k - 1] for r in rs if len(r["spawn_rounds_first12"]) >= k]
        cells.append("%.1f (n=%d)" % (S.mean(v), len(v)) if v else "-")
    print("| %d | %s |" % (k, " | ".join(cells)))

tab("2. harvesters (all kinds; per side mean)", [
    ("built", lambda x: x["harv_built"]), ("alive", lambda x: x["harv_alive"]), ("alive on Ti ore", lambda x: x["harv_alive_ti"]),
    ("built on Ti ore", lambda x: x["harv_built_ti"]),
    ("lost: total", lambda x: sum(x["harv_lost"].values())),
    ("lost: spike", lambda x: x["harv_lost"]["spike"]), ("lost: turret", lambda x: x["harv_lost"]["turret"]),
    ("lost: builder attack", lambda x: x["harv_lost"]["builder"]), ("lost: mine", lambda x: x["harv_lost"]["mine"]),
    ("lost: other damage", lambda x: x["harv_lost"]["other"]),
    ("removed, no damage (self_removed)", lambda x: x["harv_lost"]["self_removed"])])

tab("3. Ti spent by category (MODEL floor(base x scale)); per side mean", [(c, (lambda c: lambda x: x["spent"][c])(c)) for c in CATS] + [
    ("spent total", lambda x: x["spent_total"]),
    ("collected (R-TIE-01 counter)", lambda x: x["collected"]),
    ("balance (decoded)", lambda x: x["balance"]),
    ("model balance - decoded (residual)", lambda x: x["model_balance"] - x["balance"])], fmt="%.1f")
print("\nresidual check (model balance - decoded balance), r150: share of sides with |residual| <= 5, <= 20, and the median / mean")
for g, rs in GROUPS:
    v = [r["R"]["150"]["model_balance"] - r["R"]["150"]["balance"] for r in rs]
    print("%s n=%d  |res|<=5: %.1f%%  <=20: %.1f%%  median %d  mean %.1f" % (
        g, len(v), 100 * sum(abs(a) <= 5 for a in v) / len(v), 100 * sum(abs(a) <= 20 for a in v) / len(v), S.median(v), S.mean(v)))

tab("4. Ti ore tiles (per side mean; a tile counted once: own harv / enemy harv / other building / free)", [
    ("Ti ore tiles on map", lambda x: x["ore"]["ti_ore"]), ("own harvester", lambda x: x["ore"]["own_harv"]),
    ("enemy harvester", lambda x: x["ore"]["enemy_harv"]), ("other building on ore", lambda x: x["ore"]["other_bld"]),
    ("free", lambda x: x["ore"]["free"]), ("free, in own territory", lambda x: x["ore"]["free_own_terr"]),
    ("free, tie", lambda x: x["ore"]["free_tie"]), ("free, in enemy territory", lambda x: x["ore"]["free_enemy_terr"]),
    ("free, reached by nobody", lambda x: x["ore"]["free_unreached"])])
print("\nsides with >=1 free ore tile in own territory: ")
for g, rs in GROUPS:
    for R in ("50", "100", "150"):
        v = [r["R"][R]["ore"]["free_own_terr"] for r in rs if R in r["R"]]
        print("  %s r%s: %.1f%% (n=%d)" % (g, R, 100 * sum(a >= 1 for a in v) / len(v), len(v)))

tab("5. builder action budget up to r (per side mean; one action or move per builder-round)", [
    ("builder-rounds", lambda x: x["builder_rounds"]), ("moves", lambda x: x["moves"]),
    ("builds: harvester", lambda x: x["builds"].get("harvester", 0)),
    ("builds: conveyor+splitter", lambda x: x["builds"].get("conveyor", 0) + x["builds"].get("splitter", 0)),
    ("builds: barrier", lambda x: x["builds"].get("barrier", 0)),
    ("builds: gunner+sentinel", lambda x: x["builds"].get("gunner", 0) + x["builds"].get("sentinel", 0)),
    ("builds: spike+launcher", lambda x: x["builds"].get("spike", 0) + x["builds"].get("launcher", 0)),
    ("builds: mine", lambda x: x["builds"].get("mine", 0)),
    ("attacks", lambda x: x["attacks"]), ("heals", lambda x: x["heals"]),
    ("idle/other (br - moves - builds - attacks - heals)", lambda x: x["builder_rounds"] - x["moves"] - sum(x["builds"].values()) - x["attacks"] - x["heals"])], fmt="%.1f")

# ---- decomposition (paired, group a, r150)
print("\n## count gap decomposition (paired: opp - us, same games, r150; MODEL where marked)")
R = "150"
P = [(u, oth(u)) for u in us]


def d(f):
    return S.mean([f(o["R"][R]) - f(u["R"][R]) for u, o in P])


def m(f, side):
    return S.mean([f((u if side == "us" else o)["R"][R]) for u, o in P])


G = d(lambda x: x["harv_alive"])
Gb = d(lambda x: x["harv_built"])
Gl = -d(lambda x: sum(x["harv_lost"].values()))
print("alive gap G (opp - us) = %.2f  [built gap %.2f + lost term %.2f (= us lost %.2f - opp lost %.2f)]" % (
    G, Gb, Gl, m(lambda x: sum(x["harv_lost"].values()), "us"), m(lambda x: sum(x["harv_lost"].values()), "opp")))
hs = d(lambda x: x["spent"]["harvester"])
tot_h = sum(u["R"][R]["spent"]["harvester"] + o["R"][R]["spent"]["harvester"] for u, o in P)
tot_b = sum(u["R"][R]["harv_built"] + o["R"][R]["harv_built"] for u, o in P)
cbar = tot_h / tot_b
print("pooled mean cost paid per harvester (model) cbar = %.2f Ti; us %.2f, opp %.2f" % (
    cbar, sum(u["R"][R]["spent"]["harvester"] for u, o in P) / sum(u["R"][R]["harv_built"] for u, o in P),
    sum(o["R"][R]["spent"]["harvester"] for u, o in P) / sum(o["R"][R]["harv_built"] for u, o in P)))
V = lambda x: 500 + 10 * (150 // 4) + x["collected"]  # noqa: E731
oth_cat = lambda x: sum(x["spent"][c] for c in CATS if c != "harvester")  # noqa: E731
terms = [("income V (500 + passive + collected) [circular: includes titanium the extra harvesters delivered]", d(V))]
for c, lab in (("builder", "builders"), ("conveyor", "conveyors+splitters"), ("barrier", "barriers"),
               ("mine", "mines")):
    terms.append(("spent on " + lab + " (negative of the opp-us difference)", -d((lambda c: lambda x: x["spent"][c])(c))))
terms.append(("spent on gunner+sentinel", -d(lambda x: x["spent"]["gunner"] + x["spent"]["sentinel"])))
terms.append(("spent on spike+launcher", -d(lambda x: x["spent"]["spike"] + x["spent"]["launcher"])))
terms.append(("spent on attack+heal", -d(lambda x: x["spent"]["attack"] + x["spent"]["heal"])))
terms.append(("unspent balance at r150 (negative of the difference)", -d(lambda x: x["balance"])))
terms.append(("model residual (decoded balance vs model)", d(lambda x: x["balance"] - x["model_balance"])))
print("\nTi-budget lens: harvester spend gap = %.1f Ti = sum of the terms below (identity up to the residual)" % hs)
print("| term (opp - us, Ti) | Ti | harvester-equivalents (Ti / cbar) |\n|---|---|---|")
acc = 0
for lab, v in terms:
    print("| %s | %.1f | %.2f |" % (lab, v, v / cbar))
    acc += v
print("| sum | %.1f | %.2f |" % (acc, acc / cbar))
print("check: harvester spend gap %.1f vs sum %.1f" % (hs, acc))
cost_eff = Gb - hs / cbar
print("cost-per-harvester effect (scale: same Ti buys fewer harvesters when the scale is higher): built gap %.2f - spend gap/cbar %.2f = %.2f" % (Gb, hs / cbar, cost_eff))

# builder-time lens
BRu, BRo = m(lambda x: x["builder_rounds"], "us"), m(lambda x: x["builder_rounds"], "opp")
rate = lambda x: x["builds"].get("harvester", 0) / x["builder_rounds"] if x["builder_rounds"] else 0  # noqa: E731
HBu, HBo = m(lambda x: x["builds"].get("harvester", 0), "us"), m(lambda x: x["builds"].get("harvester", 0), "opp")
ru, ro = HBu / BRu, HBo / BRo
rb = (HBu + HBo) / (BRu + BRo)
Bb = (BRu + BRo) / 2
print("\nbuilder-time lens (MODEL): harvester builds H = builder-rounds BR x rate. us: BR %.0f H %.2f rate %.4f; opp: BR %.0f H %.2f rate %.4f" % (BRu, HBu, ru, BRo, HBo, ro))
print("  fewer builder-rounds: (BR_opp - BR_us) x pooled rate = %.2f" % ((BRo - BRu) * rb))
print("  lower harvester-build rate per builder-round (time on other actions, moves, idle): mean BR x (rate_opp - rate_us) = %.2f" % (Bb * (ro - ru)))
print("  sum %.2f vs harvester builds gap %.2f (the difference is the interaction term)" % ((BRo - BRu) * rb + Bb * (ro - ru), HBo - HBu))
print("  of builds per builder-round: us %.3f opp %.3f; moves per builder-round us %.3f opp %.3f" % (
    m(lambda x: sum(x["builds"].values()) / max(1, x["builder_rounds"]), "us"), m(lambda x: sum(x["builds"].values()) / max(1, x["builder_rounds"]), "opp"),
    m(lambda x: x["moves"] / max(1, x["builder_rounds"]), "us"), m(lambda x: x["moves"] / max(1, x["builder_rounds"]), "opp")))
# ore lens
print("\nore lens: mean free Ti ore tiles in own territory at r150: us %.2f opp %.2f; sides with 0 free own-territory ore: us %.1f%% opp %.1f%%" % (
    m(lambda x: x["ore"]["free_own_terr"], "us"), m(lambda x: x["ore"]["free_own_terr"], "opp"),
    100 * S.mean([u["R"][R]["ore"]["free_own_terr"] == 0 for u, o in P]), 100 * S.mean([o["R"][R]["ore"]["free_own_terr"] == 0 for u, o in P])))
print("  harvesters of the OTHER side standing on Ti ore: us-side sees enemy_harv %.2f (that is opp's Ti-ore harvester count) ; opp-side sees %.2f" % (
    m(lambda x: x["ore"]["enemy_harv"], "us"), m(lambda x: x["ore"]["enemy_harv"], "opp")))
# Ti-stock constraint check
print("\nTi stock check: share of sides whose decoded balance at r150 >= 40 Ti (>= one harvester at scale ~2): us %.1f%% opp %.1f%%; at r100: us %.1f%% opp %.1f%%" % (
    100 * S.mean([u["R"][R]["balance"] >= 40 for u, o in P]), 100 * S.mean([o["R"][R]["balance"] >= 40 for u, o in P]),
    100 * S.mean([u["R"]["100"]["balance"] >= 40 for u, o in P if "100" in u["R"]]), 100 * S.mean([o["R"]["100"]["balance"] >= 40 for u, o in P if "100" in o["R"]])))

# ---- alive-lens decomposition: alive = built - enemy-caused losses - self-removed (own destroy / no damage)
print("\n## alive-lens decomposition (paired opp - us, r150): alive = built - enemy_caused_loss - self_removed")
enemy = lambda x: sum(v for k, v in x["harv_lost"].items() if k != "self_removed")  # noqa: E731
selfr = lambda x: x["harv_lost"]["self_removed"]  # noqa: E731
rows_ = [("alive gap G", d(lambda x: x["harv_alive"])),
         ("+ built gap (opp built more, includes rebuilds)", d(lambda x: x["harv_built"])),
         ("- enemy-caused loss gap (us lose more): -(opp - us)", -d(enemy)),
         ("   of which spike", -d(lambda x: x["harv_lost"]["spike"])),
         ("   of which turret", -d(lambda x: x["harv_lost"]["turret"])),
         ("   of which builder attack", -d(lambda x: x["harv_lost"]["builder"])),
         ("- self-removed gap (opp removes its own): -(opp - us)", -d(selfr))]
for lab, v in rows_:
    print("| %s | %.2f |" % (lab, v))
print("check: built gap %.2f - (opp-us enemy loss) %.2f - (opp-us self-removed) %.2f = %.2f" % (
    d(lambda x: x["harv_built"]), d(enemy), d(selfr), d(lambda x: x["harv_built"]) - d(enemy) - d(selfr)))
print("net-new built (built - self_removed): us %.2f opp %.2f gap %.2f" % (
    m(lambda x: x["harv_built"] - selfr(x), "us"), m(lambda x: x["harv_built"] - selfr(x), "opp"), d(lambda x: x["harv_built"] - selfr(x))))
print("distinct harvester tiles ever built by r150: us %.2f opp %.2f gap %.2f (Ti ore tiles: us %.2f opp %.2f)" % (
    m(lambda x: x["harv_distinct_tiles"], "us"), m(lambda x: x["harv_distinct_tiles"], "opp"), d(lambda x: x["harv_distinct_tiles"]),
    m(lambda x: x["harv_distinct_ti_tiles"], "us"), m(lambda x: x["harv_distinct_ti_tiles"], "opp")))
print("rebuilds on a tile that held our own harvester before: us %.2f opp %.2f; self_removed harvesters %.2f / %.2f of which the tile gets a same-side harvester within 5 rounds: %.2f / %.2f" % (
    m(lambda x: x["harv_rebuilds"], "us"), m(lambda x: x["harv_rebuilds"], "opp"), m(selfr, "us"), m(selfr, "opp"),
    m(lambda x: x["harv_selfrem_rebuilt5"], "us"), m(lambda x: x["harv_selfrem_rebuilt5"], "opp")))
print("our sides with >=1 / >=2 / >=3 harvesters killed by enemy spike by r150: %.1f%% / %.1f%% / %.1f%%; opp sides >=1: %.1f%%" % (
    100 * S.mean([u["R"][R]["harv_lost"]["spike"] >= 1 for u, o in P]), 100 * S.mean([u["R"][R]["harv_lost"]["spike"] >= 2 for u, o in P]),
    100 * S.mean([u["R"][R]["harv_lost"]["spike"] >= 3 for u, o in P]), 100 * S.mean([o["R"][R]["harv_lost"]["spike"] >= 1 for u, o in P])))
print("share of G explained by enemy-caused loss gap: %.0f%%; by built gap net of self-removal: %.0f%%" % (
    100 * -d(enemy) / G, 100 * d(lambda x: x["harv_built"] - selfr(x)) / G))
# counterfactual (MODEL): add back our enemy-caused harvester losses -> our alive
print("MODEL counterfactual: our alive + our enemy-caused losses = %.2f (opp alive %.2f): add-back leaves %.2f of the gap" % (
    m(lambda x: x["harv_alive"] + enemy(x), "us"), m(lambda x: x["harv_alive"], "opp"), G - (m(enemy, "us") - m(enemy, "opp"))))
# per map and per version band of the alive gap and the enemy-caused loss gap
print("\n| split | n games | alive us | alive opp | G | enemy-caused loss us | opp | built net of self-removal us | opp |\n|---|---|---|---|---|---|---|---|---|")
def line(lab, PP):
    if not PP:
        return
    f = lambda g, side: S.mean([g((u if side == 0 else o)["R"][R]) for u, o in PP])  # noqa: E731
    al = lambda x: x["harv_alive"]  # noqa: E731
    nb = lambda x: x["harv_built"] - selfr(x)  # noqa: E731
    print("| %s | %d | %.2f | %.2f | %.2f | %.2f | %.2f | %.2f | %.2f |" % (lab, len(PP), f(al, 0), f(al, 1), f(al, 1) - f(al, 0), f(enemy, 0), f(enemy, 1), f(nb, 0), f(nb, 1)))
line("all", P)
for lo, hi in ((0, 14), (15, 19), (20, 99)):
    line("our version %d-%d" % (lo, hi), [(u, o) for u, o in P if lo <= u["version"] <= hi])
for mp in sorted(set(u["map"] for u, o in P)):
    line("map " + mp, [(u, o) for u, o in P if u["map"] == mp])
for lab, flt in (("we won", lambda u: u["won"]), ("we lost", lambda u: not u["won"])):
    line(lab, [(u, o) for u, o in P if flt(u)])
# group b reference: winner vs loser sides
Bw = [(r, oth(r)) for r in B if r["won"]]
print("\ngroup b reference (winner side vs loser side of the same game, r150):")
f = lambda g, side: S.mean([g((w if side == 0 else l)["R"][R]) for w, l in Bw])  # noqa: E731
for lab, g in (("alive", lambda x: x["harv_alive"]), ("built", lambda x: x["harv_built"]), ("enemy-caused loss", enemy), ("self-removed", selfr),
               ("builders alive", lambda x: x["builders_alive"]), ("Ti spent total", lambda x: x["spent_total"])):
    print("  %-20s winner %.2f loser %.2f" % (lab, f(g, 0), f(g, 1)))

# ---- final table: count gap decomposition at r50/r100/r150 (paired, opp - us)
print("\n## FINAL count gap decomposition (opp - us, paired, per side mean; harvesters)")
print("| r | alive gap G | enemy-caused loss of ours (spike+turret+builder) | net-new built gap (built - self_removed) | of it: builder-rounds gap x rate (MODEL) | of it: net harvester-build rate gap x builder-rounds (MODEL) | sum of last 3 cols minus G |")
print("|---|---|---|---|---|---|---|")
for RR in ("50", "100", "150"):
    PP = [(u, o) for u, o in P if RR in u["R"] and RR in o["R"]]
    dd = lambda g: S.mean([g(o["R"][RR]) - g(u["R"][RR]) for u, o in PP])  # noqa: E731
    mm = lambda g, k: S.mean([g((u if k == 0 else o)["R"][RR]) for u, o in PP])  # noqa: E731
    Gx = dd(lambda x: x["harv_alive"])
    en = -dd(enemy)
    nn = dd(lambda x: x["harv_built"] - selfr(x))
    BRu_, BRo_ = mm(lambda x: x["builder_rounds"], 0), mm(lambda x: x["builder_rounds"], 1)
    Hu_, Ho_ = mm(lambda x: x["harv_built"] - selfr(x), 0), mm(lambda x: x["harv_built"] - selfr(x), 1)
    ru_, ro_ = Hu_ / BRu_, Ho_ / BRo_
    t_b = (BRo_ - BRu_) * (ru_ + ro_) / 2
    t_r = (BRo_ + BRu_) / 2 * (ro_ - ru_)
    print("| %s | %.2f | %.2f | %.2f | %.2f | %.2f | %.2f |" % (RR, Gx, en, nn, t_b, t_r, en + t_b + t_r - Gx))
    print("|   (rates per builder-round: us %.4f opp %.4f; builder-rounds us %.0f opp %.0f; balance us %.0f opp %.0f; free own-territory ore us %.2f opp %.2f) | | | | | | |" % (
        ru_, ro_, BRu_, BRo_, mm(lambda x: x["balance"], 0), mm(lambda x: x["balance"], 1),
        mm(lambda x: x["ore"]["free_own_terr"], 0), mm(lambda x: x["ore"]["free_own_terr"], 1)))
