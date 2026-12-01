"""Unit tests of package 4 (docs/selection-argument-13.md 12.10 3, 4, 11; docs/build-pkg4-2026-11-27.md): the K alert bits
of the S_NEWNUM slot, HomeState's cover targets (K1) and lost-tile record (K2) on a fake core controller, and the settings'
value rules. The bot modules need the fcode package (the repo's .venv); without it the tests are skipped.
From the repo root:  python3 -I -m unittest discover -s loop/tests -t ."""
import glob
import os
import sys
import unittest

from loop.tests.helpers import REPO

BOT = os.path.join(REPO, "bots", "v15")
for sp in glob.glob(os.path.join(REPO, ".venv", "lib", "python3*", "site-packages")):
    if sp not in sys.path:
        sys.path.append(sp)
try:
    import fcode  # noqa: F401
    HAVE = True
except ImportError:
    HAVE = False
if HAVE and BOT not in sys.path:
    sys.path.insert(0, BOT)


@unittest.skipUnless(HAVE, "fcode not importable")
class TestKBits(unittest.TestCase):
    def test_round_trip_and_free_bits(self):
        import comms
        for kind, d in ((comms.KA_NONE, 0), (comms.KA_COVER, 0), (comms.KA_RELINK, 0), (comms.KA_RELINK, 1),
                        (comms.KA_RELINK, 2), (comms.KA_RELINK, 3)):
            v = comms.pack_kalert(kind, d)
            self.assertEqual(comms.unpack_kalert(v), (kind, d))
            # bits 8-11 only: the worker number (0-5), the spawn's 6-7, the raid word (21-25), chain.ring (26-29) untouched
            self.assertEqual(v & ~(0xF << 8), 0)
            full = v | 63 | comms.pack_raid(1, 7, 1) | comms.pack_ring_owner(7, 1)
            self.assertEqual(comms.unpack_kalert(full), (kind, d))
            self.assertEqual(full & 63, 63)
            self.assertEqual(comms.unpack_raid(full), (1, 7, 1))
            self.assertEqual(comms.unpack_ring_owner(full), (7, 1))
        self.assertEqual(comms.unpack_kalert(63 | comms.pack_raid(1, 3, 0)), (comms.KA_NONE, 0))


@unittest.skipUnless(HAVE, "fcode not importable")
class TestValues(unittest.TestCase):
    def test_values(self):
        import params
        import entries
        self.assertEqual(params.as_cfg(entries.PKG4)["ring"]["cover"], "mine_any")
        self.assertEqual(params.as_cfg(entries.PKG4)["line"]["relink"], "core")
        self.assertIs(params.as_cfg(entries.BASE26)["ring"]["cover"], False)
        self.assertEqual(params.as_cfg(entries.PKG4_ON3)["raid"]["off"], True)
        for bad in ({"ring.cover": True}, {"ring.cover": "mine"}, {"line.relink": True}, {"line.relink": 1},
                    {"ring.cover": "mine_any", "home.sense": False}):
            with self.assertRaises(ValueError):
                params.as_cfg(bad)
        import dec_line
        p = dec_line.bind(params.as_cfg(entries.PKG4))
        self.assertTrue(p.cover and p.relink and p.kon)
        p = dec_line.bind(params.as_cfg(entries.BASE26))
        self.assertFalse(p.cover or p.relink or p.kon)


class _Core:
    def __init__(self, cx, cy, W, H):
        self.cx, self.cy, self.W, self.H, self.eco = cx, cy, W, H, False
        self.workers = {}


class _CT:
    """A fake core controller: buildings {id: (x, y, EntityType, team, Direction or None, stored ResourceType or None)},
    every tile in vision, walls none."""

    def __init__(self, bld):
        self.bld = bld

    def get_team(self, b=None):
        from fcode import Team
        if b is None:
            return Team.A
        return Team.A if self.bld[b][3] == 1 else Team.B

    def get_nearby_buildings(self):
        return list(self.bld)

    def get_position(self, b=None):
        from fcode import Position
        return Position(self.bld[b][0], self.bld[b][1])

    def get_entity_type(self, b=None):
        return self.bld[b][2]

    def get_max_hp(self, b):
        return 20

    def get_hp(self, b):
        return 20

    def get_direction(self, b):
        return self.bld[b][4]

    def get_tile_env(self, p):
        from fcode import Environment
        return Environment.EMPTY

    def get_stored_resource(self, b):
        return self.bld[b][5]

    def is_in_vision(self, p):
        return True

    def get_nearby_units(self):
        return []


