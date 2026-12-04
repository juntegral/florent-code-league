"""ans.py OUTDIR... : per run dir (res.jsonl + rep/), enemy spikes beside our line pieces (born <= r400): delay to our
spike beside (cheb<=1), never answered, our line pieces killed by enemy spike fire, Ti collected r200/r400 (ours)."""
import sys, os, json, glob
sys.path.insert(0, '/home/user/florent-code-league/tools/replay')
from decode import decode
import statistics as stt

LINE = ('harvester', 'conveyor', 'splitter')


def one(rep, seat):
    th = 'B' if seat == 'A' else 'A'
    d = decode(rep, with_entities=True)
    R = d['rounds']
    life = d['lifetimes']
    killed = set()
    for e in d['events']:
        if e[1] == 'damage' and e[3] == seat and e[4] in LINE and e[8] is not None and e[8] <= 0:
            killed.add((e[0], e[5], e[6]))
    fires = {}
    for e in d['events']:
        if e[1] == 'fire' and e[2] == th and e[3] == 'spike':
            fires.setdefault((e[4], e[5]), []).append((e[0], e[6], e[7]))
    out = []
    lk = 0
    for s in life:
        if s['team'] != th or s['kind'] != 'spike' or s['born'] > 400:
            continue
        died = s['died'] or len(R)
        k = sum(1 for (r, x, y) in fires.get((s['x'], s['y']), []) if (r, x, y) in killed and s['born'] <= r <= died)
        lk += k
        # beside a live line piece of ours at birth, or killed one
        bes = any(lf['team'] == seat and lf['kind'] in LINE and max(abs(lf['x'] - s['x']), abs(lf['y'] - s['y'])) <= 1
                  and lf['born'] <= s['born'] < (lf['died'] or 9999) for lf in life)
        if not (k or bes):
            continue
        ans = [lf['born'] for lf in life if lf['team'] == seat and lf['kind'] == 'spike' and
               max(abs(lf['x'] - s['x']), abs(lf['y'] - s['y'])) <= 1 and s['born'] <= lf['born'] <= died]
        out.append({'xy': (s['x'], s['y']), 'born': s['born'], 'life': died - s['born'], 'k': k,
                    'ans': (min(ans) - s['born']) if ans else None, 'n_ans': len(ans)})
    T = len(R)
    ti = [R[min(r, T - 1)][seat].get('titanium_collected') for r in (200, 400)]
    return out, lk, ti, T


def main():
    for od in sys.argv[1:]:
        res = [json.loads(l) for l in open(os.path.join(od, 'res.jsonl'))]
        allsp, LK, TI2, TI4, W = [], 0, [], [], 0
        rows = []
        for g in res:
            if g.get('fail'):
                continue
            bot = os.path.basename(g['bot'].rstrip('/'))
            rep = os.path.join(od, 'rep', '%s_%s_%d.replay26' % (bot, g['pup'], g['seed']))
            if not os.path.exists(rep):
                continue
            sp, lk, ti, T = one(rep, g['seat'])
            allsp += sp; LK += lk; TI2.append(ti[0] or 0); TI4.append(ti[1] or 0); W += g['win']
            dl = [s['ans'] for s in sp if s['ans'] is not None]
            rows.append('%-22s %s r%-4d Ti200 %5s Ti400 %5s spikes %2d ans %2d never %2d delays %s linekills %d' % (
                g['pup'], 'W' if g['win'] else 'L', T, ti[0], ti[1], len(sp), len(dl), len(sp) - len(dl),
                sorted(dl), lk))
        dl = [s['ans'] for s in allsp if s['ans'] is not None]
        print('==', od)
        print('\n'.join(rows))
        print('TOTAL games %d wins %d | spikes %d answered %d never %d median delay %s mean %.1f | linekills %d | Ti200 sum %d Ti400 sum %d' % (
            len(rows), W, len(allsp), len(dl), len(allsp) - len(dl), stt.median(dl) if dl else None,
            (sum(dl) / len(dl)) if dl else 0, LK, sum(TI2), sum(TI4)))


main()
