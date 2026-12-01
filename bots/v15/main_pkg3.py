"""PKG3 + MARK (package 3 "공격 가시": docs/selection-argument-12.md 3, 12.10, 13; docs/build-pkg3-2026-11-27.md): the upload
entry of the package-3 arm (BASE26 + C1 raid.off + C2 raid.pass + C3 nav.launcher)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(PKG3, MARK))


class Player(_Base):
    pass
