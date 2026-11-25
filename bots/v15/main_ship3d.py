"""SHIP3D: SHIP3 with deterministic seeding (params rng.seed spawn, rng.yield tile; docs/architecture-v15.md 6;
experiments/2026-11-25-v15-step45). Not an upload entry until judged."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(SHIP3D))


class Player(_Base):
    pass
