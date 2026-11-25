"""Threat bot (never submit), variant of spike_mine.py: "a spike beside every new harvester" (the shape of the scene in
docs/hypotheses-2026-11-25.md 0 item 4: a spike stands beside a harvester of ours after it is built; no number of that
team is copied). Everything as spike_mine.py, except that the attackers (roles 1 and 2) first go for an enemy harvester
they see that has no spike of theirs beside it, and build a spike on a free tile beside it (Chebyshev 1, R-SPK-01:
the spike strikes its 8 neighbours; never on the 4x4 block around the enemy core, R-SPK-02, can_build_spike checks it).
Then the plain behaviour. Made for the local scenes of the hypothesis switches (experiments/2026-11-25-hyp-build)."""
from fcode import EntityType

from spike_mine import DIRS, Player as _Base


class Player(_Base):
    def extra(self, ct, pos):
        me = ct.get_team()
        mine = set()
        harv = []
        for b in ct.get_nearby_buildings():
            p = ct.get_position(b)
            et = ct.get_entity_type(b)
            if ct.get_team(b) == me:
                if et == EntityType.SPIKE:
                    mine.add((p.x, p.y))
            elif et == EntityType.HARVESTER:
                harv.append(p)
        for p in sorted(harv, key=lambda q: abs(q.x - pos.x) + abs(q.y - pos.y)):
            if any(abs(p.x - s[0]) <= 1 and abs(p.y - s[1]) <= 1 for s in mine):
                continue
            for d in DIRS:
                q = pos.add(d)
                if abs(q.x - p.x) <= 1 and abs(q.y - p.y) <= 1 and ct.can_build_spike(q):
                    ct.build_spike(q)
                    self.spikes += 1
                    self.my_spikes.append(q)
                    self.cut_targets.append(p)
                    return True
            self.step_to(ct, p)
            return True
        return False
