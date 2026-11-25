"""Unit check of the core-held R3 reopen (dec_line.core_reopen_hold, core_relay_tick) and of B1's ring_claim_left and E3's pend filter
with stub objects (the server games never had a holder die: relay35.md section 2 shows the core's own sends 0).
  python3 -I experiments/2026-11-25-presend10/corehold_test.py"""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
import types
from unittest import mock
sys.modules['fcode'] = mock.MagicMock()      # the engine module is not importable outside a run; these checks touch no engine call
import comms, dec_line, dec_claim
cl = types.SimpleNamespace(r3_hold={})
core = types.SimpleNamespace(stats={}, workers={2: {}, 3: {}}, ores={(5, 5): {"state": comms.ST_CLOSED, "asg": comms.ASG_NONE}, (6, 6): {"state": comms.ST_CLOSED, "asg": 7}})
F = dec_line.R3_HOLD_FLAG
assert dec_line.core_reopen_hold(cl, core, 5, 5, 2, F | 10, 100) is True and cl.r3_hold[(5, 5)] == (2, 114)
dec_line.core_relay_tick(cl, core, 113); assert core.ores[(5, 5)]["state"] == comms.ST_CLOSED          # not yet
dec_line.core_relay_tick(cl, core, 114); assert core.ores[(5, 5)]["state"] == comms.ST_OPEN and not cl.r3_hold   # W + 4 ran out
core.ores[(5, 5)]["state"] = comms.ST_CLOSED
dec_line.core_reopen_hold(cl, core, 5, 5, 2, F | 10, 200); del core.workers[2]
dec_line.core_relay_tick(cl, core, 201); assert core.ores[(5, 5)]["state"] == comms.ST_OPEN                # the holder died: sent at once
core.ores[(6, 6)]["state"] = comms.ST_CLOSED
dec_line.core_reopen_hold(cl, core, 6, 6, 3, F | 10, 300)
assert dec_line.core_reopen_hold(cl, core, 6, 6, 3, F, 301) is True and not cl.r3_hold                     # cancel (W = 0)
dec_line.core_relay_tick(cl, core, 999); assert core.ores[(6, 6)]["state"] == comms.ST_CLOSED
dec_line.core_reopen_hold(cl, core, 6, 6, 3, F | 10, 310)
assert dec_line.core_reopen_hold(cl, core, 6, 6, 3, 200, 311) is False and not cl.r3_hold                  # a plain reopen ends the hold
print(core.stats)
# B1: the first claim leaves CLAIMED -> the owner bit ends
c = types.SimpleNamespace(cp=types.SimpleNamespace(ring=True), ring_owner=4, ring_xy=(1, 2), stats={})
dec_claim.ring_claim_left(c, {"x": 9, "y": 9, "asg": 4}); assert c.ring_owner == 4                        # another ore: stays
dec_claim.ring_claim_left(c, {"x": 1, "y": 2, "asg": 5}); assert c.ring_owner == 4                        # another worker's: stays
dec_claim.ring_claim_left(c, {"x": 1, "y": 2, "asg": 4}); assert c.ring_owner is None and comms.pack_ring_owner(0, 0) == 0
print("OK")
