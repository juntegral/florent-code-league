"""Small counts behind docs/rule-mining-2026-12-01.md (one section each).
usage: misc.py SEL.jsonl DEC_DIR ROWS.jsonl"""
import json, sys, os, collections, statistics as st
sel = [json.loads(l) for l in open(sys.argv[1])]
D = sys.argv[2]
rows = [json.loads(l) for l in open(sys.argv[3])]


def dec(s):
    return json.load(open(os.path.join(D, s['gid'] + '.json')))


print('## 1. tiebreak conditions of server games (version >= 55), by (cond, result)')
c = collections.Counter((r.get('cond'), r.get('result')) for r in rows if r.get('version', 0) >= 55 and 'cond' in r)
print(sorted(c.items(), key=lambda x: -x[1]))
for cond in ('harvesters', 'coinflip', 'titanium_stored'):
    cc = collections.Counter((r['map'], r['opp'], r['result']) for r in rows if r.get('cond') == cond and r.get('version', 0) >= 55)
    print(cond, cc.most_common(12))

print('\n## 2. seat per series: number of distinct seats per match id')
m = collections.defaultdict(set)
for r in rows:
    if 'gid' in r and 'seat' in r:
        m[r['gid'].split('_game_')[0]].add(r['seat'])
print(collections.Counter(len(v) for v in m.values()))

print('\n## 3. our mines vs kills (rows, version >= 70, open maps)')
for opp in ('Clankers', 'TF'):
    s = [r for r in rows if r.get('version', 0) >= 70 and r.get('opp') == opp and r.get('map') not in ('inari', 'oresund', 'varanger')]
    n = len(s)
    f = lambda k: sum((r.get(k) or 0) for r in s) / n
    print(opp, 'games', n, 'mines/game %.1f' % f('mines'), 'mines that killed/game %.2f' % f('K1_mines_that_killed'))

print('\n## 4. TF Voltium harvesters and Voltium collected vs our result (map, our seat, result)')
agg = collections.defaultdict(list)
for s in sel:
    if s['opp'] != 'TF':
        continue
    d = dec(s); us = s['seat']; them = 'B' if us == 'A' else 'A'
    rws = d['header']['rows']
    vh = [e for e in d['lifetimes'] if e['team'] == them and e['kind'] == 'harvester' and rws[e['y']][e['x']] == '4']
    agg[(s['map'], us, 'W' if s['result'] == 1 else 'L')].append((len(vh), d['rounds'][-1][them]['voltium_collected'], min([e['born'] for e in vh] or [-1])))
for k, v in sorted(agg.items()):
    print(k, 'games', len(v), 'TF V harvesters', [x[0] for x in v], 'TF V collected', [x[1] for x in v], 'first V harvester r', [x[2] for x in v])

print('\n## 5. enemy launchers on sognefjord: birth and life')
for opp in ('TF', 'Clankers'):
    life = []; born = []
    for s in sel:
        if s['map'] != 'sognefjord' or s['opp'] != opp:
            continue
        d = dec(s); them = 'B' if s['seat'] == 'A' else 'A'
        for e in d['lifetimes']:
            if e['team'] == them and e['kind'] == 'launcher':
                born.append(e['born']); life.append((e['died'] or d['result']['turns']) - e['born'])
    if born:
        print(opp, 'launchers', len(born), 'born median', st.median(born), 'life median', st.median(life))

print('\n## 6. games decided by titanium collected: margin, our stored at end and 50 rounds before')
for s in sel:
    d = dec(s); us = s['seat']; them = 'B' if us == 'A' else 'A'
    if d['result'].get('win_condition') != 'titanium_collected' or s['opp'] != 'Clankers':
        continue
    R = d['rounds']
    print(s['map'], us, 'W' if s['result'] == 1 else 'L', 'margin(them-us)', R[-1][them]['titanium_collected'] - R[-1][us]['titanium_collected'],
          'our stored r999', R[-1][us]['titanium'], 'r950', R[-50][us]['titanium'])

print('\n## 7. idle hoard: games with >= 300 rounds at >= 500 Ti stored, by (result, win condition)')
c = collections.Counter(); ex = collections.Counter()
for s in sel:
    d = dec(s); us = s['seat']; res = 'W' if s['result'] == 1 else 'L'
    h = sum(1 for r in d['rounds'] if r[us]['titanium'] >= 500)
    c[(res, d['result'].get('win_condition'), h >= 300)] += 1
    if h >= 300 and res == 'L':
        ex[(s['opp'], s['map'], us)] += 1
print(sorted(c.items(), key=str)); print(ex)
for s in sel:
    if s['map'] == 'tjorn' and s['opp'] == 'Clankers' and s['seat'] == 'B':
        d = dec(s); R = d['rounds']
        print('tjorn B v Clankers', s['gid'][:8], 'ver', s['version'], [(r, R[r]['B']['titanium'], R[r]['B']['titanium_collected'], R[r]['B']['kinds'].get('harvester', 0), R[r]['A']['titanium_collected']) for r in (100, 300, 500, 900, 999)])

print('\n## 8. Voltium is not in titanium_collected (server result JSON vs replay rows)')
n = 0
for s in sel:
    d = dec(s)
    for T in 'AB':
        R = d['rounds'][-1][T]
        if R['voltium_collected'] > 0 and n < 4:
            key = ('a' if T == 'A' else 'b') + '_titanium_collected'
            print(s['gid'][:13], T, 'result', d['result'].get(key), 'rows titanium', R['titanium_collected'], 'resources', R['resources_collected'], 'voltium', R['voltium_collected'])
            n += 1
