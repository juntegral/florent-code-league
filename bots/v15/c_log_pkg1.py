"""PKG1 + MARK + LOG (debug.report, debug.log): the local counting copy of the P1 arm (V3LOG, V3ERR, `DL task_drop` and
`DL commit relay ...` stderr lines; docs/build-pkg1-2026-11-26.md). Diagnosis only, never an upload entry."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG1, MARK, LOG))


class Player(_Base):
    pass
