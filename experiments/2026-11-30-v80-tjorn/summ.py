import json, sys, collections
S = '/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/tj/'
rows = [json.loads(l) for l in open('ops/scoreboard_rows.jsonl')]
sel = [r for r in rows if r.get('map') == 'tjorn' and (r.get('version') or 0) >= 55]
sel.sort(key=lambda r: (r['opp'], r['version']))
only = sys.argv[1] if len(sys.argv) > 1 else None
for r in sel:
    if only and only not in r['opp'] and only not in r['gid']:
        continue
    d = json.load(open(S + 'dec/' + r['gid'] + '.json'))
    us = r['seat']; th = 'B' if us == 'A' else 'A'
    R = d['rounds']; res = d['result']

    def at(t, k, i):
        i = min(i, len(R) - 1); return R[i][t].get(k, 0)
    core = {c['team']: tuple(c['pos']) for c in d['header']['cores']}
    print('== v%d %s us=%s %s %s r%d gid=%s TiColl us/them %d/%d  built us %s | them %s' % (
        r['version'], r['opp'], us, 'W' if r['result'] else 'L', res['win_condition'], res['turns'], r['gid'][:8],
        res[us.lower() + '_titanium_collected'], res[th.lower() + '_titanium_collected'], res['built'][us], res['built'][th]))
    line = []
    for i in (25, 50, 100, 150, 200, 300, 500, 999):
        if i < len(R):
            line.append('r%d %d/%d h%d/%d b%d/%d' % (i, at(us, 'titanium_collected', i), at(th, 'titanium_collected', i),
                                                    at(us, 'kinds', i).get('harvester', 0), at(th, 'kinds', i).get('harvester', 0),
                                                    at(us, 'kinds', i).get('builder_bot', 0), at(th, 'kinds', i).get('builder_bot', 0)))
    print('   ', ' | '.join(line))
    L = d['lifetimes']
    cx, cy = core[us]
    near = [(e['born'], e['kind'][:4], e['x'], e['y']) for e in L if e['team'] == th and e['kind'] in ('sentinel', 'gunner', 'spike', 'launcher', 'mine') and max(abs(e['x'] - cx - 0.5), abs(e['y'] - cy - 0.5)) <= 7]
    near.sort(); print('   enemy mil near our core:', near[:16])
    lost = [(e['died'], e['kind'][:4], e['x'], e['y']) for e in L if e['team'] == us and e['died'] is not None and e['kind'] in ('harvester', 'builder_bot', 'conveyor', 'core')]
    lost.sort(); print('   our losses:', lost[:14], 'n=%d' % len(lost))
    cd = [e for e in d['events'] if e[1] == 'damage' and e[4] == 'core' and e[3] == us]
    if cd:
        print('   our core dmg first r%d n=%d last r%d' % (cd[0][0], len(cd), cd[-1][0]))
    eh = sorted((e['born'], e['x'], e['y']) for e in L if e['team'] == th and e['kind'] == 'harvester')
    oh = sorted((e['born'], e['x'], e['y'], e['died']) for e in L if e['team'] == us and e['kind'] == 'harvester')
    print('   their harv:', eh[:12]); print('   our harv:', oh[:12])
    mk = ('sentinel', 'gunner', 'spike', 'launcher', 'mine', 'barrier')
    print('   their mil:', dict(collections.Counter(e['kind'] for e in L if e['team'] == th and e['kind'] in mk)),
          ' ours:', dict(collections.Counter(e['kind'] for e in L if e['team'] == us and e['kind'] in mk)))
