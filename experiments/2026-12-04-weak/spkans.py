"""spkans.py REPLAY.. : enemy spikes that killed >=1 of our line pieces by r400: born, our answer spike beside (cheb<=1) born,
its death, kills it made, our Ti at its birth; and line rebuilds of ours inside its reach while it lived (re-feeding it)."""
import sys, os
sys.path.insert(0, '/home/user/florent-code-league/tools/replay')
from decode import decode
import statistics as stt
tot = {'n': 0, 'ans': [], 'life': [], 'kills': 0, 'feed': 0, 'noans': 0}
for p in sys.argv[1:]:
    seat = os.path.basename(p)[:-4].split('_')[-1]; th = 'B' if seat == 'A' else 'A'
    d = decode(p, with_entities=True); R = d['rounds']
    life = d['lifetimes']
    spikes = [lf for lf in life if lf['team'] == th and lf['kind'] == 'spike' and lf['born'] <= 400]
    fires = {}
    for e in d['events']:
        if e[1] == 'fire' and e[2] == th and e[3] == 'spike':
            fires.setdefault((e[4], e[5]), []).append((e[0], e[6], e[7]))
    killed_at = {}
    for e in d['events']:
        if e[1] == 'damage' and e[3] == seat and e[4] in ('harvester', 'conveyor', 'splitter') and e[8] is not None and e[8] <= 0:
            killed_at[(e[0], e[5], e[6])] = 1
    for s in spikes:
        k = sum(1 for (r, x, y) in fires.get((s['x'], s['y']), []) if (r, x, y) in killed_at and s['born'] <= r <= (s['died'] or 9999))
        if not k: continue
        ans = [lf['born'] for lf in life if lf['team'] == seat and lf['kind'] == 'spike' and max(abs(lf['x'] - s['x']), abs(lf['y'] - s['y'])) <= 1 and lf['born'] >= s['born']]
        feed = sum(1 for lf in life if lf['team'] == seat and lf['kind'] in ('harvester', 'conveyor', 'splitter') and max(abs(lf['x'] - s['x']), abs(lf['y'] - s['y'])) <= 1 and s['born'] < lf['born'] < (s['died'] or 1000))
        tot['n'] += 1; tot['kills'] += k; tot['feed'] += feed
        if ans: tot['ans'].append(min(ans) - s['born'])
        else: tot['noans'] += 1
        tot['life'].append((s['died'] or len(R)) - s['born'])
print('enemy spikes that killed our line by r400:', tot['n'], 'line kills', tot['kills'], '| our spike beside: answered', len(tot['ans']), 'median delay', stt.median(tot['ans']) if tot['ans'] else None,
      'never', tot['noans'], '| spike lifetime median', stt.median(tot['life']) if tot['life'] else None, '| our line pieces rebuilt inside its reach while it lived', tot['feed'])
