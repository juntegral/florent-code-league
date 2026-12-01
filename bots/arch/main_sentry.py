"""SENTRY archetype (docs/archetypes-2026-12-01.md): V75 with mapcfg.MAPCFG for every unit, plus the sentry behaviour of
arch.py. Local test opponent only (tools/gate.py), never an upload."""
from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403
import arch

# the economy under the archetype: V75 without its sentinel squad, finish and anti-turretless plan (the archetype's own
# raiders / runners are its offence; Clankers builds no sentinel or gunner, entries.CLXT; TF's sentinels are its runners')
ARCH_ECO = dict(V75, **{"strike.depart_volt": 100000, "strike.finish": False, "tl.plan": False})
_Base = make_map_player(make_player, as_cfg, (ARCH_ECO, MARK), MAPCFG)


class Player(arch.make_arch_player(_Base, "sentry")):
    pass
