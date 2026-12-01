"""Per cell (map, seat) summary of raiders.jsonl. usage: summary.py raiders.jsonl [minver] [--games]"""
import sys, json, statistics as st
from collections import defaultdict

minv = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 70
show = '--games' in sys.argv
cells = defaultdict(list)
for l in open(sys.argv[1]):
    g = json.loads(l)
    if g['ver'] >= minv:
        cells[(g['map'], g['seat'])].append(g)


def med(a):
    return st.median(a) if a else None


for k in sorted(cells):
    G = cells[k]
    W = sum(g['res'] for g in G)
    print('== %s %s  games %d  us W-L %d-%d' % (k[0], k[1], len(G), W, len(G) - W))
    nr = [len(g['raiders']) for g in G]
    print('  raiders/game (enemy builders on our side by r300): median %s, min %d, max %d; games with 0: %d' % (
        med(nr), min(nr), max(nr), nr.count(0)))
    first = [g['raiders'][0] for g in G if g['raiders']]
    if first:
        print('  first raider born r: %s' % sorted(z['born'] for z in first))
        print('  first raider on our side r: %s' % sorted(z['t_half'] for z in first))
        tc = [z['t_core'] for z in first if z['t_core'] is not None]
        print('  first raider reaches core(<=3) r: %s (%d/%d)' % (sorted(tc), len(tc), len(first)))
        print('  first raider birth tiles: %s' % sorted(set(tuple(z['bxy']) for z in first)))
        surv = [(z['died'] is None or z['died'] > 200) for z in first]
        print('  first raider alive at r200: %d/%d; wins among alive %d, among dead %d' % (
            sum(surv), len(surv), sum(g['res'] for g, s in zip([g for g in G if g['raiders']], surv) if s),
            sum(g['res'] for g, s in zip([g for g in G if g['raiders']], surv) if not s)))
        cs = [sum(1 for b in z['builds'] if b[4] == 'core' and b[1] == 'spike') for z in first]
        os_ = [sum(1 for b in z['builds'] if b[4] == 'ours') for z in first]
        print('  first raider spikes near our core: %s; other builds on our side: %s; attacks: %s' % (
            sorted(cs), sorted(os_), sorted(z['attacks'] for z in first)))
        lead = [z['lead'] for z in first if z['lead'][1]]
        print('  lead (steps onto a tile our builder left 1-6 r before / steps on our side to core): %s' % (
            ' '.join('%d/%d' % tuple(t) for t in lead)))
    allr = [z for g in G for z in g['raiders']]
    spk = [sum(1 for b in z['builds'] if b[1] == 'spike' and b[4] == 'core') for z in allr]
    print('  all raiders: %d; spikes near our core by them %d; attacks %d; killed by our mine %d' % (
        len(allr), sum(spk), sum(z['attacks'] for z in allr), sum(1 for z in allr if z['mine'])))
    print('  enemy spikes <=3 of our core by r150 per game: %s; first r: %s' % (
        sorted(g['spikes150'] for g in G), sorted(g['spike1'] for g in G if g['spike1'] is not None)))
    print('  our Ti collected r150 / r300 median: %s / %s' % (med([g['ti150'] for g in G]), med([g['ti300'] for g in G])))
    if show:
        for g in G:
            z = g['raiders'][0] if g['raiders'] else None
            print('   %d %s %s n=%d %s' % (g['ver'], g['gid'][:8], 'W' if g['res'] else 'L', len(g['raiders']),
                  '' if not z else 'born %d %s half %d core %s died %s spikes@core %d att %d' % (
                      z['born'], z['bxy'], z['t_half'], z['t_core'], z['died'],
                      sum(1 for b in z['builds'] if b[4] == 'core' and b[1] == 'spike'), z['attacks'])))
