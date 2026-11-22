#!/usr/bin/env python3
"""Selection argument 7: tables from count7_games.jsonl (definitions: count7.py header). Counts only.
  python3 -I experiments/2026-11-22-selection-7/tables7.py > experiments/2026-11-22-selection-7/tables7.txt
Classes (count7.py header): map class pit / near (D <= 20) / far (D > 20); pressure early (first hit <= 50) / mid (51-150)
/ late (> 150 or never). W1 = samples 5..100, W2 = 105..250. "share" = mean over games of the fraction of samples with the
label. "major" = the label with most samples in the window (ties: TURN, POS, TI, LOGIC order)."""
import json
import os
import statistics as stt
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "count7_games.jsonl"))]
LABS = ("TURN", "POS", "TI", "LOGIC")


def mclass(g):
    h = g["half"]
    if h["pit"]:
        return "pit"
    return "near" if h["D"] is not None and h["D"] <= 20 else "far"


def pclass(g, cut=(50, 150)):
    f = g["first_hit"]
    if f is not None and f <= cut[0]:
        return "early"
    if f is not None and f <= cut[1]:
        return "mid"
    return "late"


def win(g, lo, hi, key="main"):
    return [v for k, v in g["samples"].items() if lo <= int(k) <= hi]


def shares(g, lo, hi, key="main"):
    s = win(g, lo, hi)
    n = len(s)
    if not n:
        return None
    c = Counter(v["lab"][key] for v in s)
    return {L: c.get(L, 0) / n for L in LABS}


def major(g, lo, hi, key="main"):
    sh = shares(g, lo, hi, key)
    if sh is None:
        return None
    return max(LABS, key=lambda L: (sh[L], -LABS.index(L)))


def pct(a, b):
    return "%d/%d" % (a, b) if b else "0/0"


def table_major(title, groups, lo, hi, key="main"):
    print("\n" + title)
    print("  %-34s %5s  %-11s %-11s %-11s %-11s   mean share TURN POS TI LOGIC" % ("group", "n", *LABS))
    for name, gs in groups:
        gs = [g for g in gs if shares(g, lo, hi, key) is not None]
        n = len(gs)
        c = Counter(major(g, lo, hi, key) for g in gs)
        ms = [sum(shares(g, lo, hi, key)[L] for g in gs) / n if n else 0 for L in LABS]
        print("  %-34s %5d  %-11s %-11s %-11s %-11s   %.2f %.2f %.2f %.2f" % (
            name, n, *[pct(c.get(L, 0), n) for L in LABS], *ms))


def by(f, gs):
    d = defaultdict(list)
    for g in gs:
        d[f(g)].append(g)
    return sorted(d.items(), key=lambda kv: str(kv[0]))


print("games", len(rows), Counter((g["pop"], g["won"]) for g in rows))
print("by version", sorted(Counter((g["ver"], g["pop"]) for g in rows).items()))

# --- T1 population x outcome
grp = [("%s %s" % (p, "W" if w else "L"), [g for g in rows if g["pop"] == p and g["won"] == w])
       for p in ("band", "top8") for w in (True, False)]
table_major("T1 W1 (r5-r100) binding label, population x outcome", grp, 5, 100)
table_major("T1b W2 (r105-r250) binding label, population x outcome", grp, 105, 250)
grp13 = [("%s %s" % (p, "W" if w else "L"), [g for g in rows if g["pop"] == p and g["won"] == w and g["ver"] in ("v12", "v13")])
         for p in ("band", "top8") for w in (True, False)]
table_major("T1c W1, v12+v13 only", grp13, 5, 100)

# --- T2 map class x pressure x pop
grp2 = []
for mc in ("pit", "near", "far"):
    for pc in ("early", "mid", "late"):
        for p in ("band", "top8"):
            gs = [g for g in rows if mclass(g) == mc and pclass(g) == pc and g["pop"] == p]
            if gs:
                grp2.append(("%s %s %s (won %d)" % (mc, pc, p, sum(g["won"] for g in gs)), gs))
