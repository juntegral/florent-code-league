"""List our server games on MAP vs a team prefix (ops/scoreboard_rows.jsonl; match_info never read) with replay presence.
  python3 -I experiments/2026-11-30-v78-cells/games.py MAP TEAMPREFIX"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
REP = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"
m, pre = sys.argv[1], sys.argv[2].lower()
rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
if len(sys.argv) > 3:
    print(sorted(rows[0]))
for r in rows:
    opp = str(r.get("opp") or r.get("opponent") or "")
    if r.get("map") != m or not opp.lower().startswith(pre):
        continue
    p = os.path.join(REP, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
    print(r.get("map"), opp, "v%s" % r.get("our_version", r.get("ver")), r.get("seat"), r.get("result"),
          {k: r[k] for k in r if k not in ("map", "opp", "opponent", "match_id", "game", "seat", "result")
           and not isinstance(r[k], (dict, list))},
          r["match_id"][:8] + "_g%d" % r["game"], "rep" if os.path.exists(p) else "-")
