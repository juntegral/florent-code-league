from botcore import make_player
from config import merged

# v7 entry (main): econ.audit / c4.chain_repair / core.rush_defense switches (experiments/2026-11-20-v7-diag);
# the spike axis is off (config DEFAULT); main_off.py = v4d
_Base = make_player(merged({"audit": {"on": True}, "repair": {"on": True}, "rush": {"on": True}}))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
