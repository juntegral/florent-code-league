"""BASE26 + the decision log = v20's play after the cleanup of 2026-11-26 (docs/cleanup-r1-2026-11-26.md,
docs/build-r1clean-2026-11-26.md): the new base version's upload entry. BASE26 is the params defaults; the four values v20 set
apart from SHIP3 (rng.seed spawn, rng.yield tile, line.hold chain, line.duel.in_vision clocked) are plain code now."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(BASE26, MARK))


class Player(_Base):
    pass
