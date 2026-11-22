from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# v13 upload entry: SHIP3 = v12 SHIP2 + line.duel3 (docs/decisions.md 2026-11-22 07:xx)
_Base = make_player(merged(plus(SHIP3, REPORT)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
