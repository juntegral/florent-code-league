"""R1 counts, step 0: make the print-only diagnostic copy. It is the relay-diag copy (experiments/2026-11-25-relay-diag/instrument.py,
`up15/ship3d_log` + log lines) plus four flags on the per-turn BR line: sq (in squad, phase >= GO), eco, pul (pulser), cull
(cull list). Only print additions; no decision reads them. Fidelity is checked by run.py (branch.fidelity first_divergence None).
  python3 -I experiments/2026-11-25-r1-counts/instrument2.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-relay-diag"))
import instrument  # noqa: E402

SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad"
DST = os.path.join(SCR, "r1counts", "bot")
instrument.DST = DST
instrument.main()
p = os.path.join(DST, "builder.py")
s = open(p).read()
old = "            self.ev('BR %s t=%s ld=%s' % (getattr(self, '_br', '?'),"
new = ("            _fl = ' sq=%d eco=%d pul=%d cull=%d' % (int(bool(self.num is not None and (self.sq[\"mask\"] >> self.num) & 1 and self.head[6] >= comms.PH_GO)),"
       " int(bool(self.eco)), int(self.num is not None and self.num in self.ctrl[\"pulsers\"]), int(self.num is not None and self.num in self.ctrl[\"cull\"]))\n"
       "            self.ev('BR %s t=%s ld=%s' % (getattr(self, '_br', '?'),")
assert s.count(old) == 1
s = s.replace(old, new)
old2 = "if _l is not None else '-'))\n"
assert s.count(old2) == 1, s.count(old2)
s = s.replace(old2, "if _l is not None else '-') + _fl)\n")
open(p, "w").write(s)
print("flags added")
