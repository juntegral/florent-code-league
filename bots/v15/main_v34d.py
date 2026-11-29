"""V34D + MARK: v33x + defense.rush (anti-sentinel-rush: spikes beside, builder attacks, promise slot) + defense.sentinel_first."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V34D, MARK))


class Player(_Base):
    pass
