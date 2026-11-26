"""PKG2_NOM1 + MARK (package 2 with M1 off): a counterfactual entry (diagnosis, never uploaded)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG2_NOM1, MARK))


class Player(_Base):
    pass
