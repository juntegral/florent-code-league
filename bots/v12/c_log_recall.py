from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# development only (scene games, experiments/2026-11-21-v12-local): FIRST, RECALL plus the event log (no diagnosis-1 events)
_Base = make_player(merged(plus(FIRST, RECALL, LOG)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
