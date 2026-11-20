"""Branch entry for tools/replay/judge.py (never submitted). Every switch is off (= v4d) up to round JUDGE_FROM; from
JUDGE_FROM + 1 the alternative JUDGE_ALT is switched on; at round JUDGE_STOP + 1 the core resigns so the game ends
(only rounds <= JUDGE_STOP are measured). The settings are read from the environment of the fcode process."""
import os

from fcode import EntityType

from botcore import make_player
from config import merged

ALT = os.environ.get("JUDGE_ALT", "none")
FROM = int(os.environ.get("JUDGE_FROM", "-1"))
STOP = int(os.environ.get("JUDGE_STOP", "100000"))
CFG = merged({})
# each alternative: the setting it turns on (paths into CFG)
ALTS = {
    "none": [],
    "local_guard": [("chain", "local_guard", True)],
    "home_clear": [("spike", "home_clear", True)],
    "narrow": [("c3", "narrow", True)],
    "audit_noidle": [("audit", "on", True), ("audit", "idle_ti", 1000000)],
    "lean": [("lean", "on", True)],
}
_Base = make_player(CFG)
_done = [False]


class Player(_Base):
    """v4d with one switch turned on after round FROM."""

    def run(self, ct):
        r = ct.get_current_round()
        if r > FROM and not _done[0]:
            for sec, key, val in ALTS[ALT]:
                CFG[sec][key] = val
            _done[0] = True
        if r > STOP:
            try:
                if ct.get_entity_type() == EntityType.CORE:
                    ct.resign("judge window over")
            except Exception:
                pass
            return
        return _Base.run(self, ct)
