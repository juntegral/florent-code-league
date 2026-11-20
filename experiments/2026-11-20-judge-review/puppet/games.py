"""Spike-cell games of experiments/2026-11-20-judge: game info + Holdout.why (counts only). Writes games.json."""
import json, os, sys
ROOT = "/home/user/florent-code-league"
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import judge
from holdout import Holdout
H = Holdout(ROOT)
cell = [c for c in json.load(open(os.path.join(ROOT, "experiments/2026-11-20-judge/cells_chosen.json"))) if c["cell"] == judge.SPIKE_CELL][0]
out = []
why = {}
for gid, R in cell["games"]:
    gi = judge.game_info(gid)
    w = H.why(gi["match_id"], gi["map"], gi["opp_id"])
    why[str(w)] = why.get(str(w), 0) + 1
    if w is None:
        gi["R"] = R
        out.append(gi)
json.dump(out, open("games.json", "w"), indent=1)
print("spike-cell games %d; Holdout.why counts %s; kept %d" % (len(cell["games"]), why, len(out)))