@unittest.skipUnless(HAVE, "fcode not importable")
class TestHomeK(unittest.TestCase):
    def hs(self):
        import params
        import entries
        import world_home
        core = _Core(10, 10, 30, 30)
        hs = world_home.HomeState(core, params.as_cfg(entries.PKG4))
        hs.cov_on = True
        hs.rel_on = True
        return core, hs

    def line(self, extra=None, conv8=True, harv=True):
        from fcode import Direction, EntityType, ResourceType
        S = Direction.SOUTH
        b = {1: (10, 9, EntityType.CONVEYOR, 1, S, ResourceType.TITANIUM)}      # the entrance conveyor into the core
        if conv8:
            b[2] = (10, 8, EntityType.CONVEYOR, 1, S, None)
        if harv:
            b[3] = (10, 7, EntityType.HARVESTER, 1, None, None)
        b.update(extra or {})
        return b

    def test_cover_targets(self):
        from fcode import EntityType
        core, hs = self.hs()
        hs.update(core, _CT(self.line()), 5)
        self.assertEqual(hs.deliv, {(10, 9), (10, 8), (10, 7)})
        tg = hs.cover_targets
        # Chebyshev 2 of the block (10..11, 10..11) and beside a delivering tile: row y = 8 (x 8..13) minus the conveyor
        self.assertEqual(set(tg), {(9, 8), (11, 8)})
        self.assertEqual(tg[(9, 8)], 3)
        # an enemy spike beside (9, 8) takes it out (I8 H2); my mine on (11, 8) too (a building to me, R-MIN-11)
        core, hs = self.hs()
        hs.update(core, _CT(self.line({7: (8, 8, EntityType.SPIKE, 2, None, None),
                                       8: (11, 8, EntityType.MINE, 1, None, None)})), 5)
        self.assertEqual(hs.cover_targets, {})
        self.assertEqual(hs.cover_why.get((9, 8)), "spiked")
        self.assertIn((11, 8), hs.cov_mines)

    def test_no_titanium_no_target(self):
        from fcode import Direction, EntityType
        core, hs = self.hs()
        b = self.line()
        b[1] = (10, 9, EntityType.CONVEYOR, 1, Direction.SOUTH, None)          # nothing on the entrance conveyor
        hs.update(core, _CT(b), 5)
        self.assertEqual(hs.cover_targets, {})
        core, hs = self.hs()
        hs.update(core, _CT(self.line()), 5)
        hs.update(core, _CT(b), 6)                                               # within FLOW_WINDOW: still delivering
        self.assertEqual(set(hs.cover_targets), {(9, 8), (11, 8)})
        for r in (7, 8, 9):
            hs.update(core, _CT(b), r)
        self.assertEqual(hs.cover_targets, {})

    def test_relink_lost_and_ends(self):
        from fcode import EntityType
        core, hs = self.hs()
        hs.update(core, _CT(self.line()), 5)
        spike = {9: (11, 7, EntityType.SPIKE, 2, None, None)}
        hs.update(core, _CT(self.line(spike, conv8=False)), 6)                   # (10, 8) lost beside the spike
        self.assertIn((10, 8), hs.relink_lost)
        e = hs.relink_lost[(10, 8)]
        self.assertEqual(e["d"], 2)                                              # SOUTH
        self.assertEqual(e["feeders"], {(10, 7)})
        self.assertEqual(hs.relink_live((10, 8), hs.mine_at), (10, 7))
        hs.update(core, _CT(self.line(conv8=False)), 7)                          # the spike gone: still lost, live upstream
        self.assertIn((10, 8), hs.relink_lost)
        hs.update(core, _CT(self.line(conv8=True)), 8)                           # re-laid: done
        self.assertNotIn((10, 8), hs.relink_lost)
        self.assertEqual([(xy, w) for xy, w, _ in hs.relink_ends], [((10, 8), "done")])
        # the upstream harvester gone too: gone
        core, hs = self.hs()
        hs.update(core, _CT(self.line()), 5)
        hs.update(core, _CT(self.line(spike, conv8=False)), 6)
        hs.update(core, _CT(self.line(conv8=False, harv=False)), 7)
        self.assertEqual([(xy, w) for xy, w, _ in hs.relink_ends], [((10, 8), "gone")])

    def test_off_computes_nothing(self):
        import params
        import entries
        import world_home
        core = _Core(10, 10, 30, 30)
        hs = world_home.HomeState(core, params.as_cfg(entries.BASE26))
        hs.update(core, _CT(self.line()), 5)
        self.assertEqual((hs.cover_targets, hs.relink_lost, hs.deliv, hs.ring2), ({}, {}, set(), None))


if __name__ == "__main__":
    unittest.main()
