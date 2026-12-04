"""Per replay: our harvesters built, died beside an enemy spike (Chebyshev 1, alive at death), median rounds from that
spike's birth to the death; our heals on harvester tiles; Ti collected (us, them) at r200/500/end.
  python3 -I experiments/2026-12-04-fablepup/hcount.py US REPLAY [REPLAY ...]     (US = our seat, A or B)"""
import os
import statistics
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'replay'))
import decode
us = sys.argv[1]
them = 'B' if us == 'A' else 'A'
tot = [0, 0, 0]
for p in sys.argv[2:]:
    d = decode.decode(p, with_entities=True)
    lt = d['lifetimes']
    spikes = [e for e in lt if e['team'] == them and e['kind'] == 'spike']
    hs = [e for e in lt if e['team'] == us and e['kind'] == 'harvester']
    died, gaps = 0, []
    for h in hs:
        if h['died'] is None:
            continue
        sp = [s for s in spikes if (s['born'] or 0) <= h['died'] and (s['died'] is None or s['died'] >= h['died'])
              and max(abs(s['x'] - h['x']), abs(s['y'] - h['y'])) <= 1]
        if sp:
            died += 1
            gaps.append(h['died'] - max(s['born'] for s in sp))
    htiles = {}
    for h in hs:
        htiles.setdefault((h['x'], h['y']), []).append((h['born'], h['died'] if h['died'] is not None else 99999))
    heals = 0
    for e in d['events']:
        if e[1] == 'heal' and e[3] == us:
            t = (e[6], e[7])
            if any(b <= e[0] <= dd for b, dd in htiles.get(t, [])):
                heals += 1
    R = d['rounds']
    def coll(r):
        r = min(r, len(R) - 1)
        return R[r][us]['titanium_collected'], R[r][them]['titanium_collected']
    print('%-45s harv %3d died_by_spike %3d med_gap %4s heals_on_harv %4d coll@200 %s @500 %s end %s' % (
        p.split('/')[-1][:45], len(hs), died, statistics.median(gaps) if gaps else '-', heals, coll(200), coll(500), coll(99999)))
    tot[0] += len(hs); tot[1] += died; tot[2] += heals
print('TOTAL harv %d died_by_spike %d heals_on_harv %d' % tuple(tot))
