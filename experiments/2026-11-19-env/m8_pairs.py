"""M8: from the measured noise to the number of pairs and the compute time. Pure arithmetic on
the outputs of M1-M3, M7 and M10 (no matches are run).

A pair = the same map and seed played twice with the sides swapped. Pair score of the candidate
= (its wins in the two games) - 1, in {-1, 0, +1}.
Run: python3 experiments/2026-11-19-env/m8_pairs.py > experiments/2026-11-19-env/m8_pairs.txt
"""
import json
import math
import os
import re
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
nd = NormalDist()


def rows(fname):
    cur, out = None, []
    for ln in open(os.path.join(HERE, fname)).read().splitlines():
        if ln.startswith("$ "):
            m = re.search(r"run (\S+) (\S+) maps/dev/(\w+)\.map26 --seed (\d+) --tle (\d+)", ln)
            cur = m.groups() if m else None
        elif ln.startswith("{") and cur:
            out.append((cur, json.loads(ln.split("   #")[0]), ln))
    return out


def fisher_two_sided(a, b, c, d):
    """Exact two-sided p for the 2x2 table [[a, b], [c, d]] (sum of tables no more likely)."""
    n1, n2, k = a + b, c + d, a + c
    tot = math.comb(n1 + n2, k)
    p0 = math.comb(n1, a) * math.comb(n2, c) / tot
    p = 0.0
    for x in range(max(0, k - n2), min(n1, k) + 1):
        px = math.comb(n1, x) * math.comb(n2, k - x) / tot
        if px <= p0 * (1 + 1e-9):
            p += px
    return p


