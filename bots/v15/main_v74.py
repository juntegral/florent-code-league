"""V74 + MARK: v65 + end.dump, the endgame harvester dump (docs/build-v74-endgame-harvesters-2026-11-30.md)."""
from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_map_player(make_player, as_cfg, (V74, MARK), MAPCFG)


class Player(_Base):
    pass
