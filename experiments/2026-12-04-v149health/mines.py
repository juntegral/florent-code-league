"""Losses: our mines (count, Chebyshev to our core, fate: triggered / killed by enemy spike fire / other / alive at
end) and enemy builders on our half (count, rounds there, fate: died to our spike / our mine / other / alive),
distinct near-core spike sites and how often a site was reused.  python3 -I mines.py REPLAY..."""
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode  # noqa: E402


def ch(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


tot = Counter()
for path in sys.argv[1:]:
    base = os.path.basename(path)[:-4]
    us = base[-1]
    th = "B" if us == "A" else "A"
    d = decode(path, with_entities=True)
    if d["result"]["winner"] == us:
        continue
    ev, life = d["events"], d["lifetimes"]
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    foot = {t: {(cores[t][0] + a, cores[t][1] + b) for a in (0, 1) for b in (0, 1)} for t in cores}
    cd = lambda p, t: min(ch(p, f) for f in foot[t])  # noqa: E731
    byr = {}
    for e in ev:
        byr.setdefault(e[0], []).append(e)
    trig = {e[2] for e in ev if e[1] == "mine"}
    fate = Counter()
    dist = Counter()
    for lf in life:
        if lf["team"] != us or lf["kind"] != "mine":
            continue
        p = (lf["x"], lf["y"])
        dist[min(cd(p, us), 9)] += 1
        if lf["id"] in trig:
            fate["triggered"] += 1
        elif lf["died"] is None:
            fate["alive_end"] += 1
        elif any(f[1] == "fire" and f[2] == th and f[3] == "spike" and ch((f[4], f[5]), p) <= 1 for f in byr.get(lf["died"], ())):
            fate["enemy_spike"] += 1
        elif any(f[1] == "attack" and f[3] == th and (f[6], f[7]) == p for f in byr.get(lf["died"], ())):
            fate["enemy_builder_attack"] += 1
        else:
            fate["other/own"] += 1
    eb = Counter()
    rounds_half = []
    for lf in life:
        if lf["team"] != th or lf["kind"] != "builder_bot":
            continue
        n = 0
        q = (lf["x"], lf["y"])
        path = {pp[0]: (pp[1], pp[2]) for pp in lf.get("path", ())}
        end = lf["died"] if lf["died"] is not None else d["result"]["turns"]
        for r in range(lf["born"], end + 1):
            q = path.get(r, q)
            if cd(q, us) < cd(q, th):
                n += 1
        if n == 0:
            continue
        rounds_half.append(n)
        if lf["died"] is None:
            eb["alive_end"] += 1
            continue
        p = (lf["last_x"], lf["last_y"])
        r = lf["died"]
        if any(e[1] == "mine" and e[3] == lf["id"] for e in byr.get(r, ())):
            eb["our_mine"] += 1
        elif any(f[1] == "fire" and f[2] == us and ch((f[4], f[5]), p) <= 1 and f[3] == "spike" for f in byr.get(r, ())):
            eb["our_spike"] += 1
        elif any(f[1] == "fire" and f[2] == us and (f[6], f[7]) == p for f in byr.get(r, ())):
            eb["our_turret_other"] += 1
        else:
            eb["other"] += 1
    sites = Counter()
    for lf in life:
        if lf["team"] == th and lf["kind"] == "spike" and cd((lf["x"], lf["y"]), us) <= 4:
            sites[(lf["x"], lf["y"])] += 1
    print("%-20s mines %3d fate %s dist %s | enemy builders on our half %d (rounds there med %s) fate %s | near-core sites %d spikes %d max reuse %d" % (
        base, sum(fate.values()), dict(fate), dict(sorted(dist.items())), len(rounds_half),
        sorted(rounds_half)[len(rounds_half) // 2] if rounds_half else "-", dict(eb), len(sites), sum(sites.values()),
        max(sites.values()) if sites else 0))
    tot.update({"mine_" + k: v for k, v in fate.items()})
    tot.update({"eb_" + k: v for k, v in eb.items()})
    tot["sites"] += len(sites)
    tot["near_spikes"] += sum(sites.values())
print("TOTAL", dict(tot))
