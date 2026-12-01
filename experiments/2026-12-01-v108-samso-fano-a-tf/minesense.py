"""v108: does the enemy sense our hidden mines? Per decoded server game (tools/replay/decode.py --entities):
  adj   = enemy-builder steps that started orthogonally beside a live mine of ours (it could probe that tile)
  onto  = of those, steps onto that mine tile (walked in: the mine goes off)
  att   = enemy builder attacks on a tile holding our live mine (event 'attack' -> target tile)
  kills = enemy builders that died on a tile where our mine went off that round: walked (1 tile) / thrown (> 1 tile)
  python3 -I minesense.py US_SEAT DECODED.json ..."""
import json
import sys

us = sys.argv[1]
print("game | adj | onto | att | kills walked/thrown")
for p in sys.argv[2:]:
    d = json.load(open(p))
    them = "B" if us == "A" else "A"
    mines = [(l['x'], l['y'], l['born'], l['died'] if l['died'] is not None else 10 ** 6)
             for l in d['lifetimes'] if l['team'] == us and l['kind'] == 'mine']

    def live(x, y, r):
        return any(mx == x and my == y and b < r <= dd for mx, my, b, dd in mines)
    adj = onto = 0
    kw = kt = 0
    for l in d['lifetimes']:
        if l['kind'] != 'builder_bot' or l['team'] != them:
            continue
        p0 = (l['born'], l['x'], l['y'])
        for q in l.get('path', []):
            r, x, y = q
            dist = abs(x - p0[1]) + abs(y - p0[2])
            if dist == 1:
                # was the start tile beside a live mine (other than the destination)? did it step onto one?
                beside = [(p0[1] + a, p0[2] + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                if any(live(bx, by, r) for bx, by in beside):
                    adj += 1
                    if live(x, y, r):
                        onto += 1
            p0 = (r, x, y)
        if l['died'] is not None:
            lx, ly = l['last_x'], l['last_y']
            if any(mx == lx and my == ly and dd == l['died'] for mx, my, b, dd in mines):
                pth = [(l['born'], l['x'], l['y'])] + [tuple(q) for q in l.get('path', [])]
                if len(pth) >= 2 and abs(pth[-1][1] - pth[-2][1]) + abs(pth[-1][2] - pth[-2][2]) > 1:
                    kt += 1
                else:
                    kw += 1
    att = 0
    for e in d['events']:
        if e[1] == 'attack' and e[3] == them and live(e[6], e[7], e[0]):
            att += 1
    print("%s | %d | %d | %d | %d/%d" % (p.split('/')[-1], adj, onto, att, kw, kt))
