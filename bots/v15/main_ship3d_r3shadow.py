"""SHIP3D + line.relay "shadow" (R3 shadow: selection-argument-9 14.7 item 8, dec_line.relay_eval; R3S lines on stderr,
no action) + the decision log. A diagnosis entry; not an upload entry (docs/build-r3shadow-2026-11-25.md)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(SHIP3D, RELAY_SHADOW, MARK))


class Player(_Base):
    pass
