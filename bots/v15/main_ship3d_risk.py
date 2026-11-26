"""SHIP3D + chain.path risk (hypotheses 2026-11-25 A2, dec_claim) + the decision log, uploaded as v18. Since the cleanup of
2026-11-26 SHIP3D = BASE26 (line.hold chain is on). A switch entry."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(SHIP3D, RISK, MARK))


class Player(_Base):
    pass
