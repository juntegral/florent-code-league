"""chains.py REPLAY R1,R2.. : per team, chains (harvesters/entries), leaks, unconnected, and tc rate around R."""
import sys, os
sys.path.insert(0, '/home/user/florent-code-league/tools/replay')
from graphfeat import iter_states, flow_features
from decode import decode
p = sys.argv[1]; Rs = [int(x) for x in sys.argv[2].split(',')]
seat = os.path.basename(p)[:-4].split('_')[-1]; th = 'B' if seat == 'A' else 'A'
d = decode(p); rounds = d['rounds']
for st in iter_states(p):
    if st.r in Rs:
        for tm, lab in ((seat, 'us'), (th, 'them')):
            f, _ = flow_features(st, tm)
            r0, r1 = st.r, min(st.r + 40, len(rounds) - 1)
            rate = (rounds[r1][tm]['titanium_collected'] - rounds[r0][tm]['titanium_collected']) / max(1, r1 - r0)
            ch = ['%dh/%de/%dt' % (c['harvesters'], len(c['entries']), c['tiles']) for c in f['chains']]
            cap = sum(min(c['harvesters'] * 2.5, len(c['entries']) * 10) for c in f['chains'])
            print('r%d %-4s harv %d conn %d leakH %d unconn %d belts %d | chains %s | cap %.1f +2.5 passive | obs %.1f/round'
                  % (st.r, lab, f['harvesters'], f['connected'], f['harvesters_with_leak'], len(f['unconnected_tiles']), f['belts_total'], ' '.join(ch), cap, rate))
        if st.r == max(Rs): break
