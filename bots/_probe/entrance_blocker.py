"""Threat bot (never submit): entrance_blocker, the shape of the Lorem Ipsum loss (experiments/2026-11-20-v7-diag/
diagnosis.md 1): one builder walks to the enemy core, attacks the enemy conveyor on a tile beside the core (2 damage a
hit, R-ATK-02) until it is gone and puts a barrier on that tile, then the next, until every entrance tile is walled;
the rest is siege_drain's economy and core healers (no spikes, no turrets). A variant of siege_drain.py; not a team copy."""
from fcode import EntityType, Position

from siege_drain import Player as _Base, cheb_core


class Player(_Base):
    SPIKES = False
    TURRETS = False

    def builder(self, ct, me):
        if self.home is not None and self.role == 2 and ct.get_current_round() >= 10:
            self.see(ct)
            return self.block(ct, me)
        return super().builder(ct, me)

    def block(self, ct, me):
        e = self.guesses[0]
        for b in ct.get_nearby_buildings():
            if ct.get_entity_type(b) == EntityType.CORE and ct.get_team(b) != me:
                e = self.guesses[0] = ct.get_position(b)
        ent = [(e.x + dx, e.y + dy) for dx, dy in ((0, -1), (1, -1), (2, 0), (2, 1), (0, 2), (1, 2), (-1, 0), (-1, 1))]
        pos = ct.get_position()
        best = None
        for t in ent:
            P = Position(t[0], t[1])
            if not (0 <= P.x < ct.get_map_width() and 0 <= P.y < ct.get_map_height()) or not ct.is_in_vision(P):
                continue
            b = ct.get_tile_building_id(P)
            if b is not None and ct.get_team(b) == me:
                continue        # already walled (my barrier)
            k = 0 if b is not None else 1      # an enemy conveyor first, then an empty entrance tile
            d = abs(t[0] - pos.x) + abs(t[1] - pos.y)
            if best is None or (k, d) < best[0]:
                best = ((k, d), t, b)
        if best is None:
            if cheb_core(pos.x, pos.y, e) > 2:
                self.step_to(ct, set((e.x + dx, e.y + dy) for dx in range(-2, 4) for dy in range(-2, 4)))
            return
        t, b = best[1], best[2]

        def act(q):
            if b is not None:
                if ct.can_fire(q):
                    ct.fire(q)
            elif ct.can_build_barrier(q) and ct.get_global_resources() >= ct.get_barrier_cost():
                ct.build_barrier(q)
        self.beside(ct, t, act)