table_major("T2 W1 label by map class x pressure x population", grp2, 5, 100)
grp2l = []
for mc in ("pit", "near", "far"):
    for pc in ("early", "mid", "late"):
        for p in ("band", "top8"):
            for w in (True, False):
                gs = [g for g in rows if mclass(g) == mc and pclass(g) == pc and g["pop"] == p and g["won"] == w]
                if gs:
                    grp2l.append(("%s %s %s %s" % (mc, pc, p, "W" if w else "L"), gs))
table_major("T2b the same split by outcome", grp2l, 5, 100)

# --- T3 per map
print("\nT3 per map: class, D (walk between core blocks), nearest own-half Ti / V ore walk distance, own-half Ti / V ores"
      " (one value per map: first row)")
for m, gs in by(lambda g: g["map"], rows):
    h = gs[0]["half"]
    print("  %-9s %-4s D %s  tdist %s  vdist %s  own Ti %d  own V %d  games %d  won %d" % (
        m, mclass(gs[0]), h["D"], h["tdist"], h["vdist"], len(h["own_t"]), len(h["own_v"]), len(gs), sum(g["won"] for g in gs)))
grp3 = [("%s %s" % (m, p), [g for g in gs if g["pop"] == p]) for m, gs in by(lambda g: g["map"], rows) for p in ("band", "top8")]
table_major("T3b W1 label per map x population", grp3, 5, 100)

# --- T4 turn use
print("\nT4 W1 builder-round use (share of all builder-rounds of the group)")
for name, gs in grp:
    tot = Counter()
    for g in gs:
        tot.update(g["turn_w1"])
    n = sum(tot.values())
    print("  %-10s %6d  " % (name, n) + "  ".join("%s %.2f" % (k, tot[k] / n) for k in
                                                ("move", "build_econ", "build_def", "heal", "attack", "idle")))
for name, gs in grp2:
    tot = Counter()
    for g in gs:
        tot.update(g["turn_w1"])
    n = sum(tot.values()) or 1
    print("  %-30s %6d  " % (name, n) + "  ".join("%s %.2f" % (k, tot[k] / n) for k in
                                                ("move", "build_econ", "build_def", "heal", "attack", "idle")))

# --- T5 overlays
print("\nT5 overlays in W1 (games with >= 1 such sample / group), and the median W1 share of samples")
for name, gs in grp + [("v4d+v11 " + n_, [g for g in gs_ if g["ver"] in ("v4d", "v11")]) for n_, gs_ in grp] + \
        [("v12+v13 " + n_, gs_) for n_, gs_ in grp13]:
    def any_(k):
        return sum(1 for g in gs if any(v[k] for v in win(g, 5, 100)))

    def eh():
        return sum(1 for g in gs if any(v["eheld"] > 0 for v in win(g, 5, 100)))
    print("  %-18s n %3d  AMMO_SG %s  AMMO_SPK %s  PRESS %s  EHELD %s" % (
        name, len(gs), pct(any_("ammo_sg"), len(gs)), pct(any_("ammo_spk"), len(gs)), pct(any_("press"), len(gs)),
        pct(eh(), len(gs))))

# --- T6 what the labels sit on
print("\nT6 sample details in W1: builders, titanium, free builders, free Ti ore, enemy-held own ore, by label")
for name, gs in grp:
    for L in LABS:
        ss = [v for g in gs for v in win(g, 5, 100) if v["lab"]["main"] == L]
        if not ss:
            continue
        med = lambda k: stt.median([v[k] for v in ss])  # noqa: E731
        print("  %-8s %-5s samples %5d  builders %.1f  ti %.0f  c_min %s  free builders %.1f  free Ti ore %.1f  "
              "eheld>0 %.2f  conn %.1f" % (name, L, len(ss), med("nb"), med("ti"),
                                           stt.median([v["c_min"] for v in ss if v["c_min"] is not None]) if any(v["c_min"] is not None for v in ss) else None,
                                           med("nfree"), med("n_free_t"), sum(v["eheld"] > 0 for v in ss) / len(ss), med("conn")))

