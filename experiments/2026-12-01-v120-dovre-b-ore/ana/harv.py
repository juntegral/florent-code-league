"""Per game: who holds which Ti ore tile, when. usage: harv.py SEAT_OF_US DEC.json [...]"""
import sys
sys.path.insert(0, sys.argv[0].rsplit('/', 1)[0])
from common import load, ores

seat = sys.argv[1]
for p in sys.argv[2:]:
    d = load(p)
    rows = d['header']['rows']
    them = 'A' if seat == 'B' else 'B'
    res = d['result']
    us_ti = res[seat.lower() + '_titanium_collected']
    th_ti = res[them.lower() + '_titanium_collected']
    print('==', p.rsplit('/', 1)[-1][:10], 'win' if res['winner'] == seat else 'LOSS', res['win_condition'], res['turns'], 'Ti us/them', us_ti, th_ti)
    tiles = {}
    for e in d['lifetimes']:
        if e['kind'] != 'harvester':
            continue
        pos = (e['x'], e['y'])
        tiles.setdefault(pos, []).append(('us' if e['team'] == seat else 'TH', e['born'], e['died']))
    for o in sorted(ores(rows, '2'), key=lambda o: (o[1], o[0])):
        segs = sorted(tiles.get(o, []), key=lambda s: s[1])
        s = ' '.join('%s%d-%s' % (t, b, '' if dd is None else dd) for t, b, dd in segs[:8])
        if len(segs) > 8:
            s += ' ...(+%d)' % (len(segs) - 8)
        print('  ', o, s)
    # rounds snapshot
    for r in (100, 200, 300, 500, 700, 999):
        if r < len(d['rounds']):
            R = d['rounds'][r]
            print('   r%d ti_col us/them %d/%d harv %d/%d bots %d/%d spikes %d/%d' % (
                r, R[seat]['titanium_collected'], R[them]['titanium_collected'],
                R[seat]['kinds'].get('harvester', 0), R[them]['kinds'].get('harvester', 0),
                R[seat]['kinds'].get('builder_bot', 0), R[them]['kinds'].get('builder_bot', 0),
                R[seat]['kinds'].get('spike', 0), R[them]['kinds'].get('spike', 0)))
