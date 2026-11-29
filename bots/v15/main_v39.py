"""V39 + MARK: v38 + volt.retry/volt.keep + line.live_volt; ring.cover_volt off (docs/build-v39-2026-11-29.md)."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(V39, MARK))


class Player(_Base):
    pass
