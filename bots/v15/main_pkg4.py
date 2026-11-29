"""PKG4 + MARK (package 4 "코어 입구 지킴": docs/selection-argument-13.md 3, 12.10, 13, 14; docs/build-pkg4-2026-11-27.md): the upload entry of the package-4 arm (BASE26 + K1 ring.cover mine_any + K2 line.relink core)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG4, MARK))


class Player(_Base):
    pass
