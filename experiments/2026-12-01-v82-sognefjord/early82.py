"""Early timeline: place events per team up to round R, with Ti stock every 10 rounds.
python3 -I early.py DEC.json R [teams]"""
import json, sys, collections
d = json.load(open(sys.argv[1])); R = int(sys.argv[2]); teams = sys.argv[3] if len(sys.argv) > 3 else 'AB'
ab = {'builder_bot': 'B', 'conveyor': 'c', 'harvester': 'H', 'spike': 'k', 'sentinel': 'S', 'gunner': 'G', 'launcher': 'L',
      'mine': 'm', 'barrier': 'b', 'splitter': 'p'}
kinds = collections.Counter(e[1] for e in d['events'])
print(kinds)
life = {e['id']: e for e in d['lifetimes']}
for t in teams:
    out = []
    for e in d['events']:
        if e[0] > R:
            break
        if e[1] == 'place' and e[3] == t:
            l = life.get(e[2], {})
            out.append('%d%s(%d,%d)%s' % (e[0], ab.get(e[4], e[4]), e[5], e[6], ('x%d' % l['died']) if l.get('died') is not None else ''))
    print(t, ' '.join(out))
    print(t, 'Ti', ' '.join('%d:%d/%d' % (r['r'], r[t]['titanium'], r[t]['titanium_collected']) for r in d['rounds'][:R + 1:10]))
