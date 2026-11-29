"""PKG4_ON3 + MARK (package 4 "코어 입구 지킴": docs/selection-argument-13.md 3, 12.10, 13, 14; docs/build-pkg4-2026-11-27.md): the upload entry of package 4 on package 3 (PKG3 + K1 + K2), for the case PKG3 is put in first (argument 13 9, 12.10 0)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG4_ON3, MARK))


class Player(_Base):
    pass
