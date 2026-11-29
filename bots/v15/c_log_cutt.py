"""CUTT + MARK: a local test line cutter (v39 with a spawned raider, nearest-the-core spikes first) (debug.mark DL lines only). Test opponent only, never an upload entry."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(CUTT, MARK))


class Player(_Base):
    pass