def wilson_lo(k, n, z=1.645):
    p = k / n
    d = 1 + z * z / n
    return ((p + z * z / (2 * n)) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d


print("# M8 pairs and compute time (arithmetic on the outputs of m1, m2, m3, m7, m9, m10)")
print("## 1. side bias of starter-vs-starter, all games recorded today")
allg = []
for f in ("m1_walltime.txt", "m2_determinism.txt", "m3_side_bias.txt"):
    for (a, b, mp, seed, tle), d, _ in rows(f):
        if a == "starter" and b == "starter":
            allg.append((f, mp, int(seed), d["winner"]))
n = len(allg)
aw = sum(1 for g in allg if g[3] == "A")
print(f"all starter-vs-starter games: n={n} A_wins={aw} rate={aw / n:.3f}")
for mp in ("dev_open12", "dev_walls16", "dev_big20"):
    g = [x for x in allg if x[1] == mp]
    print(f"  {mp}: n={len(g)} A_wins={sum(1 for x in g if x[3] == 'A')} rate={sum(1 for x in g if x[3] == 'A') / len(g):.3f}")
s1 = [x for x in allg if x[2] == 1]
so = [x for x in allg if x[2] != 1]
a1, ao = sum(1 for x in s1 if x[3] == "A"), sum(1 for x in so if x[3] == "A")
print(f"  --seed 1: {a1}/{len(s1)} = {a1 / len(s1):.3f}   other seeds: {ao}/{len(so)} = {ao / len(so):.3f}   "
      f"Fisher exact two-sided p = {fisher_two_sided(a1, len(s1) - a1, ao, len(so) - ao):.4f} (one unplanned comparison; not a confirmed effect)")
pA = aw / n
m3 = json.load(open(os.path.join(HERE, "m3_side_bias.json")))
pA3 = m3["maps"]["ALL"]["A_rate"]
print(f"  M3 alone (planned measurement): A_rate={pA3:.3f} wilson95={[round(x, 3) for x in m3['maps']['ALL']['wilson95']]}")

print("## 1b. how starter-vs-starter games end (all such games in m1, m2, m3, m9, m10)")
cond, ng_, coll = {}, 0, []
for f in ("m1_walltime.txt", "m2_determinism.txt", "m3_side_bias.txt", "m9_new_maps.txt", "m10_side_bias_gen.txt"):
    for (a_, b_, mp, seed, tle), d, _ in rows(f):
        if a_ == "starter" and b_ == "starter":
            ng_ += 1
            cond[d["win_condition"]] = cond.get(d["win_condition"], 0) + 1
            coll += [d["a_titanium_collected"], d["b_titanium_collected"]]
coll.sort()
print(f"  games={ng_} win_conditions={json.dumps(cond, sort_keys=True)}")
print(f"  titanium collected per side: n={len(coll)} mean={sum(coll) / len(coll):.0f} median={coll[len(coll) // 2]} "
      f"p90={coll[int(len(coll) * 0.9)]} max={coll[-1]} zero={sum(1 for c in coll if c == 0)}")
print("## 2. noise of one pair when the two bots are equal (independent games)")
print("  Var(pair score) = 2 * pA * (1 - pA), pA = P(the A side wins) on that map")
for label, p in (("no side bias", 0.5), (f"3 first maps, all games pA={pA:.3f}", pA), (f"3 first maps, M3 pA={pA3:.3f}", pA3)):
    var = 2 * p * (1 - p)
    print(f"  {label:34s} var={var:.3f} sd={math.sqrt(var):.3f}")
m10 = json.load(open(os.path.join(HERE, "m10_side_bias_gen.json")))
hist = {int(k): v for k, v in m10["hist_A_wins_per_map"].items()}
nmap = sum(hist.values())
ng = 4
# per map, k A-wins out of ng games: k*(ng-k)/(ng*(ng-1)) is an unbiased estimate of p*(1-p)
var10 = sum(v * 2 * k * (ng - k) / (ng * (ng - 1)) for k, v in hist.items()) / nmap
print(f"  26 generated maps (M10): overall A_rate={m10['ALL']['A_rate']:.3f} wilson95={[round(x, 3) for x in m10['ALL']['wilson95']]}")
print(f"    maps by A wins out of 4: {dict(sorted(hist.items()))}; a fair coin would give 0/4 or 4/4 on {nmap * 2 / 16:.2f} maps, observed {hist.get(0, 0) + hist.get(4, 0)}")
print(f"    -> the side bias is per map (direction differs by map). mean over maps of 2*p*(1-p) (unbiased per-map estimate) = {var10:.3f}, sd={math.sqrt(var10):.3f}")
print("  bounds: a pair score lies in {-1,0,+1}, so sd <= 1.000 (reached if one bot wins both games on some maps and loses both on others)")
sd_meas = math.sqrt(var10)

print("## 3. pairs needed (one-sided alpha 0.05, power 0.80) to detect a candidate whose win rate,")
print("   averaged over the two sides, is 0.5 + delta. mean pair score = 2*delta; n = ((z_a + z_b) * sd / (2*delta))^2")
za, zb = nd.inv_cdf(0.95), nd.inv_cdf(0.80)
print(f"   z_a={za:.3f} z_b={zb:.3f}")
print(f"   delta   win_rate   pairs(sd={sd_meas:.2f} measured)   pairs(sd=0.707 planning value)   pairs(sd=1.0 worst case)")
need = {}
for delta in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40):
    n_m = math.ceil(((za + zb) * sd_meas / (2 * delta)) ** 2)
    n0 = math.ceil(((za + zb) * math.sqrt(0.5) / (2 * delta)) ** 2)
    n1 = math.ceil(((za + zb) * 1.0 / (2 * delta)) ** 2)
    need[delta] = n0
    print(f"   {delta:5.2f}   {0.5 + delta:8.2f}   {n_m:22d}   {n0:30d}   {n1:24d}")
print("   (normal approximation)")
print("   smallest delta detectable with the harness default sizes (same alpha and power, sd=0.707):")
for name, n_ in (("screen", 16), ("target", 32), ("confirm", 64)):
    d_ = (za + zb) * math.sqrt(0.5) / (2 * math.sqrt(n_))
    print(f"   {name:8s} n={n_:3d} pairs: delta={d_:.3f} (win rate {0.5 + d_:.3f})")

