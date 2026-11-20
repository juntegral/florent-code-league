from botcore import make_player
from config import merged

# v9 entry (graph arm + report + log): chain protection arms (chainguard.py, experiments/2026-11-20-v9-local/predictions.md); main.py,
# main_graph.py and c_report.py play the graph arm; main_local.py the graph-free arm; main_off.py neither (= v4d)
_Base = make_player(merged({"chain": {"cut_aware": True}, "debug": {"report": True, "log": True}}))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
