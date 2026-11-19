"""Local sparring probe (not a competition bot; never submit): bots/_probe/rush.py with RUSH_K = 6.
Kept as its own file because `fcode run` cannot pass environment variables per bot, and the referee's
opponent pool names bots by path. Same behaviour as `RUSH_K=6 ... bots/_probe/rush.py`."""
import os

os.environ["RUSH_K"] = "6"

from rush import Player  # noqa: E402,F401
