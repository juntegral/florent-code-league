"""C1' review fixes (docs/selection-argument-12.md 16, before any result): design checks of the fixed rules on v28 (not
evidence; the v28 verdict stands). Reads cut.json (this folder), experiments/2026-11-27-c1p-count/fidfix.json (local F1 +
F2 with E3 at the scene) and experiments/2026-11-27-arg12-material/cf28.json (scene (i), (ii)). No replay is decoded.

  M (16.1, the minimum window after the first spike): 9 + ceil((V_b + V_s1 - V_h) / 2.5)
     9   = the kill window b1 .. b1 + 9 (spike 12 dmg / 4 rounds, harvester HP 30: third shot at b1 + 8, docs/florent-docs.md)
     V_b = the raider's builder value (S model: select.json spawn value), V_s1 = the first spike's DL value,
     V_h = floor(20 x opponent scale at b1 - 1 / 100) (one killed harvester), 2.5 = one Ti harvester's flow per round
     (R-HAR-02): the rounds one killed harvester's lost flow needs to repay the builder and the first spike.
  measurable (ledger) : cut - b1 >= M.   unmeasurable for the 1/3 rule: scene out of local fidelity (F1 / F2 + E3) or
     ledger window too short. Denominator: the scenes (first raid spike <= r150 with a react pair, fidfix.json: 48).
  L (cut at cut - 1; R0 = the v28 arm as it was, S = the spawned-raider model, us = 0):
     2.5 x (us + op over [r_name, cut - 1]) + K value (kills dead by cut - 1) - spike values (b <= min(150, cut - 1))
     - spike tax (base x 10/100 per later build while the spike lives, up to close)  [- V_b - builder tax to gone (S)]
Usage: python3 -I experiments/2026-11-27-c1p-fix/cut_sum.py > experiments/2026-11-27-c1p-fix/cut_sum_log.txt"""
import collections, json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CNT = os.path.join(ROOT, "experiments", "2026-11-27-c1p-count")
MAT = os.path.join(ROOT, "experiments", "2026-11-27-arg12-material")
ALL = json.load(open(os.path.join(HERE, "cut.json")))
X = {x["gid"]: x for x in ALL if x["part"] == "C1"}
X2 = {x["gid"]: x for x in ALL if x["part"] == "C2"}
FF2 = {x["gid"]: x for x in json.load(open(os.path.join(CNT, "fidfix.json"))) if x["part"] == "C2"}
FF = {x["gid"]: x for x in json.load(open(os.path.join(CNT, "fidfix.json"))) if x["part"] == "C1"}
CF = {r["gid"]: r for r in json.load(open(os.path.join(MAT, "cf28.json"))) if r["part"] == "C1"}


def med(v):
    v = sorted(v)
    n = len(v)
    return None if not n else (v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2.0)


def M(x):
    vb = x["s_value"] or 0
    vs = x["spikes"][0]["value"] if x["spikes"] else 0
    vh = 20 * x["opp_scale_b1"] // 100
    return 9 + max(0, math.ceil((vb + vs - vh) / 2.5))


def local_cut(x):
    """16.1 (iii) local form: the first drift line of a unit standing (counterfactual, that round or the one before) within
    Chebyshev 2 of a part spike placed by then, of a K building the part killed, or of a harvester in the local cut-flow."""
    objs = lambda r: [tuple(y["tile"]) for y in x["spikes"] if y["b"] <= r] + [tuple(v[1]) for v in x["kill"].values()] + \
        [tuple(int(c) for c in k.split(",")) for k in x["cutpairs"]]
    for l in x["lines"]:
        if l[2] == "drift" and l[4] is not None and any(max(abs(l[4][0] - a), abs(l[4][1] - b)) <= 2 for (a, b) in objs(l[0])):
            return l[0]
    return x["close"] + 1


def local_L(x, cut, model):
    hi = cut - 1
    sp = [y for y in x["spikes"] if y["b"] <= min(150, hi)]
    kval = sum(v[3] for v in x["kill"].values() if v[2] <= hi and v[4] <= min(150, hi))
    flow = 2.5 * sum(1 for v in x["cutpairs"].values() for r in v if r <= hi)
    cost = sum(y["value"] + y["tax"] for y in sp)
    if model == "S":
        cost += (x["s_value"] or 0) + x["s_tax"]
    return kval + flow - cost


