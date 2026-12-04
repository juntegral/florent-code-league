"""race.py REPLAY.. : no-contact games. Per side at r300: harvesters, connected, chains, entries, inlet cap (sum min(2.5h,10e)),
observed Ti/round r300-340; harvester placements r200-999 (pulses) and their max per-200-window; stock at r800; final collected."""
import sys, os
sys.path.insert(0, '/home/user/florent-code-league/tools/replay')
from graphfeat import iter_states, flow_features
from decode import decode
R0 = 300
for p in sys.argv[1:]:
    seat = os.path.basename(p)[:-4].split('_')[-1]; th = 'B' if seat == 'A' else 'A'
    d = decode(p); rounds = d['rounds']
    row = []
    for st in iter_states(p):
        if st.r == R0:
            for tm in (seat, th):
                f, _ = flow_features(st, tm)
                cap = sum(min(c['harvesters'] * 2.5, len(c['entries']) * 10) for c in f['chains'])
                ent = sum(len(c['entries']) for c in f['chains'])
                obs = (rounds[R0 + 40][tm]['titanium_collected'] - rounds[R0][tm]['titanium_collected']) / 40
                pl = [e[0] for e in d['events'] if e[1] == 'place' and e[3] == tm and e[4] == 'harvester' and e[0] >= 200]
                win = max(sum(1 for r in pl if w <= r < w + 100) for w in range(200, 1000, 50))
                row.append('h%d c%d entries%d maxH/entry %d cap%.0f obs%.1f | pulses %d (max %d/100r) stock800 %d final %d' % (
                    f['harvesters'], f['connected'], ent, max([c['harvesters'] for c in f['chains']] or [0]) and max(c['harvesters'] / max(1, len(c['entries'])) for c in f['chains']), cap, obs,
                    len(pl), win, rounds[800][tm]['titanium'], rounds[-1][tm]['titanium_collected']))
            break
    print('%-28s US %s\n%-28s THEM %s' % (os.path.basename(p)[:-4], row[0], '', row[1]))
