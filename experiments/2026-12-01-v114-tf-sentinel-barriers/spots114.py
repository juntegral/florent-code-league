"""v114: per server loss to TF (version >= 70) of each cell, the TF sentinels that shot my core (born, tile, shots,
first shot, died) and TF's Voltium harvesters (born, tile).
  python3 -I spots114.py ops/scoreboard_rows.jsonl DEC_DIR hallands:B,fano:B,tjorn:A,tjorn:B"""
import json, sys, os, collections
rows = [json.loads(l) for l in open(sys.argv[1])]
D = sys.argv[2]
cells = [tuple(c.split(':')) for c in sys.argv[3].split(',')]
for (m, seat) in cells:
    games = [r for r in rows if r.get('opp') == 'TF' and (r.get('version') or 0) >= 70 and r['map'] == m and r['seat'] == seat
             and os.path.exists(os.path.join(D, r['gid'] + '.json'))]
    print('=== %s %s: %d games' % (m, seat, len(games)))
    for r in sorted(games, key=lambda r: r['version']):
        d = json.load(open(os.path.join(D, r['gid'] + '.json')))
        us = seat; them = 'B' if us == 'A' else 'A'
        cp = [c['pos'] for c in d['header']['cores'] if c['team'] == us][0]
        foot = {(cp[0] + i, cp[1] + j) for i in (0, 1) for j in (0, 1)}
        sh = collections.Counter(); first = {}
        for ev in d['events']:
            if ev[1] == 'fire' and ev[2] == them and ev[3] == 'sentinel' and (ev[6], ev[7]) in foot:
                sh[(ev[4], ev[5])] += 1; first.setdefault((ev[4], ev[5]), ev[0])
        sents = []
        for e in d['lifetimes']:
            if e['team'] == them and e['kind'] == 'sentinel' and (e['x'], e['y']) in sh:
                sents.append((e['born'], (e['x'], e['y']), sh[(e['x'], e['y'])], first[(e['x'], e['y'])], e['died']))
        vh = sorted((e['born'], (e['x'], e['y'])) for e in d['lifetimes'] if e['team'] == them and e['kind'] == 'harvester'
                    and d['header']['rows'][e['y']][e['x']] == '4')
        core = [e for e in d['lifetimes'] if e['kind'] == 'core' and e['team'] == us][0]
        print(' v%d %s r%d core_died=%s gid=%s' % (r['version'], 'W' if r['result'] == 1 else 'L', r['rounds'], core['died'], r['gid'][:10] + r['gid'][-2:]))
        print('   core-shooting sentinels (born, tile, shots, first shot, died):', sorted(sents))
        print('   TF V-harvesters (born, tile):', vh[:8])
        att = [(ev[0], (ev[4], ev[5]), (ev[6], ev[7])) for ev in d['events'] if ev[1] == 'attack' and ev[3] == them
               and max(abs(ev[6] - cp[0] - 0.5), abs(ev[7] - cp[1] - 0.5)) <= 6.5]
        mines = sorted((e['born'], (e['x'], e['y']), e['died']) for e in d['lifetimes'] if e['team'] == us and e['kind'] == 'mine'
                       and max(abs(e['x'] - cp[0] - 0.5), abs(e['y'] - cp[1] - 0.5)) <= 6.5)
        print('   TF builder attacks within Chebyshev 6 of my core (round, from, target):', att)
        print('   my mines within Chebyshev 6 (born, tile, died):', mines)
