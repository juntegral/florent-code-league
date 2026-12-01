"""Per server sognefjord game (decoded): Ti r100/r200/end, Ti harvesters per ore (born-died), core-kill details."""
import json, glob, sys, os, collections
W = sys.argv[1]
only = sys.argv[2] if len(sys.argv) > 2 else None
games = [l.split() for l in open(W + '/games.txt')]
evk = collections.Counter()
for m, g, seat, opp, ver, res, rounds in sorted(games, key=lambda x: (x[3], x[2], int(x[4]))):
    if only and only not in opp:
        continue
    d = json.load(open(glob.glob(W + '/dec/%s_game_%s.json' % (m, g))[0]))
    rows = d['header']['rows']
    ti = {(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == '2'}
    us = seat; th = 'B' if us == 'A' else 'A'
    R = d['rounds']
    def tc(t, i):
        return R[min(i, len(R) - 1)][t]['titanium_collected']
    def hv(t):
        out = []
        for e in d['lifetimes']:
            if e['team'] == t and e['kind'] == 'harvester' and (e['x'], e['y']) in ti:
                out.append('%d,%d:%d-%s' % (e['x'], e['y'], e['born'], e['died'] if e['died'] is not None else '.'))
        return sorted(out, key=lambda s: int(s.split(':')[1].split('-')[0]))
    core = {c['team']: c['pos'] for c in d['header']['cores']}
    res_ = d['result']
    for e in d['events'][:20000]:
        evk[e[1]] += 1
    print('==', opp, 'v' + ver, 'seat', us, 'L' if res == '0.0' else 'W', res_['win_condition'][:4], res_['turns'], m[:8], 'g' + g)
    print('  Ti us/them r100 %d/%d r200 %d/%d r400 %d/%d end %d/%d' % (tc(us, 100), tc(th, 100), tc(us, 200), tc(th, 200), tc(us, 400), tc(th, 400), tc(us, 9999), tc(th, 9999)))
    print('  built us', res_['built'][us]); print('  built th', res_['built'][th])
    print('  lost us', res_['lost'][us])
    print('  hv us ', ' '.join(hv(us)[:12]))
    print('  hv th ', ' '.join(hv(th)[:12]))
    # enemy military on our side (x on our half)
    half = (lambda x: x < 17) if us == 'A' else (lambda x: x > 18)
    mil = sorted((e['born'], e['kind'][:4], e['x'], e['y'], e['died']) for e in d['lifetimes'] if e['team'] == th and e['kind'] in ('sentinel', 'gunner', 'spike', 'launcher', 'builder_bot') and half(e['x']) and e['born'] < 400)
    print('  their units on our half (born,kind,x,y,died):', ' '.join('%d%s(%d,%d)%s' % (b, k[0], x, y, '' if dd is None else 'x%d' % dd) for b, k, x, y, dd in mil[:30]))
    if res_['win_condition'] == 'core_destroyed':
        # core hp time series
        hp = [(r['r'], r[us]['core_hp']) for r in R if r[us]['core_hp'] < 500][:1]
        print('  our core first dmg', hp)
print(evk.most_common())
