"""SHIP3D + line.relay True (R3, the acting relay: selection-argument-9 14.5-14.7, dec_line.relay_site; R3S lines on
stderr) + the decision log (docs/build-r3active-2026-11-25.md)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(SHIP3D, RELAY, MARK))


class Player(_Base):
    pass
