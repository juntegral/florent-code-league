#!/usr/bin/env python3
"""Offline plan for a known economy map (docs/strategy-v2.md da-7 step 1: a fixed order for a known map), computed from
the map file, for seat A. Writes a Python data literal that bots/v2/eco_script.py embeds.

  python3 -I eco_plan.py MAP [--exclusive-first] [--cap 4]

Model (rules: docs/florent-docs.md "Conveyors", "Harvester"): a conveyor tile moves one stack (10) per round, so an
entrance tile beside the core carries at most 4 harvesters (2.5 per round each). A harvester's output is shared by all
adjacent acceptors (conveyors not pointing into it, core tiles), so every chain is checked with exact acceptor shares:
a chain is accepted only if afterwards no entrance carries more than `cap` harvesters.
Ores are taken nearest first (walking distance from the core); for each ore the shortest chain over the 8 entrances
that keeps every load within cap wins. --exclusive-first keeps the first ore's line for itself (the pulse line).
Only the ten development pool maps may be read; the sealed scoring maps are refused."""
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "mapgen"))
import mapcodec  # noqa: E402

SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
DX = (0, 1, 0, -1)
DY = (-1, 0, 1, 0)


def engine_grid(m):
    """Tiles as the engine loads them: a pit missing from the file is inserted (tools/replay/schema.md, Map.1)."""
    W, H = m["width"], m["height"]
    rows = [list(r) for r in m["rows"]]
    pit = m.get("pit")
    cores = [(t, x, y) for (t, x, y) in m["cores"]]
    if pit and pit["axis"] == "x" and not any(rows[0][pit["at"]] == mapcodec.VOID for _ in [0]):
        at, w = pit["at"], pit["width"]
        rows = [r[:at] + [mapcodec.VOID] * w + r[at:] for r in rows]
        cores = [(t, x + w if x >= at else x, y) for (t, x, y) in cores]
        W += w
    return W, H, rows, cores


