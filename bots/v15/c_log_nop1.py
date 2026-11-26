"""PKG1_NOP1 (P5 only) + MARK + LOG: the local counting copy of the counterfactual arm without P1 (docs/build-pkg1b-2026-11-26.md).
Diagnosis only, never an upload entry."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG1_NOP1, MARK, LOG))


class Player(_Base):
    pass
