from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

# v11 entry: the first candidate (BASE + spawn.safe + salvo.reserve, section 13); c_report.py runs the same
_Base = make_player(merged(plus(FIRST)))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
