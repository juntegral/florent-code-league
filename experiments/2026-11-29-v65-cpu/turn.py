"""exec_time_us of one unit around one round, in several replays of the same game (is a slow turn the code or the machine?).
  python3 -I turn.py UNIT_ID ROUND REPLAY...   (prints rounds ROUND-3 .. ROUND+3; also the slowest other unit in ROUND)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run

uid, r0 = int(sys.argv[1]), int(sys.argv[2])
for rep in sys.argv[3:]:
    d, al = run.times(rep)
    row = {x[0]: x[4] for x in al if x[3] == uid}
    others = sorted((x for x in al if x[0] == r0 and x[3] != uid), key=lambda x: -x[4])[:2]
    print(os.path.basename(rep), [(r, row.get(r)) for r in range(r0 - 3, r0 + 4)], "others@r", [(x[2], x[4]) for x in others])
