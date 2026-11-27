"""ACT30 + MARK (v30): base26 + C3 nav.launcher, the component adopted by docs/verdict-arg12.md (argument 12, PKG3/v28). C1 raid.off and C2 raid.pass stay off."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(ACT30, MARK))


class Player(_Base):
    pass
