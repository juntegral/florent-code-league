"""Server replays: our harvester / conveyor / splitter beside an enemy spike. HP after each 12-damage hit, our heals on
them (HP at heal time), fate. Tests whether heal_piece's near window (9-16 HP) is ever reached."""
import sys, os, glob, json, collections
sys.path.insert(0, '/home/user/florent-code-league/.claude/worktrees/agent-a4633e38e8d9ad07f/tools/replay')
import decode
S = '/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad'
PIECE = ('harvester', 'conveyor', 'splitter')
dirs = sys.argv[1:]
for dname in dirs:
    post = collections.Counter()      # (kind, hp after spike hit)
    healhp = collections.Counter()    # (kind, hp before heal)
    nheal = 0
    pieces = 0
    died = 0
    survived_heal = 0
    died_after_heal = 0
    for f in sorted(glob.glob(S + '/' + dname + '/*.r26')):
        seat = os.path.basename(f)[:-4].rsplit('_', 1)[1]
        d = decode.decode(f)
        ents = {}
        bytile = {}
        espk = set()
        hp = {}
        mx = {}
        touched = set()
        healed = set()
        for ev in d['events']:
            r, k = ev[0], ev[1]
            if k == 'place':
                _, _, i, t, kind, x, y, h = ev
                ents[i] = (t, kind, x, y)
                hp[i] = h
                mx[i] = max(mx.get(i, 0), h)
                if kind != 'builder_bot':
                    bytile[(x, y)] = i
                if kind == 'spike' and t != seat:
                    espk.add((x, y))
            elif k == 'remove':
                i = ev[2]
                e = ents.pop(i, None)
                if e:
                    if bytile.get((e[2], e[3])) == i:
                        del bytile[(e[2], e[3])]
                    if e[1] == 'spike' and e[0] != seat:
                        espk.discard((e[2], e[3]))
                    if i in touched:
                        died += 1
                        if i in healed:
                            died_after_heal += 1
            elif k == 'damage':
                _, _, i, t, kind, x, y, dd, h = ev
                hp[i] = h
                if t == seat and kind in PIECE and any((x + a, y + b) in espk for a in (-1, 0, 1) for b in (-1, 0, 1)):
                    if i not in touched:
                        touched.add(i)
                        pieces += 1
                    if dd == -12:
                        post[(kind, h)] += 1
            elif k == 'heal':
                _, _, bi, t, bx, by, tx, ty = ev
                i = bytile.get((tx, ty))
                if t == seat and i is not None and i in touched and i in ents:
                    healhp[(ents[i][1], hp[i])] += 1
                    nheal += 1
                    healed.add(i)
                    hp[i] = min(mx.get(i, 30), hp[i] + 4)
    print('==', dname, 'pieces', pieces, 'died', died, 'healed pieces', 'heals', nheal, 'died after heal', died_after_heal)
    print(' post-hit hp:', sorted(post.items()))
    print(' hp at heal:', sorted(healhp.items()))
