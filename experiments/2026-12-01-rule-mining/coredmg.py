"""Who damages our core, do we heal it, and do units die of TLE/exceptions. usage: coredmg.py SEL.jsonl DEC_DIR"""
import json, sys, os, collections
sel = [json.loads(l) for l in open(sys.argv[1])]
agg = collections.defaultdict(collections.Counter)
for s in sel:
    p = os.path.join(sys.argv[2], s['gid'] + '.json')
    d = json.load(open(p))
    us = s['seat']; them = 'B' if us == 'A' else 'A'
    cores = {c['team']: c['pos'] for c in d['header']['cores']}
    foot = {t: {(p[0] + i, p[1] + j) for i in (0, 1) for j in (0, 1)} for t, p in cores.items()}
    key = (s['opp'], 'W' if s['result'] == 1 else 'L', d['result'].get('win_condition'))
    a = agg[key]; a['games'] += 1
    for ev in d['events']:
        k = ev[1]
        if k == 'fire':
            tm, kind, tx, ty = ev[2], ev[3], ev[6] if len(ev) > 6 else None, ev[7] if len(ev) > 7 else None
            if tm == them and (tx, ty) in foot[us]:
                a['enemy_' + str(kind) + '_shots_on_our_core'] += 1
            if tm == us and (tx, ty) in foot[them]:
                a['our_' + str(kind) + '_shots_on_their_core'] += 1
        elif k == 'attack':
            tm, tx, ty = ev[3], ev[6], ev[7]
            if tm == them and (tx, ty) in foot[us]:
                a['enemy_builder_hits_on_our_core'] += 1
            if tm == us and (tx, ty) in foot[them]:
                a['our_builder_hits_on_their_core'] += 1
        elif k == 'heal':
            tm, tx, ty = ev[3], ev[6], ev[7]
            if tm == us and (tx, ty) in foot[us]:
                a['our_heals_on_our_core'] += 1
            if tm == them and (tx, ty) in foot[them]:
                a['their_heals_on_their_core'] += 1
        elif k == 'damage' and ev[4] == 'core':
            a[('our' if ev[3] == us else 'their') + '_core_dmg'] += ev[7] if ev[7] < 0 else 0
        elif k == 'tle':
            a[('our' if ev[3] == us else 'their') + '_tle'] += 1
        elif k == 'stdout_error':
            a[('our' if ev[3] == us else 'their') + '_stderr_lines'] += 1
for key in sorted(agg):
    a = agg[key]; n = a['games']
    print(key, 'games', n)
    print('   ', {k: round(v / n, 1) for k, v in sorted(a.items()) if k != 'games'})
