from botcore import make_player
from config import merged

# v8 entry (c_report_off): strike.lean (experiments/2026-11-20-band-anatomy/plan.md C1); main.py and c_report.py play the same
# (lean on, c_report adds the stderr summary lines); main_off.py and c_report_off.py have lean off (= v4d)
_Base = make_player(merged({"lean": {"on": False}, "debug": {"report": True}}))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
