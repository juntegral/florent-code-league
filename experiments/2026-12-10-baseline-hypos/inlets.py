"""Per-inlet harvester loads from a replay (true state, both teams). A line carries at most 1 stack/round = 4 harvesters
(docs/florent-docs.md: conveyor holds 1 stack, moves 1 tile/round; harvester 10 Ti / 4 rounds).
Usage: inlets.py REPLAY ROUNDS(comma) ; prints per team: inlets used of 8, loads, harvesters over cap (wasted)."""
import sys, collections
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'replay'))
import render
D = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}
g = render.Game(sys.argv[1])
cores = {c['team']: tuple(c['pos']) for c in g.d['header']['cores']}
def state(r):
    snap = g._snap[r]
    out = {}
    for i, (hp, dr, x, y) in snap.items():
        lf = g.life.get(i) or {}
        out[(x, y)] = out.get((x, y), []) + [(lf.get('team'), lf.get('kind'), dr)]
    return out
def analyse(r, team):
    st = state(r)
    cx, cy = cores[team]
    core = {(cx, cy), (cx + 1, cy), (cx, cy + 1), (cx + 1, cy + 1)}
    ring = [(cx - 1, cy), (cx - 1, cy + 1), (cx + 2, cy), (cx + 2, cy + 1), (cx, cy - 1), (cx + 1, cy - 1), (cx, cy + 2), (cx + 1, cy + 2)]
    conv = {}; harv = []
    for p, lst in st.items():
        for t, k, dr in lst:
            if t != team: continue
            if k in ('conveyor', 'splitter') and dr: conv[p] = (k, dr)
            if k == 'harvester': harv.append(p)
    inlet = {}
    for c in conv:
        seen = []; t = c; res = None
        for _ in range(400):
            if t in inlet: res = inlet[t]; break
            if t not in conv: break
            seen.append(t)
            dx, dy = D[conv[t][1]]; nt = (t[0] + dx, t[1] + dy)
            if nt in core: res = t; break
            t = nt
        for u in seen: inlet[u] = res
    load = collections.Counter()
    for h in harv:
        ins = set()
        for dx, dy in D.values():
            v = (h[0] + dx, h[1] + dy)
            if v in conv:
                ddx, ddy = D[conv[v][1]]
                if (v[0] + ddx, v[1] + ddy) == h: continue   # conveyor pointing into the harvester does not accept from it
                if inlet.get(v): ins.add(inlet[v])
        for i in ins: load[i] += 1.0 / len(ins)
    used = [p for p in ring if p in inlet and inlet[p] == p]
    free = [p for p in ring if not st.get(p)]
    blocked = [(p, [(t, k) for t, k, _ in st.get(p, [])]) for p in ring if st.get(p) and not (p in inlet and inlet[p] == p)]
    over = sum(max(0, v - 4) for v in load.values())
    cap = sum(min(v, 4) for v in load.values()) * 2.5
    return dict(harv=len(harv), inlets=len(used), loads=sorted((round(v, 1) for v in load.values()), reverse=True),
                over_cap=round(over, 1), deliverable=cap, free_ring=free, ring_other=blocked)
for r in [int(x) for x in sys.argv[2].split(',')]:
    for team in ('A', 'B'):
        print(r, team, analyse(r, team))
