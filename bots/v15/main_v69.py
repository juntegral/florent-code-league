"""V69 + MARK: v65 + tl.plan, the anti-turretless plan (docs/build-v69-anticlankers-2026-11-30.md)."""
from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_map_player(make_player, as_cfg, (V69, MARK), MAPCFG)


class Player(_Base):
    pass
