"""Make the debug copy used for tie_truth_dbg6.txt: a RAID.tie mark (every near-tied spot, its score and raid_reroute
key) at each pick with more than one spot in the band. Scratch only, never uploaded.
  python3 -I dbg_patch.py BOT_DIR   (a copy of bots/v16)"""
import os
import sys

p = os.path.join(sys.argv[1], "raid.py")
s = open(p).read()
old = '''            if best != d0:
                second = d0
                rr_note = (d0, k0, kb)'''
new = old + '''
            if rj is None or rj["t"] != best:
                self.mark(ct, "RAID.tie", len(tied), [(m.xy(x[1]), x[0], self.raid_reroute(x[1], ec, r)) for x in tied[:RR_TIES]])'''
assert old in s
open(p, "w").write(s.replace(old, new))