print("## 4. first gate: 'surely beats the starter' as a lower bound on the win rate")
print("   one-sided 95% Wilson lower bound for k wins in n games")
for n_, losses in ((24, 0), (48, 0), (48, 1), (48, 2), (60, 0), (60, 1), (60, 2), (60, 3), (96, 0), (96, 2), (96, 4), (144, 5)):
    print(f"   n={n_:3d} losses={losses}: win_rate={(n_ - losses) / n_:.3f} lower_bound={wilson_lo(n_ - losses, n_):.3f}")

print("## 5. compute time on this machine (4 cores): wall seconds per game in each batch run at 4 processes")
print("   (starter or starter-behaviour bots, --tle 10 except the tle-0 cells of M2)")


def batch_walls(fname, only_procs4_section=False):
    w, on = [], not only_procs4_section
    for ln in open(os.path.join(HERE, fname)).read().splitlines():
        if ln.startswith("## "):
            on = (ln.split()[1] == "4") if only_procs4_section else on
        m = re.search(r"# wall ([\d.]+) s", ln)
        if m and on:
            w.append(float(m.group(1)))
    return w


thr = {}
for label, fname, sect in (("M1 (4-process half)", "m1_walltime.txt", True), ("M2", "m2_determinism.txt", False),
                           ("M3", "m3_side_bias.txt", False), ("M7", "m7_seed_effect.txt", False),
                           ("M10 (26 maps)", "m10_side_bias_gen.txt", False)):
    w = batch_walls(fname, sect)
    mean = sum(w) / len(w)
    thr[label] = 4 / mean * 60
    print(f"   {label:20s} games={len(w):3d} mean wall {mean:5.2f} s  max {max(w):5.2f} s -> {thr[label]:.1f} games/minute at 4 processes")
w1 = [x for x in batch_walls("m1_walltime.txt") if True]
lo, hi = min(thr.values()), max(thr.values())
print(f"   range over batches: {lo:.1f} to {hi:.1f} games/minute (the machine is a shared VM; plan with the low end)")
print("   time for a comparison of one candidate against the current bot (low end .. high end):")
for delta in (0.10, 0.15, 0.25):
    g = 2 * need[delta]
    print(f"   delta={delta:.2f}: {need[delta]} pairs = {g} games = {g / hi:.1f} .. {g / lo:.1f} minutes")
print("   a bot that uses more CPU per turn or more units will be slower than the starter; re-measure with the real bot")
print("## 6. budget of one race with the harness default sizes (harness/core/race.py RaceConfig: n_screen=16, n_target=32, n_confirm=64)")
for ncand in (2, 3):
    pairs = 16 * ncand + 32 * min(ncand, 3) + 64
    g = 2 * pairs
    print(f"   {ncand} candidates: screen {16 * ncand} + target {32 * min(ncand, 3)} + confirm 64 = {pairs} pairs = {g} games "
          f"= {g / hi:.1f} .. {g / lo:.1f} minutes")
print(f"   gate against the starter: 60 games = {60 / hi:.1f} .. {60 / lo:.1f} minutes")
print(f"   scoring against fixed opponents, 4 pairings x 30 pairs: 240 games = {240 / hi:.1f} .. {240 / lo:.1f} minutes")
print(f"   a confirmation sized for win rate 0.55 ({need[0.05]} pairs): {2 * need[0.05]} games = {2 * need[0.05] / hi:.1f} .. {2 * need[0.05] / lo:.1f} minutes")
print("   maps per phase in map_split.json: 10 / 10 / 9 -> 16, 32 and 64 pairs reuse each map about 2, 3 and 6 times with other seeds")

json.dump({"pA_all": pA, "n_all": n, "pA_m3": pA3, "pair_sd_m10": sd_meas, "pairs_needed_sd0707": need, "games_per_min_4procs": thr},
          open(__file__.replace(".py", ".json"), "w"), indent=1, sort_keys=True)
