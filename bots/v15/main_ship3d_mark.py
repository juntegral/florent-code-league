"""SHIP3D + the decision log (MARK): the base arm of argument 8 (docs/selection-argument-8.md 13 R6). SHIP3D is SHIP3 with deterministic seeding (params rng.seed spawn, rng.yield tile; docs/architecture-v15.md 6;
experiments/2026-11-25-v15-step45). Not an upload entry until judged."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(SHIP3D, MARK))


class Player(_Base):
    pass
