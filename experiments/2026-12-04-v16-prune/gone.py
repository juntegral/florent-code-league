"""Server v130/v133 vs top 5: an enemy spike dies with our spike beside it. Within the next 100 rounds (while ours stands
or would stand), does an enemy spike / enemy builder come back onto our spike's 8 tiles, and after how many rounds?"""
import pickle, glob, os, collections
A = '/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/agC/'
n = 0
back_spk = []
back_bot = []
for f in sorted(glob.glob(A + 'cache/*.pkl')):
    us = os.path.basename(f)[-5]
    th = 'B' if us == 'A' else 'A'
    d = pickle.load(open(f, 'rb'))
    N = len(d['rounds'])
    L = d['lifetimes']
    espk = [x for x in L if x['team'] == th and x['kind'] == 'spike']
    ospk = [x for x in L if x['team'] == us and x['kind'] == 'spike']
    bots = [x for x in L if x['team'] == th and x['kind'] == 'builder_bot']
    for e in espk:
        if e['died'] is None:
            continue
        D = e['died']
        for s in ospk:
            if max(abs(s['x'] - e['x']), abs(s['y'] - e['y'])) > 1 or s['born'] > D or (s['died'] is not None and s['died'] <= D):
                continue
            n += 1
            nb = lambda x, y: max(abs(x - s['x']), abs(y - s['y'])) <= 1 and (x, y) != (s['x'], s['y'])
            ts = [x['born'] - D for x in espk if D < x['born'] <= D + 100 and nb(x['x'], x['y'])]
            back_spk.append(min(ts) if ts else None)
            tb = []
            for x in bots:
                p = [(x['born'], x['x'], x['y'])] + [tuple(q) for q in x.get('path', [])]
                for (r0, px, py) in p:
                    if D + 1 < r0 <= D + 100 and nb(px, py):
                        tb.append(r0 - D)
                        break
            back_bot.append(min(tb) if tb else None)
print('cases', n)
for name, v in (('enemy spike back', back_spk), ('enemy builder back', back_bot)):
    got = sorted(x for x in v if x is not None)
    print(name, len(got), 'of', n, 'quantiles', [got[int(q * (len(got) - 1))] for q in (0.1, 0.25, 0.5, 0.75, 0.9)] if got else [])
