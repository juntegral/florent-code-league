"""SHIP3D + the decision log (MARK): uploaded as v15 and v19, the base arm of argument 8 (docs/selection-argument-8.md 13 R6), when
line.hold was off. Since the cleanup of 2026-11-26 SHIP3D = BASE26 and line.hold chain is plain code, so this entry plays as
main_base26.py; the uploaded trees are in git history (v15: see ops/our_versions.json). Not an upload entry."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(SHIP3D, MARK))


class Player(_Base):
    pass
