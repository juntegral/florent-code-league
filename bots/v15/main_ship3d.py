"""SHIP3D = BASE26 since the cleanup of 2026-11-26 (it was SHIP3 with deterministic seeding, params rng.seed spawn, rng.yield tile;
docs/architecture-v15.md 6; experiments/2026-11-25-v15-step45): the base without the decision log (loop/selfplay_filter.py's
usage example). Not an upload entry."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(SHIP3D))


class Player(_Base):
    pass
