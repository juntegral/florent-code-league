"""Summarise tax.jsonl by side (us / opponent team). usage: taxsum.py SEL.jsonl TAX.jsonl [map-filter]"""
import json, sys, collections
sel = {json.loads(l)['gid']: json.loads(l) for l in open(sys.argv[1])}
flt = sys.argv[3] if len(sys.argv) > 3 else None
agg = collections.defaultdict(lambda: collections.defaultdict(list))
K = ('mine', 'barrier', 'conveyor', 'splitter', 'launcher', 'spike', 'builder_bot', 'harvester', 'gunner', 'sentinel')
for l in open(sys.argv[2]):
    t = json.loads(l); gid = t['file'][:-5]; s = sel[gid]
    if flt and s['map'] != flt:
        continue
    who = 'us vs ' + s['opp'] if t['team'] == s['seat'] else s['opp']
    a = agg[who]
    a['n'].append(1); a['spend'].append(t['spend']); a['base'].append(t['base']); a['turns'].append(t['turns'] or 0)
    for k in K:
        a['tax_' + k].append(t['tax'].get(k, 0)); a['built_' + k].append(t['built'].get(k, 0))
        a['own_' + k].append(t['own_price'].get(k, 0)); a['end_' + k].append(t['end_alive'].get(k, 0))
for who, a in sorted(agg.items()):
    n = len(a['n'])
    m = lambda k: sum(a[k]) / n
    print(f"{who}: games {n}, mean rounds {m('turns'):.0f}, spend {m('spend'):.0f}, base {m('base'):.0f}, total tax {sum(m('tax_'+k) for k in K):.0f}")
    for k in K:
        if m('built_' + k) > 0.05:
            print(f"   {k:11s} built {m('built_'+k):6.1f}  own price {m('own_'+k):7.1f}  tax on later buys {m('tax_'+k):7.1f}  alive at end {m('end_'+k):5.1f}")
