"""Our DL marks in a round window of a local replay, optionally filtered by a substring.
  python3 -I dlwin.py REPLAY R0 R1 [SUBSTR]"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode, read_replay  # noqa: E402

p, r0, r1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
sub = sys.argv[4] if len(sys.argv) > 4 else ""
seat = os.path.basename(p).split("_")[-3]
life = decode(p, with_entities=True)["lifetimes"]
ids = {lf["id"] for lf in life if lf["team"] == seat}
for r, turn in enumerate(read_replay(p).get("turns", [])):
    if r < r0 or r > r1:
        continue
    for u in turn.get("updates", []):
        bo = u.get("bot_output")
        if bo and bo.get("id", 0) in ids and bo.get("stdout"):
            for ln in bo["stdout"].splitlines():
                if ln.startswith("DL ") and sub in ln:
                    print(r, bo.get("id"), ln[:200])
