"""v20 = BASE26 + the decision log. Uploaded as v20 (SHIP3D + line.hold "chain" + MARK, tree e24130f); since the cleanup of
2026-11-26 line.hold chain is plain code, so this entry plays as main_base26.py (docs/build-r1clean-2026-11-26.md)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(BASE26, MARK))


class Player(_Base):
    pass
