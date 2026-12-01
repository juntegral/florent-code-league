"""End tour for the third tiebreak (stored Ti): the count-only harvesters (built after the core intake is capped, they
deliver nothing) move to the last rounds, and the tour builder destroys, on its way, every own belt whose stacks can no
longer reach the core (rules: R-SCALE-01 one team-wide scale, R-DES-01 destroy is free and the share drops at once, also
after a step in the same round, probe P-RM1; R-TIE-01/02 collected = delivered, harvesters count any). A stack on a
belt of chain distance d at the end of round t is delivered in round t + d (local base: (0,12) d=2, stack there at the
end of r97, delivered r99), so destroying a belt of distance d during round t loses nothing when t - 1 + d > 999 + M
(M = safety margin).

Library: layout(dec, team, core, r) -> belts {tile: (kind, dir)} alive at round r and their chain distance;
sim(...) plays a tour on that layout and returns ops (race_sched format) and the cost of each harvester."""
import math
import plan as P

DV = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}
BASE = {'conveyor': 3, 'splitter': 6, 'barrier': 3, 'mine': 6, 'harvester': 20, 'launcher': 20, 'spike': 20,
        'builder_bot': 30, 'gunner': 20, 'sentinel': 30}
SHARE = {'conveyor': 1, 'splitter': 1, 'barrier': 1, 'mine': 1, 'harvester': 5, 'launcher': 10, 'spike': 10,
         'builder_bot': 20, 'gunner': 20, 'sentinel': 20}


def alive(dec, team, r):
    return [e for e in dec['lifetimes'] if e['team'] == team and e['kind'] != 'core' and e['born'] <= r
            and (e['died'] is None or e['died'] > r)]


def layout(dec, team, core, r):
    foot = {(core[0] + i, core[1] + j) for i in (0, 1) for j in (0, 1)}
    belts = {(e['x'], e['y']): (e['kind'], e['dir']) for e in alive(dec, team, r) if e['kind'] in ('conveyor', 'splitter')}

    def outs(p):
        kind, dr = belts[p]
        dx, dy = DV[dr]
        if kind == 'conveyor':
            return [(p[0] + dx, p[1] + dy)]
        return [(p[0] + dx, p[1] + dy), (p[0] + dy, p[1] + dx), (p[0] - dy, p[1] - dx)]

    dist = {}

    def chain(p, seen=()):
        if p in dist:
            return dist[p]
        if p in seen:
            return 10 ** 6
        best = 10 ** 6
        for q in outs(p):
            if q in foot:
                best = 1
            elif q in belts:
                best = min(best, 1 + chain(q, seen + (p,)))
        dist[p] = best
        return best

    for p in belts:
        chain(p)
    return belts, dist


def scale_at(dec, team, r, skip_ids=()):
    """The team's cost scale (percent) at the start of round r from the lifetimes (entities born before r, alive)."""
    s = 100
    for e in dec['lifetimes']:
        if e['team'] != team or e['kind'] == 'core' or e['id'] in skip_ids:
            continue
        if e['born'] < r and (e['died'] is None or e['died'] >= r):
            s += SHARE[e['kind']]
    return s


def sim(board, start, t0, targets, belts, dist, scale0, margin=1, last=999, blocked=()):
    """Tour from `start`, first op at round t0: each round destroy every adjacent belt with t - 1 + d > last + margin
    (free, also after a step), then build the next target if a stand is reached, else step toward it. `scale0`: the
    scale before the tour (no tour harvesters, no destroys). Returns (ops, costs, destroyed, end round)."""
    ops, costs, gone = [], [], set()
    p, t = start, t0
    blk = set(blocked)
    scale = scale0
    i = 0
    while i < len(targets) and t <= last:
        x, y = targets[i]

        def kill():
            nonlocal scale
            for dx, dy in P.D4:
                q = (p[0] + dx, p[1] + dy)
                if q in belts and q not in gone and t - 1 + dist[q] > last + margin:
                    gone.add(q)
                    ops.append(("d", t, q[0], q[1]))
                    scale -= SHARE[belts[q][0]]
        kill()
        if abs(p[0] - x) + abs(p[1] - y) == 1:
            ops.append(("b", t, "harvester", x, y, None))
            costs.append(math.floor(BASE['harvester'] * scale / 100))
            scale += SHARE['harvester']
            blk.add((x, y))
            i += 1
            t += 1
            continue
        stands = {(x + dx, y + dy) for dx, dy in P.D4}
        stands = {s for s in stands if board.passable(s, 0) and s not in blk}
        path = _path(board, p, stands, blk)
        if path is None:
            raise ValueError("no path to %s from %s" % ((x, y), p))
        p = path[0]
        ops.append(("m", t, p[0], p[1]))
        kill()
        t += 1
    return ops, costs, gone, t


def _path(board, a, goals, blk):
    if a in goals:
        return []
    prev = {a: None}
    q = [a]
    i = 0
    while i < len(q):
        c = q[i]
        i += 1
        for dx, dy in P.D4:
            n = (c[0] + dx, c[1] + dy)
            if n in prev or n in blk or not board.passable(n, 0):
                continue
            prev[n] = c
            if n in goals:
                out = [n]
                while prev[out[-1]] != a:
                    out.append(prev[out[-1]])
                return out[::-1]
            q.append(n)
    return None