def plan(name, cap=4.0, exclusive_first=False, rng=None, noise=0.0, greedy_cost=False):
    assert name not in SEALED
    m = mapcodec.read(os.path.join(HERE, "..", "..", "maps", name + ".map26"))
    W, H, rows, cores = engine_grid(m)
    env = {(x, y): rows[y][x] for y in range(H) for x in range(W)}
    cx, cy = [(x, y) for (t, x, y) in cores if t == 0][0]
    fp = {(cx + a, cy + b) for a in (0, 1) for b in (0, 1)}
    ent = [(cx, cy - 1, 2), (cx + 1, cy - 1, 2), (cx + 2, cy, 3), (cx + 2, cy + 1, 3),
           (cx, cy + 2, 0), (cx + 1, cy + 2, 0), (cx - 1, cy, 1), (cx - 1, cy + 1, 1)]  # tile, dir into the core
    pit = m.get("pit")
    at = pit["at"] if pit else W

    def mine_side(x, y):
        return x < at

    conv = {}     # tile -> dir
    harv = set()
    excl = set()  # entrances nobody may join

    def inb(x, y):
        return 0 <= x < W and 0 <= y < H

    def step(t, d):
        return (t[0] + DX[d], t[1] + DY[d])

    def free(t):
        return inb(*t) and env[t] in (mapcodec.EMPTY,) and t not in conv and t not in harv and t not in fp

    def entrance_of(t, cv):
        seen = set()
        while t in cv and t not in seen:
            seen.add(t)
            n = step(t, cv[t])
            if n in fp:
                return t
            t = n
        return None

    def loads(cv, hv):
        ld = {}
        for h in hv:
            acc = []
            for d in range(4):
                n = step(h, d)
                if n in fp:
                    acc.append(None)
                elif n in cv and step(n, cv[n]) != h:
                    acc.append(n)
            for a in acc:
                e = None if a is None else entrance_of(a, cv)
                if e is not None:
                    ld[e] = ld.get(e, 0.0) + 1.0 / len(acc)
        return ld

    # ores of my side, nearest first by walking distance
    dist = {}
    dq = deque()
    for t in fp:
        for d in range(4):
            n = step(t, d)
            if inb(*n) and n not in fp and env[n] != mapcodec.WALL and env[n] != mapcodec.VOID and n not in dist:
                dist[n] = 1
                dq.append(n)
    while dq:
        u = dq.popleft()
        for d in range(4):
            n = step(u, d)
            if inb(*n) and n not in dist and n not in fp and env[n] not in (mapcodec.WALL, mapcodec.VOID):
                dist[n] = dist[u] + 1
                dq.append(n)
    ores = [t for t in env if env[t] == mapcodec.TI and mine_side(*t) and t in dist]
    jit = {t: (rng.random() * noise if rng else 0.0) for t in ores}
    ores.sort(key=lambda t: (dist[t] + jit[t], t))

    out = []
    left = []
    def best_for(O):
        goals = {step(O, d) for d in range(4) if free(step(O, d))}
        best = None
        for k, (ex, ey, ed) in enumerate(ent):
            et = (ex, ey)
            if et in excl:
                continue
            # sources: this entrance tile when free, or tiles beside conveyors of this entrance's line
            src = []
            if free(et):
                src.append((et, ed))
            line = [t for t in conv if entrance_of(t, conv) == et]
            for q in line:
                for d in range(4):
                    v = step(q, d)
                    if d != conv[q] and free(v):
                        src.append((v, (d + 2) % 4))
            # direct: ore beside a conveyor of this line
            direct = any(step(O, d) in line and step(step(O, d), conv[step(O, d)]) != O for d in range(4))
            if direct:
                cand = []
            else:
                if not src or not goals:
                    continue
                par = {}
                outd = {}
                dq = deque()
                for s, dr in src:
                    if s not in par:
                        par[s] = None
                        outd[s] = dr
                        dq.append(s)
                hit = None
                while dq:
                    u = dq.popleft()
                    if u in goals:
                        hit = u
                        break
                    for d in (rng.sample(range(4), 4) if rng else range(4)):
                        v = step(u, d)
                        if v not in par and free(v):
                            par[v] = u
                            outd[v] = (d + 2) % 4
                            dq.append(v)
                if hit is None:
                    continue
                cand = []
                u = hit
                while u is not None:
                    cand.append((u, outd[u]))
                    u = par[u]
                cand.reverse()       # receiver end first
            cv2 = dict(conv)
            for t, d in cand:
                cv2[t] = d
            ld = loads(cv2, harv | {O})
            if any(v > cap + 1e-9 for v in ld.values()):
                continue
            if any(e in excl and abs(ld.get(e, 0) - loads(conv, harv).get(e, 0)) > 1e-9 for e in excl):
                continue
            key = (len(cand), rng.random() if rng else k)
            if best is None or key < best[0]:
                best = (key, cand, et)
        return best
    remaining = list(ores)
    while remaining:
        if greedy_cost:
            scored = []
            for O in remaining:
                b = best_for(O)
                if b is not None:
                    scored.append((len(b[1]) + (rng.random() * noise if rng else 0.0), dist[O], O, b))
            if not scored:
                left.extend(remaining)
                break
            scored.sort(key=lambda z: (z[0], z[1], z[2]))
            O = scored[0][2]
            best = scored[0][3]
        else:
            O = remaining[0]
            best = best_for(O)
        remaining.remove(O)
        if best is None:
            left.append(O)
            continue
        _, cand, et = best
        fresh = bool(cand) and cand[0][0] == et
        for t, d in cand:
            conv[t] = d
        harv.add(O)
        if exclusive_first and not out:
            excl.add(et)
        out.append({"ore": O, "conv": cand, "entr": ent.index(next(e for e in ent if (e[0], e[1]) == et)),
                    "fresh": fresh})
    ld = loads(conv, harv)
    sim = simulate(out, dist, cap)
    if not exclusive_first:
        out2 = reorder(out)
        sim2 = simulate(out2, dist, cap)
        if sim2 > sim:
            out, sim = out2, sim2
    return {"sim": sim, "name": name, "W": W, "H": H, "core": (cx, cy), "pit": (pit["at"], pit["width"]) if pit else None,
            "sym": m.get("symmetry", 0), "plan": out, "left": left, "conveyors": len(conv),
            "rate": 2.5 * sum(min(cap, v) for v in ld.values()), "loads": {str(k): v for k, v in ld.items()}}


