"""PKG3_BASE + MARK + LOG (debug.report, debug.log): the bundle off (= BASE26) with the counting lines (`DL pkg3 turn` is printed in every log copy). Diagnosis only, never an upload entry."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG3_BASE, MARK, LOG))


class Player(_Base):
    pass
