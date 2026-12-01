"""History of given tiles in decoded games: every place/remove/damage/attack/fire/mine event on them.
usage: tilehist.py SEL.jsonl DEC_DIR MAP SEAT OPP x,y x,y ..."""
import json, sys, os
sel = [json.loads(l) for l in open(sys.argv[1])]
mp, seat, opp = sys.argv[3], sys.argv[4], sys.argv[5]
tiles = {tuple(int(v) for v in t.split(',')) for t in sys.argv[6:]}
for s in sel:
    if s['map'] != mp or s['seat'] != seat or s['opp'] != opp:
        continue
    d = json.load(open(os.path.join(sys.argv[2], s['gid'] + '.json')))
    print('==', s['gid'], 'ver', s['version'], 'result', s['result'], d['result'].get('win_condition'), d['result'].get('turns'))
    ids = {}
    for e in d['lifetimes']:
        if (e['x'], e['y']) in tiles and e['kind'] in ('mine', 'barrier', 'sentinel', 'spike'):
            print('   ', e['team'], e['kind'], (e['x'], e['y']), 'born', e['born'], 'died', e['died'], 'hp_min', e['hp_min'])
    for ev in d['events']:
        k = ev[1]
        if k in ('attack', 'heal') and (ev[6], ev[7]) in tiles:
            print('      ev', ev)
        if k == 'fire' and len(ev) > 7 and (ev[6], ev[7]) in tiles and ev[3] != 'spike':
            print('      ev', ev)
        if k == 'mine' and (ev[4], ev[5]) in tiles:
            print('      ev', ev)
    break
