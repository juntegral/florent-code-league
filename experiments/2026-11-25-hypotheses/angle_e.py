"""Angle E (시간): when in the game it is decided. ops/features (wins and losses) and ops/loss_tags.jsonl, v12 window.
Usage: python3 -I experiments/2026-11-25-hypotheses/angle_e.py"""
import collections
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import our_games, losses, pct, median, curve_at, header, TOP5  # noqa: E402

header(sys.argv)
G, _ = our_games()
L, _ = losses()

# E1 does the titanium lead at r50 / r100 / r200 predict the winner?
print("== E1 our wins by our/their titanium collected at a checkpoint")
for R in (50, 100, 200):
    bk = collections.defaultdict(lambda: [0, 0])
    for g in G:
        a, b = curve_at(g["us"]["collected_curve"], R), curve_at(g["them"]["collected_curve"], R)
        if a is None or b is None:
            continue
        x = (a + 1.0) / (b + 1.0)
        k = "<0.5" if x < 0.5 else "0.5-1" if x < 1 else "1-2" if x < 2 else ">=2"
        bk[k][0] += g["won"]
        bk[k][1] += 1
    print("r%d" % R, {k: pct(*v) for k, v in sorted(bk.items())})

# E2 in our titanium losses, when did we first fall below half of their collected titanium?
print("\n== E2 titanium losses: first checkpoint where ours < 0.5 x theirs (theirs >= 100)")
tl = [g for g in G if not g["won"] and g["wc"] == "titanium_collected"]
fr = collections.Counter()
for g in tl:
    hit = None
    for r, b in g["them"]["collected_curve"]:
        a = curve_at(g["us"]["collected_curve"], r)
        if b >= 100 and a is not None and a < 0.5 * b:
            hit = r
            break
    fr["never" if hit is None else "<=100" if hit <= 100 else "101-250" if hit <= 250 else "251-500" if hit <= 500 else ">500"] += 1
print("titanium losses", len(tl), dict(fr))

# E3 the core clock: first hit -> first heal -> end, in core_destroyed losses
print("\n== E3 core_destroyed losses: first hit, first core heal, end")
cd = [r for r in L if r.get("win_condition") == "core_destroyed" and r["metrics"]["sides"]["us"].get("core_first_hit")]
hd, nh, cnt = [], 0, []
for r in cd:
    h = r["metrics"]["sides"]["us"]["core_first_hit"]["round"]
    ch = r["metrics"].get("core_heals") or {}
    if ch.get("first") is None:
        nh += 1
    else:
        hd.append(ch["first"] - h)
    cnt.append(ch.get("count", 0))
print("games", len(cd), "no core heal at all:", nh, "| first heal - first hit: median", median(hd), "sorted", sorted(hd)[:12], "...",
      "| heals per game median", median(cnt))

# E4 the two clocks: round of our core kills in wins against their core kills of ours in losses
print("\n== E4 the two clocks")
wk = [g["rounds"] for g in G if g["won"] and g["wc"] == "core_destroyed"]
lk = [g["rounds"] for g in G if not g["won"] and g["wc"] == "core_destroyed"]
print("our core_destroyed wins", len(wk), "median end round", median(wk), "| their core_destroyed wins", len(lk), "median end round", median(lk))
for name, S in (("vs top5", [g for g in G if g["opp"] in TOP5]), ("vs others", [g for g in G if g["opp"] not in TOP5])):
    a = [g["rounds"] for g in S if g["won"] and g["wc"] == "core_destroyed"]
    b = [g["rounds"] for g in S if not g["won"] and g["wc"] == "core_destroyed"]
    print(name, "our kills", len(a), "median", median(a), "| their kills", len(b), "median", median(b))
hits_first = 0
both = 0
for r in cd:
    st = r["metrics"].get("strike") or {}
    h = r["metrics"]["sides"]["us"]["core_first_hit"]["round"]
    both += 1
    if st.get("go") is None or h < st["go"]:
        hits_first += 1
print("core_destroyed losses where their first core hit came before our strike left (or it never left):", pct(hits_first, both))

# E5 the opening window: their first spike against our first harvester
print("\n== E5 their first spike round against our first harvester round")
sp = [g for g in G if g["them"].get("first_turret_kind") == "spike" and g["them"].get("first_turret_round") is not None]
gap = [g["them"]["first_turret_round"] - (g["us"].get("first_harvester_round") or 0) for g in sp]
print("games with an enemy spike as first turret", len(sp), "gap (their spike - our first harvester) median", median(gap),
      "| spike by r30:", pct(sum(1 for g in sp if g["them"]["first_turret_round"] <= 30), len(sp)))
for lo, hi in ((0, 30), (31, 60), (61, 1000)):
    S = [g for g in sp if lo <= g["them"]["first_turret_round"] <= hi]
    print("  their first spike r%d-%d: games %d, our wins %s" % (lo, hi, len(S), pct(sum(g["won"] for g in S), len(S))))
