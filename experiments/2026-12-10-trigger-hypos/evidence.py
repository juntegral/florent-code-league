"""Evidence counts for the cards (run after reading the alarm windows).
A  wounded enemy spikes: enemy spikes that took our damage, were left at HP <= 12 (one spike shot or 6 builder hits)
   and lived >= 100 rounds after our last hit; their Chebyshev distance to our core.
B  own spike in front of our conveyor: for each of our conveyors whose output tile holds our spike, which came first.
C  approaching builders: for enemy turrets built within Chebyshev 6 of our core by a builder, the builder's Chebyshev
   distance to our core footprint during the 30 rounds before (min / max), and whether it ever was <= 2 (v16 threat_list
   only lists enemy builders within Chebyshev 2 of the core, bots/v16/defense.py:138-140 at 37186ce)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
from render import Game
us = sys.argv[1]; them = "B" if us == "A" else "A"
DV = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
for p in sys.argv[2:]:
    g = Game(p); ev = g.d["events"]; T = g.turns
    core = next(c for c in g.d["header"]["cores"] if c["team"] == us)["pos"]
    ct = [(core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1)]
    cheb = lambda x, y: min(max(abs(x - a), abs(y - b)) for a, b in ct)
    name = os.path.basename(p)[:8] + os.path.basename(p)[-15:-9]
    # A
    hp, last = {}, {}
    for e in ev:
        if e[1] == "damage" and e[3] == them and e[4] == "spike" and e[7] < 0:
            hp[e[2]] = e[8]; last[e[2]] = e[0]
        if e[1] == "heal":
            pass
    wa = []
    for i, h in hp.items():
        lf = g.life[i]
        died = lf["died"] if lf["died"] is not None else T
        if 0 < lf["hp_last"] <= 12 and died - last[i] >= 100:
            wa.append((lf["x"], lf["y"], lf["hp_last"], last[i], died if lf["died"] is not None else "end", cheb(lf["x"], lf["y"])))
    print(name, "A wounded spikes left:", len(wa), wa[:6])
    # B
    sp = {(l["x"], l["y"]): l for l in g.life.values() if l["team"] == us and l["kind"] == "spike"}
    rows = []
    for l in g.life.values():
        if l["team"] != us or l["kind"] != "conveyor" or not l.get("dir"):
            continue
        dv = DV.get(str(l["dir"]).lower())
        if not dv:
            continue
        q = (l["x"] + dv[0], l["y"] + dv[1])
        s = sp.get(q)
        if s and s["born"] <= (l["died"] if l["died"] is not None else T) and (s["died"] is None or s["died"] >= l["born"]):
            rows.append(((l["x"], l["y"]), q, "spike_first" if s["born"] < l["born"] else "conveyor_first", l["born"], s["born"]))
    print(name, "B conveyor->own spike:", len(rows), "spike placed after conveyor:", sum(r[2] == "conveyor_first" for r in rows), rows[:4])
    # C
    builds = {(e[0], e[6], e[7]): e[2] for e in ev if e[1] == "build_action"}
    out = []
    for e in ev:
        if e[1] == "place" and e[3] == them and e[4] in ("spike", "sentinel", "gunner") and cheb(e[5], e[6]) <= 6:
            b = builds.get((e[0], e[5], e[6]))
            if b is None:
                continue
            ds = []
            for r in range(max(0, e[0] - 30), e[0]):
                for q in g.entities(r):
                    if q["id"] == b:
                        ds.append(cheb(q["x"], q["y"]))
            if ds:
                out.append((e[4], e[0], min(ds), max(ds), sum(d <= 6 for d in ds), any(d <= 2 for d in ds)))
    n2 = sum(1 for o in out if not o[5])
    print(name, "C enemy turrets near core:", len(out), "builder never within 2 of core in 30 rounds before:", n2, out[:5])
