import sys
sys.path.insert(0, sys.argv[0].rsplit('/', 1)[0])
from common import load, bfs, core_tiles, adj_dist, ores

d = load(sys.argv[1])
rows = d['header']['rows']
cores = {c['team']: tuple(c['pos']) for c in d['header']['cores']}
dA = bfs(rows, core_tiles(cores['A']))
dB = bfs(rows, core_tiles(cores['B']))
for k in '24':
    for o in ores(rows, k):
        a, b = adj_dist(dA, o), adj_dist(dB, o)
        print(k, o, 'dA', a, 'dB', b, 'B-A', None if a is None or b is None else b - a)
