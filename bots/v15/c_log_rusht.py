"""RUSHT + MARK: a local test rusher (v33x with an early sentinel squad) (debug.mark DL lines only). Test opponent only, never an upload entry."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(RUSHT, MARK))


class Player(_Base):
    pass
