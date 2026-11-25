"""SHIP3D + strike.depart fold (hypotheses 2026-11-25 E3+A3, dec_strike) + the decision log. A switch entry; not an
upload entry until judged (experiments/2026-11-25-hyp-build)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(SHIP3D, FOLD, MARK))


class Player(_Base):
    pass
