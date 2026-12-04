"""wfeat.py OUT.jsonl DIR... : feat.one (experiments/2026-12-04-variance/feat.py) plus opponent-style extras.
seat in file name = focus team. 'th' = the other team."""
import json, os, sys
from multiprocessing import Pool
ROOT = '/home/user/florent-code-league'
sys.path.insert(0, os.path.join(ROOT, 'experiments', '2026-12-04-variance'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'replay'))
import feat  # noqa
from decode import decode  # noqa

KINDS = ('builder_bot', 'harvester', 'conveyor', 'splitter', 'barrier', 'mine', 'gunner', 'sentinel', 'launcher', 'spike')
TUR = ('gunner', 'sentinel', 'launcher', 'spike')


def extra(path, seat):
    d = decode(path, with_entities=True)
    th = 'B' if seat == 'A' else 'A'
    cores = {c['team']: tuple(c['pos']) for c in d['header']['cores']}
    W, H = d['header'].get('width'), d['header'].get('height')
    life = d['lifetimes']; rounds = d['rounds']; ev = d['events']
    team_of = {lf['id']: lf['team'] for lf in life}
    kind_of = {lf['id']: lf['kind'] for lf in life}

    def cheb(team_core, x, y):  # Chebyshev distance to 2x2 core
        cx, cy = cores[team_core]
        dx = 0 if cx <= x <= cx + 1 else min(abs(x - cx), abs(x - cx - 1))
        dy = 0 if cy <= y <= cy + 1 else min(abs(y - cy), abs(y - cy - 1))
        return max(dx, dy)

    def near(team_core, x, y):
        o = 'B' if team_core == 'A' else 'A'
        a, b = cores[team_core], cores[o]
        return (x - a[0]) ** 2 + (y - a[1]) ** 2 < (x - b[0]) ** 2 + (y - b[1]) ** 2
    out = {'W': W, 'H': H}
    for side, tag in ((seat, 'us'), (th, 'them')):
        oth = th if side == seat else seat
        first = {}
        for lf in life:
            if lf['team'] == side and lf['kind'] in KINDS:
                first[lf['kind']] = min(first.get(lf['kind'], 99999), lf['born'])
        out['first_' + tag] = first
        tot = {}
        for lf in life:
            if lf['team'] == side:
                tot[lf['kind']] = tot.get(lf['kind'], 0) + 1
        out['built_' + tag] = tot
        for R in (100, 200, 400):
            if R >= len(rounds):
                continue
            alive = [lf for lf in life if lf['team'] == side and lf['born'] <= R and (lf['died'] is None or lf['died'] > R)]
            k = {}
            for lf in alive:
                k[lf['kind']] = k.get(lf['kind'], 0) + 1
            out['k%d_%s' % (R, tag)] = k
            # structures in the other side's half / near the other core
            st = [lf for lf in alive if lf['kind'] != 'builder_bot']
            out['inv%d_%s' % (R, tag)] = {
                'tur_half': sum(1 for lf in st if lf['kind'] in TUR and near(oth, lf['x'], lf['y'])),
                'bar_half': sum(1 for lf in st if lf['kind'] == 'barrier' and near(oth, lf['x'], lf['y'])),
                'mine_half': sum(1 for lf in st if lf['kind'] == 'mine' and near(oth, lf['x'], lf['y'])),
                'bar_core3': sum(1 for lf in st if lf['kind'] == 'barrier' and cheb(oth, lf['x'], lf['y']) <= 3),
                'tur_core6': sum(1 for lf in st if lf['kind'] in TUR and cheb(oth, lf['x'], lf['y']) <= 6),
                'sent_core6': sum(1 for lf in st if lf['kind'] == 'sentinel' and cheb(oth, lf['x'], lf['y']) <= 6),
                'any_core4': sum(1 for lf in st if cheb(oth, lf['x'], lf['y']) <= 4),
                'harv_half': sum(1 for lf in st if lf['kind'] == 'harvester' and near(oth, lf['x'], lf['y'])),
            }
        # first turret placed in the other half / within 6 of other core
        fh = [lf['born'] for lf in life if lf['team'] == side and lf['kind'] in TUR and near(oth, lf['x'], lf['y'])]
        fs = [lf['born'] for lf in life if lf['team'] == side and lf['kind'] == 'sentinel' and cheb(oth, lf['x'], lf['y']) <= 6]
        out['first_tur_half_' + tag] = min(fh) if fh else None
        out['first_sent_core6_' + tag] = min(fs) if fs else None
    # damage taken by our line/builders by shooter kind, split by period
    fire = {}
    for e in ev:
        if e[1] == 'fire' and e[2] == th:
            p = 'early' if e[0] < 200 else 'late'
            fire[e[3] + '_' + p] = fire.get(e[3] + '_' + p, 0) + 1
    out['them_fire'] = fire
    mines = {'us_victim': 0, 'them_victim': 0}
    for e in ev:
        if e[1] == 'mine':
            v = team_of.get(e[3])
            if v == seat: mines['us_victim'] += 1
            elif v == th: mines['them_victim'] += 1
    out['mines'] = mines
    # who destroyed our builders: builders died count by round window
    bd = [lf['died'] for lf in life if lf['team'] == seat and lf['kind'] == 'builder_bot' and lf['died'] is not None]
    out['our_bdead_r100'] = sum(1 for r in bd if r <= 100)
    # builder attack events on our core / their core by the other team
    out['ti_r'] = {R: (rounds[R][seat]['titanium_collected'], rounds[R][th]['titanium_collected']) for R in (100, 150, 200, 400, 600) if R < len(rounds)}
    return out


def one(job):
    path, ver = job
    g = feat.one(job)
    g['x'] = extra(path, g['seat'])
    g['file'] = os.path.basename(path)
    return g


if __name__ == '__main__':
    out = sys.argv[1]
    jobs = []
    for dr in sys.argv[2:]:
        for f in sorted(os.listdir(dr)):
            if f.endswith('.r26') and os.path.getsize(os.path.join(dr, f)) > 0:
                jobs.append((os.path.join(dr, f), os.path.basename(dr.rstrip('/'))))
    done = set()
    if os.path.exists(out):
        for l in open(out):
            done.add(json.loads(l)['file'])
    jobs = [j for j in jobs if os.path.basename(j[0]) not in done]
    with Pool(2) as p, open(out, 'a') as fh:
        for g in p.imap_unordered(one, jobs):
            fh.write(json.dumps(g, sort_keys=True) + '\n'); fh.flush()
    print('games', len(jobs))
