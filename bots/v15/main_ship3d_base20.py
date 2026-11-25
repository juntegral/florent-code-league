"""BASE20 = v20 exactly: SHIP3D + C1n (line.hold chain) (docs/build-b1e3fix-2026-11-25.md) + the decision log. A switch entry on the v20 base; not an upload entry until
judged."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(BASE20, MARK))


class Player(_Base):
    pass
