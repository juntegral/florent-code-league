from botcore import make_player
from config import merged

# diagnosis only (experiments/2026-11-20-v5-diag): v4a's economy-map changes on every economy map, one switched off
_Base = make_player(merged({"eco": {"v4_script_only": False, "conv_first": False}, "debug": {"report": True}}))


class Player(_Base):
    """Diagnosis entry, as a literal `class Player`."""
