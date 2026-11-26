"""BASE20 + MARK = v20's settings (docs/build-b1e3fix-2026-11-25.md), the base of the arms built on v20 and of the upload-folder
scripts (experiments/2026-11-26-build-stateslot/mkup.py). Since the cleanup of 2026-11-26 BASE20 = BASE26: it plays as
main_base26.py. Not an upload entry (main_base26.py is)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(BASE20, MARK))


class Player(_Base):
    pass