def cut_of(x, mode):
    """mode: 'rule' (16.1: first drift line in [r_name, close]); 'from_b1' (description: drift lines before b1 - 1 ignored,
    the v28-only part of the drift when the counterfactual raider works at home); 'with_arm' (also the arm's first PUPPET line)."""
    dr = [l[0] for l in x["lines"] if l[2] == "drift"]
    if mode == "from_b1":
        dr = [r for r in dr if r >= x["b1"] - 1]
    c = min(dr + [x["close"] + 1])
    if mode == "local":
        return local_cut(x)
    if mode == "with_arm":
        c = min(c, x["arm_first"])
    return c


def ledger(x, cut, model):
    s = x["series"]
    hi = cut - 1
    us = sum(s[str(r)][0] - s[str(r)][2] for r in range(x["r0"], hi + 1) if str(r) in s)
    op = sum(s[str(r)][3] - s[str(r)][1] for r in range(x["r0"], hi + 1) if str(r) in s)
    sp = [y for y in x["spikes"] if y["b"] <= min(150, hi)]
    kval = sum(v[3] for v in x["kill"].values() if v[2] <= hi and v[4] <= min(150, hi))
    cost = sum(y["value"] + y["tax"] for y in sp)
    if model == "S":
        us = 0
        cost += (x["s_value"] or 0) + x["s_tax"]
    return 2.5 * (us + op) + kval - cost, us, op, kval, cost


print("$ python3 -I experiments/2026-11-27-c1p-fix/cut_sum.py")
scenes = [g for g in FF if g in X and X[g]["b1"] is not None]
print("scenes (fidfix C1 with a raid spike <= r150 in cut.json):", len(scenes), "of fidfix", len(FF))
ms = [M(X[g]) for g in scenes]
print("M per raid: median %s, min %s, max %s" % (med(ms), min(ms), max(ms)))
cls = collections.Counter()
first = collections.Counter()
for g in scenes:
    for l in X[g]["lines"]:
        cls[l[2]] += 1
    dr = [l for l in X[g]["lines"] if l[2] == "drift"]
    if dr:
        first[(dr[0][1], dr[0][3], "pre-b1" if dr[0][0] < X[g]["b1"] - 1 else "post")] += 1
