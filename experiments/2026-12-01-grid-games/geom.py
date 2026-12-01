"""Geometry and timing facts used by docs/grid-games-research-2026-12-01.md (no game is run).

Engine facts: a builder moves N/E/S/W only and builds on an orthogonal neighbour; a move and an action exclude each
other in one round (docs/florent-docs.md:990,1004). A spike hits the 8 tiles around it for 12, reload 4
(fcode/_types.py SPIKE_DAMAGE, SPIKE_FIRE_COOLDOWN) and strikes the round after it is built (bots/v15/icpt.py,
R-SPK-05). HP: harvester 30, conveyor 20, builder 40, spike 40 (_types.py). Heal +4 HP per action (HEAL_AMOUNT).

Run: python3 -I experiments/2026-12-01-grid-games/geom.py > experiments/2026-12-01-grid-games/geom.out
"""
import itertools
import random
from collections import deque

H = (0, 0)
N4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
RING = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0)]  # spike tiles that hit H


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


stand = {(s[0] + d[0], s[1] + d[1]) for s in RING for d in N4} - {H}
print("spike tiles that hit a harvester:", len(RING))
print("stand tiles (orth neighbour of such a spike tile, not H):", len(stand),
      "| max taxicab", max(abs(x) + abs(y) for x, y in stand),
      "| max chebyshev", max(cheb(p, H) for p in stand))
print("stand tiles that are also spike tiles:", len(stand & set(RING)))
for s in [(1, 0), (1, 1)]:
    safe = [p for p in N4 if p != s and cheb(p, s) > 1]
    print("spike at", s, "-> heal stands (orth of H) outside its reach:", safe)


def kill_round(hp, dmg=12, reload=4, heal_per_round=0):
    """Rounds after the spike is built until hp <= 0 (strikes at +1, +5, +9, ...)."""
    h = hp
    for r in range(1, 400):
        h = min(hp, h + heal_per_round)
        if (r - 1) % reload == 0:
            h -= dmg
        if h <= 0:
            return r
    return None


for name, hp in [("conveyor", 20), ("harvester", 30), ("builder", 40), ("spike", 40)]:
    print(f"{name} {hp} HP: one spike kills at build+{kill_round(hp)}, two spikes at build+{kill_round(hp, dmg=24)}")
print("harvester + one healer (4/round) vs one spike:", kill_round(30, heal_per_round=4))
print("harvester + one healer vs two spikes:", kill_round(30, dmg=24, heal_per_round=4))

# Parity: the 4-connected grid is bipartite, so every path from u to t has length = colour(u) xor colour(t) (mod 2).
random.seed(1)
W = 12
walls = {(random.randrange(W), random.randrange(W)) for _ in range(30)}


def bfs(src):
    d = {src: 0}
    q = deque([src])
    while q:
        x, y = q.popleft()
        for dx, dy in N4:
            n = (x + dx, y + dy)
            if 0 <= n[0] < W and 0 <= n[1] < W and n not in walls and n not in d:
                d[n] = d[(x, y)] + 1
                q.append(n)
    return d


free = [(x, y) for x in range(W) for y in range(W) if (x, y) not in walls]
bad = checked = 0
for u, e in itertools.combinations(random.sample(free, 20), 2):
    du, de = bfs(u), bfs(e)
    for t in du:
        if t in de:
            checked += 1
            if (du[t] - de[t]) % 2 != ((u[0] + u[1]) - (e[0] + e[1])) % 2:
                bad += 1
print(f"parity: d_u(t)-d_e(t) = colour difference (mod 2) on a random walled 12x12, {checked} checks, {bad} violations")
