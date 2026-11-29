"""PKG3_NOC1 + MARK + LOG (debug.report, debug.log): package 3 with C1 (raid.off) off: the C1 counterfactual. Diagnosis only, never an upload entry."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG3_NOC1, MARK, LOG))


class Player(_Base):
    pass
