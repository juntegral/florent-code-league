"""PKG2 + MARK (package 2 "가시 막기": docs/selection-argument-11.md 3, 8, 12, 13; docs/build-pkg2-2026-11-26.md): the
upload entry of the package-2 arm (P5 + M1 chain.ring "mine" + M2 claim.rekill "open")."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG2, MARK))


class Player(_Base):
    pass
