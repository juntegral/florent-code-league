from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

# development only (architecture 12 F8): v14's diagnosis "duel2 off" (bots/v13/c_log_noduel2.py) by its old name, laid on
# by params.as_cfg as line.duel.in_vision = v10, out_vision = clocked, guard = on
_Base = make_player(as_cfg(SHIP, NODUEL2, LOG))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
