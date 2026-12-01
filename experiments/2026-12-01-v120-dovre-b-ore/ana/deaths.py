"""List entities born/died in a round window. usage: deaths.py DEC.json SEAT R0 R1 [kinds]"""
import sys
sys.path.insert(0, sys.argv[0].rsplit('/', 1)[0])
from common import load

d = load(sys.argv[1])
seat = sys.argv[2]
r0, r1 = int(sys.argv[3]), int(sys.argv[4])
kinds = sys.argv[5].split(',') if len(sys.argv) > 5 else None
ev = []
for e in d['lifetimes']:
    if kinds and e['kind'] not in kinds:
        continue
    who = 'us' if e['team'] == seat else 'TH'
    if r0 <= e['born'] <= r1:
        ev.append((e['born'], '+', who, e['kind'], (e['x'], e['y']), e['id']))
    if e['died'] is not None and r0 <= e['died'] <= r1:
        ev.append((e['died'], '-', who, e['kind'], (e.get('last_x', e['x']), e.get('last_y', e['y'])), e['id']))
for x in sorted(ev):
    print(*x)
