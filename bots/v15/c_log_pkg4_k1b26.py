"""PKG4_K1B26 + MARK + LOG (debug.report, debug.log): the local counting copy of the (ㄱ) arm (BASE26 + K1, argument 13 12.1) (V3LOG, V3ERR, `DL task_drop`, `DL pkg3 ...`, `DL pkg4 ...` stderr lines). Diagnosis only, never an upload entry."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG4_K1B26, MARK, LOG))


class Player(_Base):
    pass