# --- T7 sensitivity
for key in ("strict", "loose"):
    table_major("T7 W1 label, free-builder rule '%s'" % key, grp, 5, 100, key)
grp_p = []
for cut in ((30, 150), (80, 150)):
    for pc in ("early", "mid", "late"):
        for p in ("band", "top8"):
            gs = [g for g in rows if pclass(g, cut) == pc and g["pop"] == p]
            grp_p.append(("cut %d: %s %s (won %d)" % (cut[0], pc, p, sum(g["won"] for g in gs)), gs))
table_major("T7b W1 label by pressure with the early cut at 30 / 80", grp_p, 5, 100)

# --- T8 timing of the two lines
print("\nT8 first connected Ti / V harvester and first ammo >= 24 (medians; v_first = V connected before Ti)")
for name, gs in grp2 + grp:
    t = [g["t_conn1"] for g in gs if g["t_conn1"] is not None]
    v = [g["v_conn1"] for g in gs if g["v_conn1"] is not None]
    a = [g["ammo24"] for g in gs if g["ammo24"] is not None]
    vf = sum(1 for g in gs if g["v_conn1"] is not None and (g["t_conn1"] is None or g["v_conn1"] < g["t_conn1"]))
    print("  %-30s n %3d  Ti conn %s (%d)  V conn %s (%d)  ammo24 %s (%d)  v_first %s" % (
        name, len(gs), stt.median(t) if t else None, len(t), stt.median(v) if v else None, len(v),
        stt.median(a) if a else None, len(a), pct(vf, len(gs))))

# --- T9 wins a posture change could endanger
print("\nT9 wins and what they used (whole game unless stated)")
for p in ("band", "top8"):
    for mc in ("pit", "near", "far"):
        ws = [g for g in rows if g["pop"] == p and g["won"] and mclass(g) == mc]
        if not ws:
            continue
        gun = [g for g in ws if g["gun_pre100"] > 0]
        salvo = [g for g in ws if g["wc"] == "core_destroyed" and g["sent_fire"] > 0]
        early_salvo = [g for g in salvo if g["first_sent"] is not None and g["first_sent"] <= 250]
        turnw = [g for g in ws if major(g, 5, 100) == "TURN"]
        sgw = [g for g in ws if any(v["ammo_sg"] for v in win(g, 5, 100))]
        print("  %-4s %-4s wins %3d  core_destroyed %3d  gunner shots < r100 %3d  salvo wins (our sentinels fired) %3d"
              " (first sentinel <= r250: %d)  W1 major TURN %3d  AMMO_SG seen %3d" % (
                  p, mc, len(ws), sum(g["wc"] == "core_destroyed" for g in ws), len(gun), len(salvo), len(early_salvo),
                  len(turnw), len(sgw)))
        for g in early_salvo:
            print("      early salvo win  %s %-9s %-14s %s  first sentinel r%s  V conn r%s  Ti conn r%s  rounds %d" % (
                g["ver"], g["map"], g["opp"][:14], g["gid"][:8], g["first_sent"], g["v_conn1"], g["t_conn1"], g["rounds"]))
print("\nT9b losses: how they ended")
for p in ("band", "top8"):
    for mc in ("pit", "near", "far"):
        ls = [g for g in rows if g["pop"] == p and not g["won"] and mclass(g) == mc]
        if ls:
            print("  %-4s %-4s losses %3d  by win condition %s  ended <= r250 %d" % (
                p, mc, len(ls), dict(Counter(g["wc"] for g in ls)), sum(g["rounds"] <= 251 for g in ls)))
