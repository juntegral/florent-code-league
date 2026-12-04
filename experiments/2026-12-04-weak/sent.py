"""sent.py REPLAY : enemy sentinels/gunners (born, died, pos, cheb to our core, who killed), our core hp, our builders near core, heals."""
import sys, os
sys.path.insert(0, '/home/user/florent-code-league/tools/replay')
from decode import decode
p = sys.argv[1]
seat = os.path.basename(p)[:-4].split('_')[-1]; th = 'B' if seat == 'A' else 'A'
d = decode(p, with_entities=True)
cores = {c['team']: tuple(c['pos']) for c in d['header']['cores']}
def cheb(c, x, y):
    cx, cy = c
    dx = 0 if cx <= x <= cx + 1 else min(abs(x - cx), abs(x - cx - 1))
    dy = 0 if cy <= y <= cy + 1 else min(abs(y - cy), abs(y - cy - 1))
    return max(dx, dy)
print('==', os.path.basename(p), d['result']['win_condition'], d['result']['turns'], 'our core', cores[seat], 'their', cores[th], 'size', d['header']['width'], d['header']['height'])
life = d['lifetimes']
for lf in life:
    if lf['team'] == th and lf['kind'] in ('sentinel', 'gunner'):
        print(' them %-8s (%2d,%2d) born %4d died %s cheb_us %d' % (lf['kind'], lf['x'], lf['y'], lf['born'], lf['died'], cheb(cores[seat], lf['x'], lf['y'])))
# core hp trace
R = d['rounds']; prev = None
hp = [(r, R[r][seat]['core_hp']) for r in range(len(R))]
first = next((r for r, h in hp if h < 500), None)
print(' our core first dmg r', first, ' hp at', [(r, h) for r, h in hp if r % 25 == 0 and first and r >= first - 25])
# our counters near their sentinels
ss = [lf for lf in life if lf['team'] == th and lf['kind'] == 'sentinel']
for s in ss:
    near = [lf for lf in life if lf['team'] == seat and lf['kind'] in ('spike', 'sentinel', 'gunner') and max(abs(lf['x'] - s['x']), abs(lf['y'] - s['y'])) <= 1 and lf['born'] >= s['born'] - 5]
    atk = sum(1 for e in d['events'] if e[1] == 'attack' and e[3] == seat and (e[6], e[7]) == (s['x'], s['y']))
    print('  vs sentinel (%d,%d) b%d: our turrets beside %s ; our builder hits %d' % (s['x'], s['y'], s['born'], [(t['kind'], t['born']) for t in near], atk))
heals = sum(1 for e in d['events'] if e[1] == 'heal' and e[3] == seat and cheb(cores[seat], e[6], e[7]) == 0)
print(' our core heals', heals, ' our builders alive by core at first dmg:', R[first][seat]['kinds'].get('builder_bot') if first else None, 'Ti', R[first][seat]['titanium'] if first else None)
