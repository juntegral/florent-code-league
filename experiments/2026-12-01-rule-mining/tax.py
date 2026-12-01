"""Cost-scale tax per building category from decoded server replays (decode.py --entities JSON).
For every purchase p (build or builder spawn) of a team, the price paid is floor(base_p * scale/100) (R-SCALE-01).
The share of that price caused by the living buildings of category X is base_p * (sum of X's contributions)/100.
Summed over the game this is the Ti that category X cost the team in higher prices ("tax"), on top of X's own price.
usage: tax.py OUT.jsonl DECODED.json ...   (each line: game, team, spend, base, tax by category, counts)"""
import json, sys, math, collections
BASE = {'conveyor': 3, 'splitter': 6, 'barrier': 3, 'mine': 6, 'harvester': 20, 'launcher': 20, 'spike': 20, 'builder_bot': 30, 'gunner': 20, 'sentinel': 30}
C = {'conveyor': 1, 'splitter': 1, 'barrier': 1, 'mine': 1, 'harvester': 5, 'launcher': 10, 'spike': 10, 'builder_bot': 20, 'gunner': 20, 'sentinel': 20}
out = open(sys.argv[1], 'w')
for path in sys.argv[2:]:
    try:
        d = json.load(open(path))
    except Exception as ex:
        print('skip', path, ex); continue
    for T in ('A', 'B'):
        L = [e for e in d.get('lifetimes', []) if e['team'] == T and e['kind'] in BASE]
        ev = []
        for e in L:
            if e['born'] < 0:
                continue
            ev.append((e['born'], 1, 'b', e))
            if e['died'] is not None:
                ev.append((e['died'], 2, 'd', e))
        ev.sort(key=lambda x: (x[0], x[1]))
        alive = collections.Counter(); spend = 0; base = 0; tax = collections.Counter(); built = collections.Counter()
        own_price = collections.Counter()
        for r, _, k, e in ev:
            kind = e['kind']
            if k == 'b':
                sc = 100 + sum(C[x] * n for x, n in alive.items())
                price = math.floor(BASE[kind] * sc / 100)
                spend += price; base += BASE[kind]; own_price[kind] += price; built[kind] += 1
                for x, n in alive.items():
                    tax[x] += BASE[kind] * C[x] * n / 100
                alive[kind] += 1
            else:
                alive[kind] -= 1
        end_alive = {x: n for x, n in alive.items() if n}
        res = d.get('result', {})
        out.write(json.dumps({'file': path.split('/')[-1], 'team': T, 'winner': res.get('winner'), 'cond': res.get('win_condition'),
                              'turns': res.get('turns'), 'spend': spend, 'base': base, 'tax': {k: round(v, 1) for k, v in tax.items()},
                              'own_price': dict(own_price), 'built': dict(built), 'end_alive': end_alive}) + '\n')
