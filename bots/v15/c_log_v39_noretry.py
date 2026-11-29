"""V39 + {"volt.retry": (100, 60, 3), "volt.keep": 0} + MARK + LOG: v39 ablation copy (one switch back to v38), local diagnosis only, never an upload entry."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V39, {"volt.retry": (100, 60, 3), "volt.keep": 0}, MARK, LOG))


class Player(_Base):
    pass
