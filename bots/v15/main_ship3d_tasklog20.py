"""TASKLOG20 = v20 (SHIP3D + C1n + the decision log) + debug.log: the builders' V3LOG lines and one `DL task_drop` stderr line per task
end (docs/build-stateslot-2026-11-26.md). Diagnosis only, never an upload entry."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(TASKLOG20, MARK))


class Player(_Base):
    pass
