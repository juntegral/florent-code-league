"""Shared filters for the 2026-11-25 hypothesis counts (stage 2, "먼저 세기"). Standard library only.

Data used (already decoded; nothing new is decoded here, ops/cache/match_info is never read):
  ops/features/*.json    per-game features of both sides (wins and losses)
  ops/loss_tags.jsonl    loss tags and metrics (losses only)
  experiments/deep-reads/2026-11-22/flow/*.json, timing.json   the #1-team dissect (13 games)
  experiments/2026-11-22-switch-diag/results/*.json            the switch diagnosis
Excluded games: the sealed scoring maps, the verdict maps, and every held-out game (tools/replay/holdout.py, asked with
both team ids of the game). Window: our server version 12 (bots/v13 SHIP3, still active, ops/state.json), games
completed from 2026-11-23 (Monday-Tuesday material, as experiments/2026-11-25-wed-material/losstags.py).
"""
import glob
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from holdout import Holdout  # noqa: E402

SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
VERDICT = {"lofoten", "samso", "inari"}
US = json.load(open(os.path.join(ROOT, "ops", "config.json")))["our_team_id"]
VERSION = 12
SINCE = "2026-11-23"
_G = json.load(open(os.path.join(ROOT, "ops", "gauntlets.json")))["sets"]
TOP5 = {e["team_id"] for e in _G["top5"]["entries"]}
EMPEROR = "8b5932b1-007f-483e-94e8-a2692f4b8207"
HO = Holdout(ROOT)


def excluded(match_id, map_name, team_ids):
    """Reason a game is left out, or None."""
    if map_name in SEALED:
        return "sealed"
    if map_name in VERDICT:
        return "verdict"
    for t in team_ids:
        w = HO.why(match_id, map_name, t)
        if w:
            return "holdout " + w
    return None


def our_games(since=SINCE, version=VERSION):
    """v12 games from ops/features after the filters. Returns (games, dropped counter)."""
    import collections
    out, drop = [], collections.Counter()
    for f in sorted(glob.glob(os.path.join(ROOT, "ops", "features", "*.json"))):
        d = json.load(open(f))
        t = d.get("teams", {})
        side = [s for s in t if t[s].get("team_id") == US]
        if not side:
            continue
        s = side[0]
        o = "A" if s == "B" else "B"
        if t[s].get("version") != version or str(d.get("completed_at", "")) < since:
            continue
        why = excluded(d.get("match_id"), d.get("map"), [t[o].get("team_id"), US])
        if why:
            drop[why.split(":")[0]] += 1
            continue
        out.append({"key": "%s_%s" % (d.get("match_id"), d.get("game")), "map": d.get("map"), "won": d.get("winner_side") == s,
                    "wc": d.get("win_condition"), "rounds": d.get("rounds"), "opp": t[o].get("team_id"),
                    "opp_name": t[o].get("team_name"), "us": d["features"][s], "them": d["features"][o],
                    "kind": d.get("kind")})
    return out, drop


def losses(since=SINCE, version=VERSION):
    """Tagged v12 losses from ops/loss_tags.jsonl after the filters. Returns (rows, dropped counter)."""
    import collections
    out, drop = [], collections.Counter()
    for line in open(os.path.join(ROOT, "ops", "loss_tags.jsonl")):
        r = json.loads(line)
        if r.get("our_version") != version or str(r.get("completed_at", "")) < since or r.get("status") != "ok":
            continue
        why = excluded(r.get("match_id"), r.get("map"), [r["opponent"]["team_id"], US])
        if why:
            drop[why.split(":")[0]] += 1
            continue
        r["tagset"] = [x["tag"] for x in (r.get("tags") or [])]
        out.append(r)
    return out, drop


def curve_at(curve, r):
    """Value of a [[round, value], ...] curve at round r (last point at or before r), or None."""
    v = None
    for rr, x in curve or []:
        if rr <= r:
            v = x
    return v


def dissect():
    """The 13 dissect games: {arm_g: (flow, timing row, map)}; the dissect matches pass excluded() (checked here)."""
    base = os.path.join(ROOT, "experiments", "deep-reads", "2026-11-22")
    tim = json.load(open(os.path.join(base, "timing.json")))
    mids = {"B": "9b439a18-02e8-438c-9299-839da5ee45cb", "A": "679ade93-9aee-4d56-848c-3614052cab04",
            "C": "72c9999d-1ed1-4d28-a410-9cab1bd91384"}
    out = {}
    for k, row in sorted(tim.items()):
        arm = k.split("_")[0]
        why = excluded(mids[arm], row["map"], [EMPEROR, US])
        if why:
            print("dissect game dropped", k, why)
            continue
        fl = json.load(open(os.path.join(base, "flow", k + ".json")))
        out[k] = (fl, row, row["map"])
    return out


def pct(a, b):
    return "%d/%d (%.0f%%)" % (a, b, 100.0 * a / b) if b else "%d/0" % a


def median(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0


def header(argv):
    print("$ python3 -I " + " ".join(["experiments/2026-11-25-hypotheses/" + os.path.basename(argv[0])] + argv[1:]))
