"""Where do enemy sentinels that shoot our core stand (per map and our seat), and how repeatable are the tiles?
usage: sentspots.py SEL.jsonl DEC_DIR [opp]"""
import json, sys, os, collections
sel = [json.loads(l) for l in open(sys.argv[1])]
opp = sys.argv[3] if len(sys.argv) > 3 else 'TF'
by = collections.defaultdict(lambda: {'games': 0, 'spots': collections.Counter(), 'born': collections.defaultdict(list), 'shots': collections.Counter(), 'W': 0})
for s in sel:
    if s['opp'] != opp:
        continue
    d = json.load(open(os.path.join(sys.argv[2], s['gid'] + '.json')))
    us = s['seat']; them = 'B' if us == 'A' else 'A'
    cp = [c['pos'] for c in d['header']['cores'] if c['team'] == us][0]
    foot = {(cp[0] + i, cp[1] + j) for i in (0, 1) for j in (0, 1)}
    k = (s['map'], us)
    b = by[k]; b['games'] += 1; b['W'] += s['result'] == 1
    shooters = collections.Counter()
    for ev in d['events']:
        if ev[1] == 'fire' and ev[2] == them and ev[3] == 'sentinel' and (ev[6], ev[7]) in foot:
            shooters[(ev[4], ev[5])] += 1
    for e in d['lifetimes']:
        if e['team'] == them and e['kind'] == 'sentinel':
            p = (e['x'], e['y'])
            if p in shooters:
                b['spots'][p] += 1; b['born'][p].append(e['born']); b['shots'][p] += shooters[p]
for k, b in sorted(by.items()):
    if not b['spots']:
        print(k, 'games', b['games'], 'W', b['W'], 'no sentinel shots on our core'); continue
    print(k, 'games', b['games'], 'W', b['W'])
    for p, n in b['spots'].most_common(8):
        bs = sorted(b['born'][p])
        print(f'    tile {p}: in {n} games, born r{bs[0]}..r{bs[-1]} (median r{bs[len(bs)//2]}), shots on core {b["shots"][p]}')
