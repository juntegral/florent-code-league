"""V95 + MARK: v75 + mines.raid (docs/build-v95-clankers-mines-2026-12-01.md)."""
from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_map_player(make_player, as_cfg, (V95, MARK), MAPCFG)


class Player(_Base):
    pass
