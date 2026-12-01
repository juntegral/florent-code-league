"""FASTECO archetype (Merch-like, docs/archetypes-2026-12-01.md): V75 with mapcfg.MAPCFG, its raids and sentinel squad
off, contested ores claimed first (claim.first + claim.contest, argument 7 arm A), more builders and Ti harvesters.
No behaviour module (arch.make_arch_player with an unknown mode plays the base). Local test opponent only, never an upload."""
from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403
import arch

FASTECO = dict(V75, **{"raid.off": False, "raid.pass": False, "raid.again": False, "raid.order": "core", "strike.mode": "off",
                       "claim.first": True, "claim.contest": True, "bots.n_max": 8, "bots.eco_n_max": 7,
                       "econ.ti_harvesters_max": 12})
_Base = make_map_player(make_player, as_cfg, (FASTECO, MARK), MAPCFG)


class Player(arch.make_arch_player(_Base, "fasteco")):
    pass
