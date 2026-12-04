"""Count decision marks (DL lines kept as stdout events in local replays) by tag, for our seat.
  python3 -I marks.py TAG REPLAY...   (seat from the file name: <map>_<A|B>_<opp>_<seed>.r26)"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode  # noqa: E402


def dl_lines(path, team, life=None):
    """Every DL line our bots printed (decode keeps only 200 stdout texts of 160 chars, STDOUT_CAP): (round, text)."""
    from decode import read_replay
    if life is None:
        life = decode(path, with_entities=True)["lifetimes"]
    ids = {lf["id"] for lf in life if lf["team"] == team}
    out = []
    for r, turn in enumerate(read_replay(path).get("turns", [])):
        for u in turn.get("updates", []):
            bo = u.get("bot_output")
            if bo and bo.get("id", 0) in ids and bo.get("stdout"):
                out += [(r, ln) for ln in bo["stdout"].splitlines() if ln.startswith("DL ")]
    return out

tag = sys.argv[1]
tot = 0
for p in sys.argv[2:]:
    seat = os.path.basename(p).split("_")[-3]
    n = 0
    for r, ln in dl_lines(p, seat):
        if (" %s " % tag) in ln:
            n += 1
            print(os.path.basename(p), ln)
    tot += n
print("TOTAL", tag, tot)
