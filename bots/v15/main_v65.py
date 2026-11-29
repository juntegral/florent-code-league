"""V65 + MARK: v60 + cpu.hard_us 6000 (a walk gives way past 6 ms of the turn; docs/build-v65-cpu-2026-11-29.md)."""
from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_map_player(make_player, as_cfg, (V65, MARK), MAPCFG)


class Player(_Base):
    pass
