"""SHIP3D + defense.sentinel_first (hypotheses 2026-11-25 A4+C5, defend) + the decision log. A switch entry; not an
upload entry until judged (experiments/2026-11-25-hyp-build)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(SHIP3D, SENTINEL, MARK))


class Player(_Base):
    pass
