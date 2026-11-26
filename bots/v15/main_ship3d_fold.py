"""SHIP3D + strike.depart fold (hypotheses 2026-11-25 E3+A3, dec_strike) + the decision log, uploaded as v22. Since the cleanup of
2026-11-26 SHIP3D = BASE26 (line.hold chain is on). A switch entry; use main_ship3d_fold20.py for the arm on the v20 base."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(SHIP3D, FOLD, MARK))


class Player(_Base):
    pass
