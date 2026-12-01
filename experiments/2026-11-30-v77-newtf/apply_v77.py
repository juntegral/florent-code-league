"""Write the v77 seats into bots/v15/race_sched_data.py (docs/build-v77-new-tf-2026-11-30.md): inari / oresund both seats
= the new TF's orders (extract_all.py data of the server games vs the new TF), gotland both seats = got_d3q400_50.py
(mkgot.py: TF's seat-B order, seat A its point mirror, idle builders die after their last op, pulses from r400 as one
budgeted pulse keep 50). The header keeps the old lines and adds the v77 ones.
  python3 -I apply_v77.py INARI_A.py INARI_B.py ORESUND_A.py ORESUND_B.py GOT.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-v62-race-opt"))
from evalsched import load_scheds  # noqa: E402
P = os.path.join(ROOT, "bots", "v15", "race_sched_data.py")
src = open(P).read()
head = src[:src.index('"""', 3) + 3]
sc = load_scheds(P)
note = ["v77 (experiments/2026-11-30-v77-newtf/apply_v77.py): the new TF (server from 2026-11-29 22:58 UTC):"]
for m, f in (("inari", sys.argv[1]), ("inari", sys.argv[2]), ("oresund", sys.argv[3]), ("oresund", sys.argv[4]),
             ("gotland", sys.argv[5])):
    for core, seat in load_scheds(f)[m].items():
        sc[m][core] = seat
        note.append("  %s core %s: %s (TF %s), collected %s" % (m, core, seat["src"], seat["team"], seat["final"]))
note.append("gotland: TF's seat-B order, seat A its point mirror; builders 1-7 die after their last op; builder 0's")
note.append("pulses from r400 are one budgeted pulse (\"q\", r0, r1, x, y, keep 50).")
head = head[:-3] + "\n" + "\n".join(note) + '"""'
with open(P, "w") as fo:
    fo.write(head + "\n\nSCHEDS = %r\n" % (sc,))
print("wrote", P)
