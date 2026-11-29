"""V32 + MARK (v32): v31 + claim.chain_only (no harvester without a planned chain) + line.live "stack" (K1 / K2 on live lines
only) + chain.path "risk" (a planned or re-planned chain detours around known enemy spike reach). docs/build-v32-2026-11-29.md."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V32, MARK))


class Player(_Base):
    pass
