from botcore import make_player
from config import merged

# v6 entry (main): strike.budget / c4.chain_repair switches (experiments/2026-11-20-v5b-transfer/plan.md changes 1-2);
# the spike axis is off (config DEFAULT); main_off.py = v4d
_Base = make_player(merged({"budget": {"on": True}, "repair": {"on": True}}))


class Player(_Base):
    """The upload check wants a literal top-level `class Player` in main.py."""
