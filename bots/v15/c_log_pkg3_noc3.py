"""PKG3_NOC3 + MARK + LOG (debug.report, debug.log): package 3 with C3 (nav.launcher) off: the C3 counterfactual. Diagnosis only, never an upload entry."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG3_NOC3, MARK, LOG))


class Player(_Base):
    pass
