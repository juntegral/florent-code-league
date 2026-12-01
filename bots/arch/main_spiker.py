"""SPIKER archetype (docs/archetypes-2026-12-01.md): V75 with mapcfg.MAPCFG for every unit, plus the spiker behaviour of
arch.py. Local test opponent only (tools/gate.py), never an upload."""
from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403
import arch

_Base = make_map_player(make_player, as_cfg, (V75, MARK), MAPCFG)


class Player(arch.make_arch_player(_Base, "spiker")):
    pass
