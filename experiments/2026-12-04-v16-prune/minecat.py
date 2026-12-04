"""Our mines in the 70 server replays (agC cache): count / Ti / enemy builders killed, by result, side, round bucket."""
import pickle, glob, os, sys, collections
A = '/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/agC/'
sys.path.insert(0, A)
from ledger import ledger
from game import side
T = collections.defaultdict(lambda: [0, 0, 0])
for f in sorted(glob.glob(A + 'cache/*.pkl')):
    n = os.path.basename(f)[:-4]
    us = n[-1]
    d = pickle.load(open(f, 'rb'))
    res = 'W' if d['result']['winner'] == us else 'L'
    out, h, a = ledger(d, us)
    mines = {x[5]: x for x in out if x[1] == 'mine'}
    kills = collections.Counter(e[2] for e in d['events'] if e[1] == 'mine' and e[2] in mines)
    for i, (r, k, x, y, c, _) in mines.items():
        s = side(d, us, x, y)
        b = '<150' if r < 150 else ('150-399' if r < 400 else ('400-599' if r < 600 else '600+'))
        for key in ((res, s, b), ('all', s, b)):
            T[key][0] += 1
            T[key][1] += c
            T[key][2] += kills[i]
for k in sorted(T):
    print(k, 'n=%d ti=%d kills=%d' % tuple(T[k]))
