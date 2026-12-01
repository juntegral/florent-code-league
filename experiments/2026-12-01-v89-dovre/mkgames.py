"""v89: dovre server games, ver >= 55 (both seats). Prints games.txt lines: match game seat opp ver res rounds ok|MISSING."""
import json, os
rows = [json.loads(l) for l in open('ops/scoreboard_rows.jsonl')]
R = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"


def v(r):
    try:
        return int(str(r.get('ver')).lstrip('v'))
    except Exception:
        return -1


seen = set()
for r in rows:
    if r.get('map') != 'dovre' or v(r) < 55 or r['gid'] in seen:
        continue
    seen.add(r['gid'])
    f = "%s/%s_game_%s.replay26" % (R, r['match_id'], r['game'])
    print(r['match_id'], r['game'], r['seat'], r['opp'].replace(' ', '_'), r['ver'], r['result'] or 0.0, r['rounds'],
          "ok" if os.path.exists(f) else "MISSING")
