"""PKG1 = BASE26 + line.relay "act" (package 1, part P1: docs/selection-argument-10.md 14, docs/build-pkg1-2026-11-26.md) + the
decision log: the upload entry of the P1 arm."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG1, MARK))


class Player(_Base):
    pass
