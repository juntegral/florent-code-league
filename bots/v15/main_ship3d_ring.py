"""SHIP3D + chain.ring (hypotheses 2026-11-25 B1+E4, dec_claim) + the decision log: the first form of B1, uploaded as v17 and v21
(v21 with the fix; docs/build-b1e3fix-2026-11-25.md). Since the cleanup of 2026-11-26 SHIP3D = BASE26 (line.hold chain is on).
A switch entry; use main_ship3d_ring20.py for the arm on the v20 base."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(SHIP3D, RING, MARK))


class Player(_Base):
    pass
