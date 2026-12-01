"""usage: python3 -I ana.py REPO REPLAY SEAT"""
import json, os, sys, collections
repo, rp, W = sys.argv[1:4]
sys.path.insert(0, os.path.join(repo, 'tools', 'replay'))
sys.path.insert(0, os.path.join(repo, 'experiments', '2026-11-29-top7-study'))
import decode
from extract import analyze
d = decode.decode(rp, with_entities=True)
os_ = 'B' if W == 'A' else 'A'
_, _, sides = analyze(rp)
print('conn_ti', {k: (v or {}).get('conn_ti') for k, v in sides[W]['flow'].items()}, 'opp', {k: (v or {}).get('conn_ti') for k, v in sides[os_]['flow'].items()})
class r: pass
core = [c for c in d['header']['cores'] if c['team'] == W][0]['pos']
ecore = [c for c in d['header']['cores'] if c['team'] != W][0]['pos']
cx, cy = core[0] + 0.5, core[1] + 0.5
def dist(x, y):
    return max(abs(x - core[0] - 0.5) - 0.5, abs(y - core[1] - 0.5) - 0.5)
R = d['rounds']
def at(k, rr):
    rr = min(rr, len(R) - 1)
    return R[rr][W][k] if k in R[rr][W] else R[rr][W]['kinds'].get(k, 0)
print('==', os.path.basename(rp)[:50], 'seat', W, 'core', core,
      'Ti', d['result'][W.lower() + '_titanium_collected'], 'opp', d['result'][os_.lower() + '_titanium_collected'])
print('  r:        ' + ' '.join('%6d' % k for k in (25, 50, 75, 100, 150, 200, 300, 400, 600, 999)))
for k in ('titanium_collected', 'titanium', 'harvester', 'builder_bot', 'conveyor', 'spike', 'mine', 'barrier', 'launcher'):
    print('  %-9s ' % k[:9] + ' '.join('%6d' % at(k, q) for q in (25, 50, 75, 100, 150, 200, 300, 400, 600, 999)))
for k in ('harvester', 'spike', 'builder_bot', 'conveyor'):
    print('  O %-7s ' % k[:7] + ' '.join('%6d' % R[min(q, len(R)-1)][os_]['kinds'].get(k, 0) for q in (25, 50, 75, 100, 150, 200, 300, 400, 600, 999)))
L = d['lifetimes']
hv = sorted([e for e in L if e['team'] == W and e['kind'] == 'harvester'], key=lambda e: e['born'])
print('  harvesters (born-died @x,y d):', ' '.join('%d-%s@%d,%d/%d' % (e['born'], e['died'] if e['died'] is not None else '', e['x'], e['y'], dist(e['x'], e['y'])) for e in hv))
sp = sorted([e for e in L if e['team'] == W and e['kind'] in ('spike', 'mine', 'barrier', 'sentinel', 'launcher')], key=lambda e: e['born'])
print('  defs (kind born-died d):', ' '.join('%s%d-%s/%d' % (e['kind'][0], e['born'], e['died'] if e['died'] is not None else '', dist(e['x'], e['y'])) for e in sp if e['born'] <= 400))
bb = sorted([e for e in L if e['team'] == W and e['kind'] == 'builder_bot'], key=lambda e: e['born'])
print('  builders born:', ' '.join('%d-%s' % (e['born'], e['died'] if e['died'] is not None else '') for e in bb))
eb = [e for e in L if e['team'] != W and e['kind'] in ('spike', 'builder_bot', 'mine', 'sentinel')]
near = sorted([(e['born'], e['kind'][0], dist(e['x'], e['y'])) for e in eb if dist(e['x'], e['y']) <= 10 and e['kind'] != 'builder_bot'])
print('  enemy builds within 10 of winner core (born kind d):', near[:30])
cv = [e for e in L if e['team'] == W and e['kind'] == 'conveyor']
dead = collections.Counter((e['died'] // 100) * 100 for e in cv if e['died'] is not None)
print('  conveyors lost by century:', sorted(dead.items()), ' harv lost:', sorted(collections.Counter((e['died'] // 100) * 100 for e in hv if e['died'] is not None).items()))
