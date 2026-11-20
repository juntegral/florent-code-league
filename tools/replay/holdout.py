"""Held-out games: one rule for every tool that reads replays (ops/process_losses.py, tools/replay/render.py, graphfeat.py).

A game is held out when
  (a) its match was sent as a challenge of a held-out set (name ends in "_holdout", or "band_b"), or
  (b) its (opponent team, map) pair appears in a held-out set (covers ladder games too), or
  (c) its map is a sealed scoring map (harness/pool_split.json "score").
Held-out games are counted (win/loss, win condition) but never decoded for analysis. Standard library only."""
import json
import os

ROOT = os.environ.get("OPS_ROOT") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HELD = lambda name: name.endswith("_holdout") or name == "band_b"  # noqa: E731


def _read_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


class Holdout:
    def __init__(self, root=None):
        r = root or ROOT
        sets = (_read_json(os.path.join(r, "ops", "gauntlets.json"), {}) or {}).get("sets", {})
        self.pairs = set()
        for name, s in sets.items():
            if HELD(name):
                for e in s.get("entries", []):
                    for m in e.get("maps", []):
                        self.pairs.add((e.get("team_id"), m))
        self.matches = set()
        p = os.path.join(r, "ops", "challenges.jsonl")
        if os.path.isfile(p):
            for line in open(p):
                try:
                    c = json.loads(line)
                except ValueError:
                    continue
                if HELD(c.get("set") or "") and c.get("match_id"):
                    self.matches.add(c["match_id"])
        sp = _read_json(os.path.join(r, "harness", "pool_split.json"), None)
        if not sp:
            raise SystemExit("holdout: cannot read the sealed map list; refusing")
        self.sealed = set(sp["split"]["score"])

    def why(self, match_id, map_name, opponent_team_id):
        if map_name in self.sealed:
            return "c: sealed scoring map"
        if match_id in self.matches:
            return "a: match of a held-out challenge set"
        if (opponent_team_id, map_name) in self.pairs:
            return "b: held-out (opponent, map) pair"
        return None
