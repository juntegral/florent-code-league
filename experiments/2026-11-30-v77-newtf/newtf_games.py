"""List our server games vs the new TF (completed >= 2026-11-29T22:58 UTC) on the six target maps, with replay presence.
Reads only completedAt from the match cache (never prints it). python3 -I experiments/2026-11-30-v77-newtf/newtf_games.py"""
import glob, json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
from holdout import Holdout  # noqa: E402
REP = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"
MAPS = ("inari", "varanger", "oresund", "gotland", "heimaey", "hallands")
CACHES = [ROOT + "/ops/cache/match_info", "/home/user/florent-code-league/ops/cache/match_info"]


def when():
    w = {}
    for c in CACHES:
        for f in glob.glob(c + "/*.json"):
            m = json.load(open(f)).get("match") or {}
            w[m.get("id")] = m.get("completedAt") or ""
    return w


def games(maps=MAPS, since="2026-11-29T22:58"):
    W = when()
    H = Holdout(ROOT)
    out = []
    for r in map(json.loads, open(ROOT + "/ops/scoreboard_rows.jsonl")):
        if r.get("opp") != "TF" or r.get("map") not in maps or not r.get("gid"):
            continue
        t = W.get(r["match_id"], "")
        if t < since:
            continue
        p = os.path.join(REP, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
        out.append(dict(r, t=t[5:16], rep=p if os.path.exists(p) else None,
                        hold=bool(H.why(r["match_id"], r["map"], r["opp_id"]))))
    return sorted(out, key=lambda r: (r["map"], r["seat"], r["t"]))


if __name__ == "__main__":
    for r in games():
        print(r["map"], r["seat"], r["t"], "v%d" % r["ver"], "W" if r["result"] == 1 else "L", r["cond"], r["rounds"],
              r["match_id"][:8] + "_g%d" % r["game"], "rep" if r["rep"] else "-", "HOLD" if r["hold"] else "")
