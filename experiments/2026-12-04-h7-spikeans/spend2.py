"""spend.py OUTDIR: what we placed / healed in rounds where an enemy spike by our line had no spike of ours beside it."""
import sys, os, json, collections
sys.path.insert(0, '/home/user/florent-code-league/tools/replay')
from decode import decode
LINE = ('harvester', 'conveyor', 'splitter')
od = sys.argv[1]
TOT = collections.Counter()
for l in open(os.path.join(od, 'res.jsonl')):
    g = json.loads(l)
    seat = g['seat']; th = 'B' if seat == 'A' else 'A'
    bot = os.path.basename(g['bot'].rstrip('/'))
    rep = os.path.join(od, 'rep', '%s_%s_%d.replay26' % (bot, g['pup'], g['seed']))
    d = decode(rep, with_entities=True)
    life = d['lifetimes']
    R = d['rounds']
    open_r = set()
    for s in life:
        if s['team'] != th or s['kind'] != 'spike' or s['born'] > 400:
            continue
        died = s['died'] or len(R)
        bes = any(lf['team'] == seat and lf['kind'] in LINE and max(abs(lf['x'] - s['x']), abs(lf['y'] - s['y'])) <= 1
                  and lf['born'] <= s['born'] < (lf['died'] or 9999) for lf in life)
        if not bes:
            continue
        ans = [lf['born'] for lf in life if lf['team'] == seat and lf['kind'] == 'spike' and
               max(abs(lf['x'] - s['x']), abs(lf['y'] - s['y'])) <= 1 and s['born'] <= lf['born'] <= died]
        end = min(ans) if ans else died
        open_r.update(range(s['born'], end))
    c = collections.Counter()
    for e in d['events']:
        if e[0] not in open_r:
            continue
        if e[1] == 'place' and e[3] == seat:
            k = e[4]
            if k == 'spike':
                k = 'spike_answer' if any(s['team'] == th and s['kind'] == 'spike' and max(abs(s['x'] - e[5]), abs(s['y'] - e[6])) <= 1 and s['born'] <= e[0] < (s['died'] or 9999) for s in life) else 'spike_other'
            c[k] += 1
        elif e[1] == 'heal' and e[3] == seat:
            c['heal'] += 1
    from decode import overlays
    import re
    ov = overlays(rep)
    for r, i, t in ov['stdout']:
        if ov['team'].get(i) != seat:
            continue
        for ln in t.splitlines():
            mm = re.match(r'DL (\d+) \d+ (\S+)', ln)
            if mm and int(mm.group(1)) in open_r and mm.group(2) in ('RAID.spike', 'DEF.bot_spike', 'SIEGE.sentinel', 'SIEGE.heal', 'TRAP', 'HOLE.mine', 'RAID.mine', 'DEF.side_spike', 'SENTRY.spike', 'DEF.heal', 'SENTRY.heal', 'DEF.heal_piece', 'HIT.sentinel', 'DEF.spike_by_wall'):
                c['m:' + mm.group(2)] += 1
    c['_rounds'] = len(open_r)
    TOT.update(c)
    print(g['pup'], dict(c))
print('TOTAL', dict(TOT))
