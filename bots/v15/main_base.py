from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

# the params defaults without the decision log = BASE26 minus MARK (it was v13 SHIP3 until the cleanup of 2026-11-26: the baked-in
# values rng.seed spawn / rng.yield tile / line.hold chain are on now); the loop docs' base example, not an upload entry
_Base = make_player(as_cfg(SHIP))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
