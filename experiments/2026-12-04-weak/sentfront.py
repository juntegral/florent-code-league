"""sentfront.py REPLAY.. : for each enemy sentinel/gunner within cheb 6 of our core: born round, our Ti/ammo/voltium then,
our turrets that later stood in its line (sentinel reach 5 straight/4 diag) or beside it, when it died, core hp drop."""
import sys, os
sys.path.insert(0, '/home/user/florent-code-league/tools/replay')
from decode import decode
for p in sys.argv[1:]:
    seat = os.path.basename(p)[:-4].split('_')[-1]; th = 'B' if seat == 'A' else 'A'
    d = decode(p, with_entities=True); R = d['rounds']
    cores = {c['team']: tuple(c['pos']) for c in d['header']['cores']}
    def cheb(c, x, y):
        cx, cy = c
        dx = 0 if cx <= x <= cx + 1 else min(abs(x - cx), abs(x - cx - 1))
        dy = 0 if cy <= y <= cy + 1 else min(abs(y - cy), abs(y - cy - 1))
        return max(dx, dy)
    life = d['lifetimes']
    en = sorted([lf for lf in life if lf['team'] == th and lf['kind'] in ('sentinel', 'gunner') and cheb(cores[seat], lf['x'], lf['y']) <= 6], key=lambda l: l['born'])
    print('==', os.path.basename(p)[:-4], d['result']['win_condition'], d['result']['turns'], 'keys', [k for k in R[0][seat].keys()][:12] if en else '')
    for s in en[:6]:
        b = s['born']; u = R[b][seat]
        ours = [lf for lf in life if lf['team'] == seat and lf['kind'] in ('sentinel', 'gunner', 'spike') and lf['born'] >= b - 3 and lf['born'] <= (s['died'] or 9999)
                and (max(abs(lf['x'] - s['x']), abs(lf['y'] - s['y'])) <= 1 or (lf['kind'] != 'spike' and (lf['x'] == s['x'] or lf['y'] == s['y'] or abs(lf['x'] - s['x']) == abs(lf['y'] - s['y'])) and max(abs(lf['x'] - s['x']), abs(lf['y'] - s['y'])) <= 5))]
        print('  %s (%d,%d) cheb%d born r%d died %s | our Ti %d ammo %s volt %s bld %d harvV %s | our answer %s' % (
            s['kind'], s['x'], s['y'], cheb(cores[seat], s['x'], s['y']), b, s['died'], u['titanium'], u.get('ammo'), u.get('voltium'),
            u['kinds'].get('builder_bot', 0), u.get('harv_v'), [(o['kind'], o['born'], o['died']) for o in ours][:5]))
