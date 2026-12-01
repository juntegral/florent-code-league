"""Does the enemy notice our hidden mines? Over games: enemy builder steps that end orthogonally next to a live mine of
ours, steps onto one (the bot dies there), and enemy builder attacks on a mine tile.  usage: mineaware.py games.txt decdir"""
import sys, os
sys.path.insert(0, sys.argv[0].rsplit('/', 1)[0])
from common import load

games = [l.split() for l in open(sys.argv[1])]
dec = sys.argv[2]
tot = {'adj': 0, 'onto': 0, 'att': 0, 'games': 0}
for gid, seat, r, v in games:
    p = os.path.join(dec, gid + '.json')
    if not os.path.exists(p):
        continue
    d = load(p)
    them = 'A' if seat == 'B' else 'B'
    mines = [(e['x'], e['y'], e['born'], e['died'] if e['died'] is not None else 10 ** 6) for e in d['lifetimes'] if e['team'] == seat and e['kind'] == 'mine']
    if not mines:
        continue
    tot['games'] += 1
    adj = onto = 0
    for e in d['lifetimes']:
        if e['kind'] != 'builder_bot' or e['team'] != them:
            continue
        for pr, x, y in e.get('path') or []:
            for mx, my, mb, md in mines:
                if mb < pr <= md:
                    if (mx, my) == (x, y):
                        onto += 1
                    elif abs(mx - x) + abs(my - y) == 1:
                        adj += 1
    att = 0
    for ev in d['events']:
        if ev[1] == 'attack' and ev[3] == them and len(ev) >= 8:
            tx, ty = ev[6], ev[7]
            for mx, my, mb, md in mines:
                if (mx, my) == (tx, ty) and mb <= ev[0] <= md:
                    att += 1
    tot['adj'] += adj; tot['onto'] += onto; tot['att'] += att
    print(gid[:8], seat, v, 'adj', adj, 'onto', onto, 'att', att)
print(tot)
