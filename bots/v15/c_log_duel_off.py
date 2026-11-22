from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

# diagnosis only, never the default (architecture 12 F8): SHIP3 with no duel in the core's vision and no guard step
# (line.duel.in_vision = off, guard = off, out_vision = clocked)
_Base = make_player(as_cfg(SHIP, DUEL_CLEAN_OFF, LOG))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
