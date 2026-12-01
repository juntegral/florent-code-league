"""Shared helpers for the per-map plans (read only; standard library).

All 15 rotation maps are open (user 2026-11-29 18:5x UTC, docs/RULINGS.md).  Held-out games (tools/replay/holdout.py:
gauntlet *_holdout / band_b pairs and matches) are still skipped, checked for both team ids."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import holdout  # noqa: E402

MAPS = ("senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey",
        "sognefjord", "aland", "andoya", "gotland", "varanger", "lofoten", "samso", "inari")
OLD7 = {"senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey"}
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
SCR = "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/top7"   # same cache as the top-7 study
_HO = holdout.Holdout(ROOT)


def blocked(match_id, map_name, team_ids):
    for t in team_ids:
        w = _HO.why(match_id, map_name, t)
        if w:
            return w
    return None
