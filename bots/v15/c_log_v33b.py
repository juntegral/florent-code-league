"""V33B + MARK + LOG (debug.report, debug.log): the local counting copy of v33b (V3 report lines, `DL ...` stderr lines). Diagnosis only, never an upload entry."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V33B, MARK, LOG))


class Player(_Base):
    pass
