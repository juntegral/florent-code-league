"""Throw-only maps: could a turret on our island hit the enemy launchers that throw at us? (R-PIT-01/02: shots
cross the pit; R-TUR-02: Sentinel 5 straight / 4 diagonal, Gunner 3 / 2; R-SEN-03 sentinel line not blocked;
R-GUN-01/02 gunner line stops at the first building/bot/wall - not modelled here, so gunner counts are upper bounds.)
usage: pitfire.py SEL.jsonl DEC_DIR MAP"""
import json, sys, os, collections
sel = [json.loads(l) for l in open(sys.argv[1])]
MAP = sys.argv[3]
DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
tot = collections.Counter()
for s in sel:
    if s['map'] != MAP:
        continue
    d = json.load(open(os.path.join(sys.argv[2], s['gid'] + '.json')))
    h = d['header']; rows = h['rows']
    if isinstance(rows, str):
        rows = eval(rows)  # header rows are a list of strings
    W, H = h['width'], h['height']
    pit = h['pit']; us = s['seat']; them = 'B' if us == 'A' else 'A'
    cx = [c['pos'][0] for c in h['cores'] if c['team'] == us][0]
    lo, hi = pit['at'], pit['at'] + pit['width'] - 1
    ours = (lambda x: x < lo) if cx < lo else (lambda x: x > hi)

    def standable(x, y):
        return 0 <= x < W and 0 <= y < H and ours(x) and rows[y][x] not in ('1', '5')

    launches = collections.Counter()
    for ev in d['events']:
        if ev[1] == 'fire' and ev[2] == them and ev[3] == 'launcher':
            launches[(ev[4], ev[5])] += 1
    for e in d['lifetimes']:
        if e['team'] == them and e['kind'] == 'launcher':
            p = (e['x'], e['y'])
            sen = gun = False
            for dx, dy in DIRS:
                for k in range(1, 6):
                    if dx and dy and k > 4:
                        break
                    q = (p[0] - dx * k, p[1] - dy * k)
                    if standable(*q):
                        sen = True
                        if k <= (2 if dx and dy else 3):
                            gun = True
            tot['launchers'] += 1; tot['throws'] += launches[p]
            if sen:
                tot['sentinel_reach'] += 1; tot['throws_sentinel_reach'] += launches[p]
            if gun:
                tot['gunner_reach'] += 1; tot['throws_gunner_reach'] += launches[p]
            tot[('opp', s['opp'])] += 1
print(MAP, dict(tot))
