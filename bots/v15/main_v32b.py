"""V32B + MARK: v31 + line.live=stack + chain.path=risk (v32 without claim.chain_only)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V32B, MARK))


class Player(_Base):
    pass