print("counterfactual PUPPET lines in [r_name, close] by class:", dict(cls))
print("first drift line (kind, action, before / after b1 - 1):", dict(first.most_common()))
for mode in ("rule", "from_b1", "with_arm"):
    gap = [cut_of(X[g], mode) - X[g]["b1"] for g in scenes]
    short = [g for g in scenes if cut_of(X[g], mode) - X[g]["b1"] < M(X[g])]
    outloc = [g for g in scenes if not FF[g]["ok_new"]]
    un = set(short) | set(outloc)
    print("[%s] cut - b1: median %s, q25 %s, q75 %s | cut <= b1: %d | window < M: %d | out of local fidelity: %d | unmeasurable %d / %d = %.3f" % (
        mode, med(gap), sorted(gap)[len(gap) // 4], sorted(gap)[3 * len(gap) // 4], sum(1 for v in gap if v <= 0),
        len(short), len(outloc), len(un), len(scenes), len(un) / len(scenes)))
    for model in ("R0", "S"):
        hits = [g for g in scenes if g not in un and CF[g].get("scene") and CF[g]["scene"]["i"] and CF[g]["scene"]["ii"]]
        L = [ledger(X[g], cut_of(X[g], mode), model) for g in hits]
        miss = sum(1 for v in L if v[0] < 0)
        print("   %s: counted hits measurable %d | cost miss %d / %d%s | L median %s | us med %s op med %s K med %s cost med %s" % (
            model, len(hits), miss, len(hits), (" = %.2f" % (miss / len(hits))) if hits else "", med([v[0] for v in L]),
            med([v[1] for v in L]), med([v[2] for v in L]), med([v[3] for v in L]), med([v[4] for v in L])))
print()
print("local form (16.1 (iii)): local cut, local cut-flow + K value (no us side); cost miss among measurable counted hits")
un = set(g for g in scenes if not FF[g]["ok_new"] or local_cut(X[g]) - X[g]["b1"] < M(X[g]))
hits = [g for g in scenes if g not in un and CF[g].get("scene") and CF[g]["scene"]["i"] and CF[g]["scene"]["ii"]]
for model in ("R0", "S"):
    v = [local_L(X[g], local_cut(X[g]), model) for g in hits]
    print("   %s: unmeasurable %d / %d | hits %d (opponents %d) | cost miss %d | L median %s" % (model, len(un), len(scenes), len(hits),
          len(set(X[g]["team"] for g in hits)), sum(1 for a in v if a < 0), med(v)))
v = [local_L(X[g], X[g]["close"] + 1, "S") for g in hits]
print("   S without the local cut (the same hits): cost miss %d | L median %s" % (sum(1 for a in v if a < 0), med(v)))
print()
print("C2 pairs (nothing detached; the proxy of how fast a same-puppet counterfactual leaves the record when the part only adds")
print("spikes): first pass spike <= r150")
sc2 = [g for g in X2 if X2[g]["b1"] is not None]
for mode in ("rule", "local"):
    gap = [cut_of(X2[g], mode) - X2[g]["b1"] for g in sc2]
    print("   [%s] scenes %d | cut - b1 median %s q25 %s q75 %s | cut - b1 < 30: %d | no drift line in [r_part, close]: %d" % (
        mode, len(sc2), med(gap), sorted(gap)[len(gap) // 4], sorted(gap)[3 * len(gap) // 4], sum(1 for v in gap if v < 30),
        sum(1 for g in sc2 if cut_of(X2[g], mode) > X2[g]["close"])))
# the C2 proxy of the new arm's 1/3 rule: M of the same game's C1 raid (S model) where there is one, else the C1 median
mmed = med(ms)
for mode in ("rule", "local"):
    un2 = [g for g in sc2 if (g in FF2 and not FF2[g]["ok_new"]) or
           cut_of(X2[g], mode) - X2[g]["b1"] < (M(X[g]) if g in X and X[g]["b1"] is not None else mmed)]
    print("   [%s] C2 proxy of the 1/3 rule (window < M of the same game, or out of local fidelity): %d / %d = %.3f" % (
        mode, len(un2), len(sc2), len(un2) / len(sc2)))
print("sensitivity (description, not the rule): M = 9 (the kill window only), rule cut")
for name, xs, ff in (("C1", [X[g] for g in scenes], FF), ("C2", [X2[g] for g in sc2], FF2)):
    un9 = [x for x in xs if (x["gid"] in ff and not ff[x["gid"]]["ok_new"]) or cut_of(x, "rule") - x["b1"] < 9]
    print("   %s: unmeasurable %d / %d = %.3f" % (name, len(un9), len(xs), len(un9) / len(xs)))
print()
print("old window (no cut, close) for comparison, the same hits as 15.3 with E3:")
hits0 = [g for g in scenes if FF[g]["ok_new"] and CF[g].get("scene") and CF[g]["scene"]["i"] and CF[g]["scene"]["ii"]]
for model in ("R0", "S"):
    L = [ledger(X[g], X[g]["close"] + 1, model) for g in hits0]
    print("   %s: hits %d | cost miss %d | L median %s" % (model, len(hits0), sum(1 for v in L if v[0] < 0), med([v[0] for v in L])))
print()
print("scale terms (S model): builder tax to gone median %s sum %.0f | to close median %s | spike tax to close median %s | spike tax after close (not counted) sum %.0f" % (
    med([X[g]["s_tax"] for g in hits0]), sum(X[g]["s_tax"] for g in hits0), med([X[g]["s_tax_close"] for g in hits0]),
    med([sum(y["tax"] for y in X[g]["spikes"] if y["b"] <= 150) for g in hits0]),
    sum(y["tax_after_close"] for g in hits0 for y in X[g]["spikes"] if y["b"] <= 150)))
print("gone_S - r_name: median %s | gone at 190 (close): %d / %d" % (
    med([X[g]["gone_S"] - X[g]["r0"] for g in hits0]), sum(1 for g in hits0 if X[g]["gone_S"] >= X[g]["close"]), len(hits0)))
print()
print("opponent heals on tiles the part's spikes hit (arm, [b1, close]; reaction, not drift): per opponent (raids, heals)")
h = collections.defaultdict(lambda: [0, 0])
for g in scenes:
    h[X[g]["team"]][0] += 1
    h[X[g]["team"]][1] += len(X[g]["heals"])
print("  ", {k: tuple(v) for k, v in sorted(h.items())})
print()
print("per scene: team map r0 b1 cut(rule) cut(from_b1) M | local ok | first drift line")
for g in scenes:
    x = X[g]
    dr = [l for l in x["lines"] if l[2] == "drift"]
    print("  ", x["team"][:10], x["map"], x["r0"], x["b1"], cut_of(x, "rule"), cut_of(x, "from_b1"), M(x), "|", FF[g]["ok_new"], "|", dr[0] if dr else None)
