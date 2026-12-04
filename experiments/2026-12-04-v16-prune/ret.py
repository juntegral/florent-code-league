"""Server v130/v133 replays vs top 5: for each own spike, the moments it has been idle G rounds (no enemy entity on its 8
tiles, the agC definition) — did an enemy come onto its 8 tiles within the next 100 rounds (while it still stood)?
Split by round (<600 / >=600) and by whether an own conveyor/harvester/core touched it."""
import pickle, glob, os, sys, collections
A = '/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/agC/'
G = int(sys.argv[1]) if len(sys.argv) > 1 else 50
T = collections.defaultdict(lambda: [0, 0, 0])   # key -> [idle events, returned within 100, idle spike-rounds saved]
for f in sorted(glob.glob(A + 'cache/*.pkl')):
    us = os.path.basename(f)[-5]
    th = 'B' if us == 'A' else 'A'
    d = pickle.load(open(f, 'rb'))
    N = len(d['rounds'])
    L = d['lifetimes']
    occ = collections.defaultdict(list)
    own = collections.defaultdict(list)
    for x in L:
        end = x['died'] if x['died'] is not None else N
        if x['team'] == th:
            if x['kind'] == 'builder_bot':
                p = [(x['born'], x['x'], x['y'])] + [tuple(q) for q in x.get('path', [])]
                for (a, b) in zip(p, p[1:] + [(end, None, None)]):
                    occ[(a[1], a[2])].append((a[0], b[0]))
            elif x['kind'] != 'mine':
                occ[(x['x'], x['y'])].append((x['born'], end))
        elif x['kind'] in ('conveyor', 'harvester', 'core', 'splitter'):
            own[(x['x'], x['y'])].append((x['born'], end))
    for s in L:
        if s['team'] != us or s['kind'] != 'spike':
            continue
        end = s['died'] if s['died'] is not None else N
        iv = []
        guard = False
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx or dy:
                    iv += occ.get((s['x'] + dx, s['y'] + dy), [])
                    if any(a <= s['born'] + 1 < b for a, b in own.get((s['x'] + dx, s['y'] + dy), [])):
                        guard = True
        iv.sort()
        # walk the spike's life: idle runs
        last = s['born']
        r = s['born']
        busy = [(max(a, s['born']), min(b, end)) for a, b in iv if b > s['born'] and a < end]
        busy.sort()
        t = s['born']
        k = 0
        while t < end:
            # next busy start after t
            nxt = None
            while k < len(busy) and busy[k][1] <= t:
                k += 1
            for a, b in busy[k:]:
                if b > t:
                    nxt = (a, b)
                    break
            if nxt is not None and nxt[0] <= t:
                t = nxt[1]
                continue
            free_until = nxt[0] if nxt else end
            if free_until - t >= G:
                m = t + G
                key = ('late' if m >= 600 else 'early', 'guard' if guard else 'free')
                T[key][0] += 1
                ret = nxt is not None and nxt[0] - m <= 100
                T[key][1] += ret
                T[key][2] += free_until - m
            t = free_until if nxt is None else nxt[0]
            if nxt is None:
                break
for k in sorted(T):
    n, ret, saved = T[k]
    print(G, k, 'idle events %d, enemy back within 100r %d (%.0f%%), idle rounds after the mark %d' % (n, ret, 100.0 * ret / max(1, n), saved))
