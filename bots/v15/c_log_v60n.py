"""V60 + MARK + LOG without any per-map override (an empty MAPCFG): the local reference copy for the per-map A/B (never uploaded)."""
from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_map_player(make_player, as_cfg, (V60, MARK, LOG), {})


class Player(_Base):
    pass
