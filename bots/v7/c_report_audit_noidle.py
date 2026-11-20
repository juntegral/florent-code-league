from botcore import make_player
from config import merged

# diagnosis only (experiments/2026-11-20-v7-local): econ.audit without the "more builders when titanium is idle" part
_Base = make_player(merged({"audit": {"on": True, "idle_ti": 1000000}, "debug": {"report": True}}))


class Player(_Base):
    """Diagnosis entry, as a literal `class Player`."""
