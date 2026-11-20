"""Line loads (how many harvesters feed each core entrance) and the choice of the harvester to pulse
(destroy and rebuild every round: a harvester gives a stack on the round it is built, docs/florent-docs.md "Output behavior")."""
from mapmem import K_CONV, K_CORE, K_HARV


class Loads:
    """For my conveyors known to this unit: the entrance each one reaches (or -1), the length to the core,
    and the harvester load (in harvesters, 1 = 2.5 Ti per round) on each entrance."""

    def __init__(self, mem):
        self.mem = mem
        self.entr = {}      # conveyor tile -> entrance tile (last conveyor before the core) or -1
        self.length = {}    # conveyor tile -> conveyor steps to the core
        self.load = {}      # entrance tile -> harvester load
        self.hacc = {}      # harvester tile -> list of acceptor tiles (conveyors or core tiles)
        self._build()

    def follow(self, j):
        mem = self.mem
        seen = []
        e = -1
        L = 0
        cur = j
        while True:
            if cur in self.entr:
                e = self.entr[cur]
                L = self.length[cur]
                break
            if cur in seen or len(seen) > 80:
                e = -1
                break
            seen.append(cur)
            d = mem.bdir[cur] - 1
            nx = mem.step(cur, d) if d >= 0 else -1
            if nx < 0:
                e = -1
                break
            if mem.bkind[nx] == K_CORE and mem.bteam[nx] == 1:
                e = cur
                L = 0
                break
            if mem.bkind[nx] == K_CONV and mem.bteam[nx] == 1:
                cur = nx
                continue
            e = -1
            break
        for k in range(len(seen) - 1, -1, -1):
            t = seen[k]
            if e < 0:
                self.entr[t] = -1
                self.length[t] = 99
            else:
                L += 1
                self.entr[t] = e
                self.length[t] = L
        return self.entr[j]

    def _build(self):
        mem = self.mem
        for j in mem.conv:
            if j not in self.entr:
                self.follow(j)
        for h in mem.harv:
            acc = self.acceptors(h)
            self.hacc[h] = acc
            if not acc:
                continue
            w = 1.0 / len(acc)
            for a in acc:
                if a in self.entr:
                    e = self.entr[a]
                    if e >= 0:
                        self.load[e] = self.load.get(e, 0.0) + w

    def acceptors(self, h):
        mem = self.mem
        out = []
        for v, d in mem.nbrs(h):
            if mem.bteam[v] != 1:
                continue
            k = mem.bkind[v]
            if k == K_CORE:
                out.append(v)
            elif k == K_CONV:
                od = mem.bdir[v] - 1
                if od >= 0 and mem.step(v, od) != h:
                    out.append(v)
        return out

    def entrance_load(self, conv_tile):
        e = self.entr.get(conv_tile, -1)
        if e < 0:
            return None
        return self.load.get(e, 0.0)


def pulse_candidates(mem, loads, cap, eidx=None, eload_b=None, reserved=15):
    """My delivered harvesters, best first: (score, steps to core, tile). Score: lost gain
    (other harvesters on the same entrance; 0 on the reserved pulse line), then distance to the core along the line."""
    out = []
    for h in mem.harv:
        acc = loads.hacc.get(h)
        if acc is None:
            acc = loads.acceptors(h)
        if not acc:
            continue
        best = None
        for a in acc:
            if mem.bkind[a] == K_CORE:
                cand = (0.0, 0)
            else:
                e = loads.entr.get(a, -1)
                if e < 0:
                    continue
                tot = loads.load.get(e, 0.0)
                k = eidx.get(e) if eidx else None
                if k is not None and eload_b is not None:
                    if eload_b[k] == reserved:
                        tot = 1.0 / len(acc)
                    else:
                        tot = max(tot, float(eload_b[k]))
                other = tot - 1.0 / len(acc)
                cand = (max(0.0, other - (cap - 4.0)), loads.length.get(a, 99))
            if best is None or cand < best:
                best = cand
        if best is None:
            continue
        out.append((best[0], best[1], h))
    out.sort()
    return out
