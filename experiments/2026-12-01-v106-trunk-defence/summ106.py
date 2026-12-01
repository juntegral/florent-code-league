"""Paired summary of v106 games (us terms). python3 -I summ106.py RES.jsonl ... [--base C0]
An arm's game whose switch never fired (trunk take 0 for N1, shield take 0 for S1/S2) plays the base's game (the code
paths are identical until the first take), so it is paired with the base game when there is one, else counted as the
same result ("same, not run"). Per arm: games, flips L->W / W->L against the base (per opponent group), and the trunk
numbers summed over the paired games: near-core cuts, killer stay (median), re-lay rounds (median), never re-laid share,
enemy spikes near the core and their life (median), Ti collected at r200 / end (mean)."""
import json
import statistics as st
import sys
from collections import defaultdict

args = [a for a in sys.argv[1:] if not a.startswith("--")]
base = sys.argv[sys.argv.index("--base") + 1] if "--base" in sys.argv else "C0"
rows = []
for f in args:
    for l in open(f):
        d = json.loads(l)
        if "us_w" in d:
            rows.append(d)
key = lambda d: (d["opp"], d["map"], d["seat"], int(d["seed"]))  # noqa: E731
B = {key(d): d for d in rows if d["us"] == base}
arms = sorted(set(d["us"] for d in rows if d["us"] != base))


def fired(d):
    m = d.get("marks", {})
    return (m.get("spike.unspike.trunk.take", 0) + m.get("spike.unspike.relay.conv", 0) +
            m.get("chain.shield.take.None", 0)) > 0


def grp(o):
    return "pup" if o.startswith("pup:") else o


def med(a):
    return round(st.median(a), 1) if a else None


def agg(ds):
    near = sum(d.get("near") or 0 for d in ds)
    stays = [d["stay"] for d in ds if d.get("stay") is not None]
    rel = [d["relaid"] for d in ds if d.get("relaid") is not None]
    nev = [d["never"] * d["near"] for d in ds if d.get("never") is not None]
    return "cuts/g %.1f stay %s relaid %s never %s esp/g %.1f elife %s tc200 %d end %d" % (
        near / max(1, len(ds)), med(stays), med(rel), round(sum(nev) / near, 2) if near else None,
        sum(d.get("esp") or 0 for d in ds) / max(1, len(ds)), med([d["elife"] for d in ds if d.get("elife") is not None]),
        st.mean([d.get("tc200") or 0 for d in ds]) if ds else 0, st.mean([d.get("tcend") or 0 for d in ds]) if ds else 0)


for a in arms:
    A = [d for d in rows if d["us"] == a]
    print("== %s: %d games, fired in %d, errors tb %d tle %d" % (
        a, len(A), sum(1 for d in A if fired(d)), sum(d.get("tb", 0) + d.get("tb_err", 0) for d in A),
        sum(d.get("tle") or 0 for d in A)))
    by = defaultdict(lambda: [0, 0, 0, 0, 0])   # group -> [n, arm W, base W, L->W, W->L]
    pa, pb = [], []
    flips = []
    for d in A:
        b = B.get(key(d))
        if b is None and fired(d):
            continue                               # no base game yet: not paired
        bw = b["us_w"] if b is not None else d["us_w"]
        g = by[(grp(d["opp"]), d["map"], d["seat"])]
        g[0] += 1
        g[1] += d["us_w"]
        g[2] += bw
        if d["us_w"] and not bw:
            g[3] += 1
            flips.append(("L->W",) + key(d))
        if bw and not d["us_w"]:
            g[4] += 1
            flips.append(("W->L",) + key(d))
        if b is not None and fired(d):
            pa.append(d)
            pb.append(b)
    for k in sorted(by):
        n, aw, bw, lw, wl = by[k]
        if lw or wl or "--all" in sys.argv:
            print("  %-8s %-10s %s  base %d/%d  arm %d/%d  L->W %d  W->L %d" % (k[0], k[1], k[2], bw, n, aw, n, lw, wl))
    tot = [sum(v[i] for v in by.values()) for i in range(5)]
    print("  total: base %d/%d arm %d/%d L->W %d W->L %d" % (tot[2], tot[0], tot[1], tot[0], tot[3], tot[4]))
    for f in flips:
        print("   ", f)
    print("  fired & paired %d games:" % len(pa))
    print("    base:", agg(pb))
    print("    arm :", agg(pa))

if "--table" in sys.argv:
    # one markdown row per fired arm game with its base pair: W/L turns Ti us/them, cuts/stay/relaid/never, r200 Ti, marks
    def f(x):
        return "%s r%s %s/%s · %s/%s/%s/%s · %s" % ("W" if x["us_w"] else "L", x["turns"], x["us_ti"], x["op_ti"], x["near"],
                                                 x["stay"], x["relaid"], x["never"], x["tc200"])
    for d in rows:
        if d["us"] == base or not fired(d):
            continue
        b = B.get(key(d))
        m = d["marks"]
        print("| %s | %s %s %s s%d | %s | %s | %d/%d/%d |" % (d["us"], d["opp"], d["map"], d["seat"], d["seed"], f(b) if b else "-",
                                                         f(d), m.get("spike.unspike.trunk.take", 0),
                                                         m.get("spike.unspike.trunk.healer", 0),
                                                         m.get("spike.unspike.relay.conv", 0)))
