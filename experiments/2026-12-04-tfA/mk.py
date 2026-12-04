"""Count our decision marks by tag in local replays (seat A), per replay, for tags given (prefix match on the tag word).
ECON.expose is split by its 3rd word ("over" = the pick changed, "chain" = a chain route cost).
  python3 -I mk.py "TAG1,TAG2" REPLAY..."""
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode, read_replay  # noqa: E402


def dl_lines(path, team):
    life = decode(path, with_entities=True)["lifetimes"]
    ids = {lf["id"] for lf in life if lf["team"] == team}
    out = []
    for r, turn in enumerate(read_replay(path).get("turns", [])):
        for u in turn.get("updates", []):
            bo = u.get("bot_output")
            if bo and bo.get("id", 0) in ids and bo.get("stdout"):
                out += [(r, ln) for ln in bo["stdout"].splitlines() if ln.startswith("DL ")]
    return out


tags = sys.argv[1].split(",")
for p in sys.argv[2:]:
    c = Counter()
    first = {}
    for r, ln in dl_lines(p, "A"):
        w = ln.split()
        t = w[3]
        if not any(t.startswith(tg) for tg in tags):
            continue
        key = t + (" " + w[6] if t == "ECON.expose" and len(w) > 6 else "")
        c[key] += 1
        first.setdefault(key, r)
    print(os.path.basename(p), " ".join("%s=%d(r%d)" % (k, v, first[k]) for k, v in sorted(c.items())))
