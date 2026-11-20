from botcore import make_player
from config import merged

# diagnosis only: v5 with v3's economy-map pulse settings (keep_ti 20, start_slack 0)
_Base = make_player(merged({"eco_mode": {"keep_ti": 20, "start_slack": 0}, "debug": {"report": True}}))


class Player(_Base):
    """Diagnosis entry, as a literal `class Player`."""
