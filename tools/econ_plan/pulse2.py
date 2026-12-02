"""A second, late pulser (docs/build-own-econ-plan-2026-12-02.md 3.4절).

Why: with every ore working, the natural income plus the pulse's own stack (≈ 60 + 2.5 + 10 Ti a round) is above one
pulse's price (floor(20 x (scale - 5) / 100), ≈ 65-70), so the stock grows; one builder can pulse once a round only.
The surplus is turned into collected Ti by a second builder spawned late (its +20 % scale and its route's +1 % per tile
are paid only while it works). Its route runs from a free inlet to the side of a harvester already standing, kept off
the other routes; a tile beside another harvester is a splitter (back = the next tile) so only the pulsed harvester
feeds it."""
from board import N4, DIR_OF

D = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}


def second_pulse(router, p, ore=None):
    used = set(t for r in p.routes if r for t in r)
    harv = set(o for g in p.groups for o in g if o not in p.out)
    free_inl = [t for t in router.inl if t not in used]
    best = None
    for o in ([ore] if ore else sorted(harv, key=router.d)):
        if p.pulse and o == p.pulse:
            continue
        goals = {(o[0] + dx, o[1] + dy) for dx, dy in N4} - used - harv
        for i in free_inl:
            if i in goals:
                path = [i]
            else:
                r = router.leg(i, goals, used, {i})
                if r is None:
                    continue
                path = [i] + r[1]
            if best is None or len(path) < len(best[1]):
                best = (o, path)
    if best is None:
        return None
    o, path = best
    dirs = {}
    for k, t in enumerate(path):
        if k == 0:
            dirs[t] = router.inl[t]
        else:
            a = path[k - 1]
            dirs[t] = DIR_OF[(a[0] - t[0], a[1] - t[1])]
    split = []
    for k, t in enumerate(path):
        near = [h for h in harv if abs(h[0] - t[0]) + abs(h[1] - t[1]) == 1 and h != o]
        if not near:
            continue
        dx, dy = D[dirs[t]]
        back = (t[0] - dx, t[1] - dy)
        if (k + 1 < len(path) and path[k + 1] == back) or back == o:
            split.append(t)
    return {"ore": o, "route": path, "dirs": dirs, "split": split}
