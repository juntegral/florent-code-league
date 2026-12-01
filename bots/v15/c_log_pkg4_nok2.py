"""PKG4_NOK2 + MARK + LOG (debug.report, debug.log): the local counting copy with K2 off (K1 alone) (V3LOG, V3ERR, `DL task_drop`, `DL pkg3 ...`, `DL pkg4 ...` stderr lines). Diagnosis only, never an upload entry."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG4_NOK2, MARK, LOG))


class Player(_Base):
    pass
