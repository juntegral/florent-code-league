"""PKG3_NOC2 + MARK + LOG (debug.report, debug.log): package 3 with C2 (raid.pass) off: the C2 counterfactual. Diagnosis only, never an upload entry."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG3_NOC2, MARK, LOG))


class Player(_Base):
    pass
