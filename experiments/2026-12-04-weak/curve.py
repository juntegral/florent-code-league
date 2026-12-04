import sys, os
sys.path.insert(0, '/home/user/florent-code-league/tools/replay')
from decode import decode
for p in sys.argv[1:]:
    seat = os.path.basename(p)[:-4].split('_')[-1]; th = 'B' if seat == 'A' else 'A'
    d = decode(p); R = d['rounds']
    print('==', os.path.basename(p), 'W' if d['result']['winner'] == seat else 'L', d['result']['win_condition'], 'map', d['header'].get('width'), d['header'].get('height'), 'mode', d['header'].get('game_mode'), 'pit', d['header'].get('pit'))
    print(' r   | tc us/them  | harv  | bld | conv+spl | ti stock us/them')
    for r in (25, 50, 75, 100, 150, 200, 300, 400, 600, 800, 999):
        if r >= len(R): continue
        u, t = R[r][seat], R[r][th]
        ku, kt = u['kinds'], t['kinds']
        print('%4d | %6d/%6d | %2d/%2d | %d/%d | %3d/%3d | %d/%d' % (r, u['titanium_collected'], t['titanium_collected'],
              ku.get('harvester', 0), kt.get('harvester', 0), ku.get('builder_bot', 0), kt.get('builder_bot', 0),
              ku.get('conveyor', 0) + ku.get('splitter', 0), kt.get('conveyor', 0) + kt.get('splitter', 0), u['titanium'], t['titanium']))
