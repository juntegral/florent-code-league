"""Shared helpers for the top-7 study (read only; standard library).

Every game used here passes the security filter: not a scoring/verdict map, not held out
(tools/replay/holdout.py, checked for both team ids)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import holdout  # noqa: E402

FORBIDDEN = {"sognefjord", "aland", "andoya", "gotland", "varanger", "lofoten", "samso", "inari"}
US = "58d68446-8985-42f0-bf52-362e697f0fbb"
TOP7 = {
    "4691bd56-45c2-460c-a5a5-eb7563c594cb": "Merch Trader",
    "8b5932b1-007f-483e-94e8-a2692f4b8207": "Fable Maximus",
    "0bf8b248-8275-47c7-a4c3-4dd62ce8e93e": "Pantheon",
    "03ab46df-7058-49ec-a9f5-592f86e9a95a": "Clankers",
    "383aecea-aeb7-4b81-9296-40ffb22eecf6": "TF",
    "7419695b-3b8f-4a50-8cce-e545b086c670": "O(1)",
    "9810ba35-66a9-4af3-9a2f-06651aef4109": "Erebus",
}
SCRATCH_DIRS = [
    "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays",
    "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays",
]
_HO = holdout.Holdout(ROOT)


def blocked(match_id, map_name, team_ids):
    if map_name in FORBIDDEN:
        return "forbidden map"
    for t in team_ids:
        w = _HO.why(match_id, map_name, t)
        if w:
            return w
    return None


def feature_games():
    """yield feature dicts (ops/features) that pass the filter."""
    d = os.path.join(ROOT, "ops", "features")
    for fn in sorted(os.listdir(d)):
        try:
            f = json.load(open(os.path.join(d, fn)))
        except (OSError, ValueError):
            continue
        tids = [f["teams"][s]["team_id"] for s in "AB"]
        if blocked(f["match_id"], f["map"], tids):
            continue
        f["_file"] = fn
        yield f


def replay_path(match_id, n):
    for d in SCRATCH_DIRS:
        p = os.path.join(d, "%s_game_%s.replay26" % (match_id, n))
        if os.path.isfile(p) and os.path.getsize(p) > 0:
            return p
    return None
