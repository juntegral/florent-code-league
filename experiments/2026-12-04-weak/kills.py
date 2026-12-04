"""kills.py REPLAY.. : r0-R causes of our losses: enemy builder attacks on our tiles, enemy turret fire on our tiles (by kind),
mines that hit our builders, our builder deaths; and the same for them. Window to r300."""
import sys, os
sys.path.insert(0, '/home/user/florent-code-league/tools/replay')
from decode import decode
RW = 300
for p in sys.argv[1:]:
    seat = os.path.basename(p)[:-4].split('_')[-1]; th = 'B' if seat == 'A' else 'A'
    d = decode(p, with_entities=True)
    team_of = {lf['id']: lf['team'] for lf in d['lifetimes']}
    out = []
    for tm, ot in ((th, seat), (seat, th)):
        own_tiles = {}
        atk = fire = 0; fk = {}
        for e in d['events']:
            if e[0] > RW: break
            if e[1] == 'attack' and e[3] == tm: atk += 1
            if e[1] == 'fire' and e[2] == tm: fk[e[3]] = fk.get(e[3], 0) + 1
        mines = sum(1 for e in d['events'] if e[1] == 'mine' and e[0] <= RW and team_of.get(e[3]) == ot)
        bd = sum(1 for lf in d['lifetimes'] if lf['team'] == ot and lf['kind'] == 'builder_bot' and lf['died'] is not None and lf['died'] <= RW)
        hd = sum(1 for e in d['events'] if e[1] == 'remove' and e[3] == ot and e[4] in ('harvester', 'conveyor', 'splitter') and e[0] <= RW)
        out.append('%s: bldAtk %d fire %s mineHits %d | %s bldDead %d lineRemoved %d' % ('them->us' if tm == th else 'us->them', atk, fk, mines, 'us' if ot == seat else 'them', bd, hd))
    print(os.path.basename(p)[:-4], '||', ' || '.join(out))
