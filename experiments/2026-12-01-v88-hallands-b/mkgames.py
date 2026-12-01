import json, os
rows = [json.loads(l) for l in open('ops/scoreboard_rows.jsonl')]
R = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"


def v(r):
    try:
        return int(str(r.get('ver')).lstrip('v'))
    except Exception:
        return -1


want = ['6eb1edb4', '0fc9e9ae', '57e575e1', '1fb5195b', '558aed11', '4d0d85dc', '6b760fba', '335d8000', 'ee7c3508',
        '35eb7e0a', 'a3025e1b', 'a934cba0', '760cb2d6', '825301db', '3118cb40', 'f465126e', '1da2df46']
seen = set()
out = []
for r in rows:
    if r.get('map') != 'hallands':
        continue
    if r['seat'] == 'B' and r['gid'][:8] in want and r['gid'] not in seen:
        seen.add(r['gid'])
        out.append(r)
cnt = {}
for r in rows[::-1]:
    if r.get('map') != 'hallands' or r['seat'] != 'A' or v(r) < 58:
        continue
    k = (r['opp'], r['result'])
    if k in cnt:
        continue
    cnt[k] = 1
    out.append(r)
for r in out:
    f = "%s/%s_game_%s.replay26" % (R, r['match_id'], r['game'])
    print(r['match_id'], r['game'], r['seat'], r['opp'].replace(' ', '_'), r['ver'], r['result'], r['rounds'],
          "ok" if os.path.exists(f) else "MISSING")
