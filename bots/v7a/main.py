from botcore import make_player
from config import merged

# v7a: v4d + econ.audit (reconnect, retake, heal/clear entrances) without extra builders when titanium idles; defaults hold it
_Base = make_player(merged({}))


class Player(_Base):
    """Submission entry, as a literal `class Player`."""