def reorder(out):
    """Same chains, cheaper ones first: an item may go once the item owning the conveyor its chain feeds into is placed."""
    owner = {}
    for k, e in enumerate(out):
        for t, d in e["conv"]:
            owner[t] = k
    DXY = ((0, -1), (1, 0), (0, 1), (-1, 0))
    dep = []
    for k, e in enumerate(out):
        if e["conv"]:
            t, d = e["conv"][0]
            nxt = (t[0] + DXY[d][0], t[1] + DXY[d][1])
            dep.append(owner.get(nxt) if owner.get(nxt) != k else None)
        else:
            near = [owner.get((e["ore"][0] + a, e["ore"][1] + b)) for a, b in DXY]
            near = [x for x in near if x is not None and x < k]
            dep.append(min(near) if near else None)
    done = set()
    order = []
    while len(order) < len(out):
        av = [k for k in range(len(out)) if k not in done and (dep[k] is None or dep[k] in done)]
        if not av:
            av = [k for k in range(len(out)) if k not in done]
        k = min(av, key=lambda k: (len(out[k]["conv"]), k))
        done.add(k)
        order.append(out[k])
    return order


def simulate(out, dist, cap, B=5, rounds=1000):
    """[model] Collected titanium by round 1000 if the plan is built in order by B builders: an item (its conveyors and
    harvester) starts when a builder is free and the stock covers its cost, and takes walk + one round per build;
    costs follow the scale rules (docs/florent-docs.md "Cost scaling"); an entrance passes at most `cap` harvesters."""
    scale = 1.0
    ti = 500.0
    for _ in range(B):
        ti -= 30 * scale
        scale += 0.2
    free_at = [0] * B
    pos_cost = 0
    load = {}
    active = []      # (round it starts delivering, entrance)
    i = 0
    col = 0.0
    for r in range(rounds):
        if r % 4 == 0:
            ti += 10
        while i < len(out):
            b = min(range(B), key=lambda k: free_at[k])
            if free_at[b] > r:
                break
            e = out[i]
            n = len(e["conv"])
            cost = 3 * n * (scale + 0.005 * n) + 20 * (scale + 0.01 * n)
            if ti < cost:
                break
            ti -= cost
            scale += 0.01 * n + 0.05
            t_done = r + dist.get(e["ore"], 10) // 2 + n + 1
            free_at[b] = t_done
            active.append((t_done, e["entr"]))
            i += 1
        inc = 0.0
        for k in set(x[1] for x in active):
            inc += 2.5 * min(cap, sum(1 for t, kk in active if kk == k and t <= r))
        col += inc
        ti += inc
    return col


def score(p, exclusive):
    """Selection score: simulated collected; on a pulse map (--exclusive-first) each conveyor also costs about 36
    collected [model: +1% scale = 0.2 Ti on each of ~720 rebuilds, 144 Ti, at ~4 Ti of stock per collected via pulses]."""
    return p["sim"] - (36.0 * p["conveyors"] if exclusive else 0.0)


def main():
    """--restarts N --seed S: N randomised orders (ore order jittered by up to --noise steps, random ties); the plan with
    the highest planned rate, then the fewest conveyors, is printed."""
    import random
    name = sys.argv[1]
    cap = 4.0
    if "--cap" in sys.argv:
        cap = float(sys.argv[sys.argv.index("--cap") + 1])
    n = int(sys.argv[sys.argv.index("--restarts") + 1]) if "--restarts" in sys.argv else 0
    seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 1
    noise = float(sys.argv[sys.argv.index("--noise") + 1]) if "--noise" in sys.argv else 4.0
    ex = "--exclusive-first" in sys.argv
    gc = "--greedy-cost" in sys.argv
    p = plan(name, cap, ex, greedy_cost=gc)
    rng = random.Random(seed)
    for i in range(n):
        q = plan(name, cap, ex, rng, noise, gc)
        if score(q, ex) > score(p, ex):
            p = q
    print("# restarts=%d seed=%d noise=%.1f greedy_cost=%s; simulated collected [model] %.0f" % (n, seed, noise, gc, p["sim"]))
    print("# %s: %d chained harvesters, %d conveyors, planned rate %.1f Ti/round, %d ores left over" % (
        name, len(p["plan"]), p["conveyors"], p["rate"], len(p["left"])))
    print("# loads per entrance tile: %s" % p["loads"])
    print(repr({"W": p["W"], "H": p["H"], "core": p["core"], "pit": p["pit"], "sym": p["sym"],
                "plan": [(e["ore"], [(t[0], t[1], d) for t, d in e["conv"]], e["entr"], e["fresh"]) for e in p["plan"]],
                "left": p["left"]}))


if __name__ == "__main__":
    main()
