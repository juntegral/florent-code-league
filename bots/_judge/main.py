from botcore import make_player
from config import merged

# bots/_judge, every switch off (= v4d); judge-only, never submitted
_Base = make_player(merged({}))


class Player(_Base):
    """Literal `class Player`."""
