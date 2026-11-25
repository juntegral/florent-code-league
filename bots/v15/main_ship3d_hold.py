"""SHIP3D + line.hold (hypotheses 2026-11-25 C1, dec_line) + the decision log. A switch entry; not an upload entry until
judged (experiments/2026-11-25-hyp-build)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(SHIP3D, HOLD, MARK))


class Player(_Base):
    pass
