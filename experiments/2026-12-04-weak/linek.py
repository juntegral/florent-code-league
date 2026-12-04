"""linek.py REPLAY.. : our line pieces (harv/conv/split) removed r0-300: killed (damaged that round or the round before, hp<=0)
vs removed while undamaged (own destroy: pulses, relinks); killer kind from the damage source when the fire/attack is on that tile."""
import sys, os
sys.path.insert(0, '/home/user/florent-code-league/tools/replay')
from decode import decode
RW = int(os.environ.get('RW', 300))
for p in sys.argv[1:]:
    seat = os.path.basename(p)[:-4].split('_')[-1]; th = 'B' if seat == 'A' else 'A'
    d = decode(p, with_entities=True)
    ev = [e for e in d['events'] if e[0] <= RW]
    src = {}
    for e in ev:
        if e[1] == 'fire' and e[2] == th: src[(e[0], e[6], e[7])] = e[3]
        if e[1] == 'attack' and e[3] == th: src[(e[0], e[6], e[7])] = 'builder'
    dmg = {}
    for e in ev:
        if e[1] == 'damage' and e[3] == seat and e[8] is not None and e[8] <= 0:
            dmg[e[2]] = (e[0], src.get((e[0], e[5], e[6]), '?'))
    killed = {}; own = 0
    for e in ev:
        if e[1] == 'remove' and e[3] == seat and e[4] in ('harvester', 'conveyor', 'splitter'):
            if e[2] in dmg:
                k = dmg[e[2]][1]; killed[k] = killed.get(k, 0) + 1
            else:
                own += 1
    life = d['lifetimes']
    def espk(R):
        ours = {(lf['x'], lf['y']) for lf in life if lf['team'] == seat and lf['kind'] in ('harvester', 'conveyor', 'splitter') and lf['born'] <= R and (lf['died'] is None or lf['died'] > R)}
        sp = [lf for lf in life if lf['team'] == th and lf['kind'] == 'spike' and lf['born'] <= R and (lf['died'] is None or lf['died'] > R)]
        return sum(1 for s in sp if any((s['x'] + a, s['y'] + b) in ours for a in (-1, 0, 1) for b in (-1, 0, 1))), len(sp)
    print('%-30s killed %s own-removed %d | enemy spikes touching our line/all r100 %s r200 %s' % (os.path.basename(p)[:-4], killed, own, espk(100), espk(200)))
