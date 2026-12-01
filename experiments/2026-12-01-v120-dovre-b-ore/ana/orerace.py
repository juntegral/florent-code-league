"""Per Ti ore tile: first harvester round of each side (median over a game group) and how many games each side held it,
plus the static walk distance (BFS, cardinal) from each core.  usage: orerace.py games.txt decdir SEAT"""
import sys, os, statistics
sys.path.insert(0, sys.argv[0].rsplit('/', 1)[0])
from common import load, ores, bfs, core_tiles, adj_dist

games = [l.split() for l in open(sys.argv[1])]
dec = sys.argv[2]
seat = sys.argv[3]
them = 'A' if seat == 'B' else 'B'
groups = {}
rows = None
cores = None
for gid, s, r, v in games:
    if s != seat:
        continue
    p = os.path.join(dec, gid + '.json')
    if not os.path.exists(p):
        continue
    d = load(p)
    rows = d['header']['rows']
    cores = {c['team']: tuple(c['pos']) for c in d['header']['cores']}
    grp = ('pre69' if int(v) < 69 else 'v69+') + ('W' if r == '1' else 'L')
    first = {}
    for e in d['lifetimes']:
        if e['kind'] == 'harvester':
            k = ((e['x'], e['y']), 'us' if e['team'] == seat else 'th')
            first[k] = min(first.get(k, 9999), e['born'])
    groups.setdefault(grp, []).append(first)
dU = bfs(rows, core_tiles(cores[seat]))
dT = bfs(rows, core_tiles(cores[them]))
print('ore | walk us/them |', ' | '.join('%s(n=%d) us: held med-first ; th: held med-first' % (g, len(v)) for g, v in sorted(groups.items())))
for o in ores(rows, '2'):
    cells = []
    for g, lst in sorted(groups.items()):
        out = []
        for who in ('us', 'th'):
            rs = [f[(o, who)] for f in lst if (o, who) in f]
            out.append('%d/%d %s' % (len(rs), len(lst), int(statistics.median(rs)) if rs else '-'))
        cells.append(' ; '.join(out))
    print(o, '|', adj_dist(dU, o), '/', adj_dist(dT, o), '|', ' | '.join(cells))
