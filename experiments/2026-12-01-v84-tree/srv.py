"""Per server tjorn game, per side X: enemy spikes/turrets on X's half by r60 (pos, round, died), X's harvesters by r200,
X builder deaths by r100, X attacks on enemy buildings (spike removal) by r150, Ti r100/r200/end."""
import json, os, sys, pickle
sys.path.insert(0, 'tools/replay'); sys.path.insert(0, 'tools/mapgen'); sys.path.insert(0, 'tools')
import decode, mapcodec
from mapid_build import board
m = mapcodec.read('/home/user/florent-code-league/maps/tjorn.map26')
W, H, rows, cores = board(m)
print('map', W, H, cores)
for y in range(H):
    print('%2d ' % y + ''.join(str(c)[0] if not isinstance(c, int) else '.#TVvp?'[c] if c < 7 else '?' for c in rows[y]))
rows_sb = [json.loads(l) for l in open('ops/scoreboard_rows.jsonl')]
t = [r for r in rows_sb if r.get('map') == 'tjorn' and 55 <= int(r.get('ver') or 0) <= 63]
RD = sys.argv[1]
cache = sys.argv[2]
os.makedirs(cache, exist_ok=True)
DEF = ("spike", "sentinel", "gunner", "launcher", "barrier", "landmine")
for r in sorted(t, key=lambda r: (r['seat'], r['ver'])):
    f = os.path.join(RD, r['gid'] + '.replay26')
    cp = os.path.join(cache, r['gid'] + '.pkl')
    if os.path.exists(cp):
        d = pickle.load(open(cp, 'rb'))
    else:
        d = decode.decode(f, with_entities=True)
        d = {k: d[k] for k in ('rounds', 'lifetimes', 'result', 'events')}
        d['events'] = [e for e in d['events'] if e[1] in ('attack', 'remove', 'place', 'build_action')]
        pickle.dump(d, open(cp, 'wb'))
    R, L, res = d['rounds'], d['lifetimes'], d['result']
    us = r['seat']
    print('\n######', r['gid'][:8], 'v%s' % r['ver'], 'us=%s' % us, r['opp'], 'winner', res['winner'], res['win_condition'], res['turns'])
    byid = {e['id']: e for e in L}
    for X in ('A', 'B'):
        Y = 'B' if X == 'A' else 'A'
        west = X == 'A'
        who = 'US' if X == us else 'THEM'
        ti = ['%d' % R[min(i, len(R) - 1)][X]['titanium_collected'] for i in (60, 100, 200, len(R) - 1)]
        print(' -- side %s (%s) Ti r60/100/200/end %s' % (X, who, '/'.join(ti)))
        ed = sorted((e['born'], e['kind'], e['x'], e['y'], e['died']) for e in L if e['team'] == Y and e['born'] <= 70
                    and e['kind'] in DEF and ((e['x'] < W / 2) == west))
        print('   enemy defs on my half r<=70:', ed)
        hv = sorted((e['born'], e['x'], e['y'], e['died']) for e in L if e['team'] == X and e['kind'] == 'harvester' and e['born'] <= 200)
        print('   my harv r<=200:', hv[:16])
        bd = sorted((e['died'], e.get('last_x', e['x']), e.get('last_y', e['y'])) for e in L if e['team'] == X and e['kind'] == 'builder_bot' and e['died'] and e['died'] <= 120)
        nb = sum(1 for e in L if e['team'] == X and e['kind'] == 'builder_bot' and e['born'] <= 100)
        print('   my builders born<=100: %d; died<=120: %s' % (nb, bd))
        myd = sorted((e['born'], e['kind'], e['x'], e['y']) for e in L if e['team'] == X and e['born'] <= 70 and e['kind'] in DEF)
        print('   my defs r<=70:', myd)
        att = []
        for e in d['events']:
            if e[1] == 'attack' and e[3] == X and e[0] <= 150:
                tx, ty = e[6], e[7]
                att.append((e[0], tx, ty))
        # compress attacks per target
        tg = {}
        for rr, tx, ty in att:
            tg.setdefault((tx, ty), []).append(rr)
        print('   my builder attacks r<=150 (target: first-last n):', {k: (v[0], v[-1], len(v)) for k, v in sorted(tg.items(), key=lambda kv: kv[1][0])})
