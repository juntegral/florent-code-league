"""Opponent behaviour fingerprint per (opp, map, our-version bucket) from decoded replays (tools/replay/decode.py -> rounds).
Run: FLORENT_SCRATCH=<dir with replays/> python3 -I experiments/2026-11-30-regression-check/fingerprint.py
Bucket A = our v46-49, B = v50-55 (scoreboard_rows.jsonl). Opp = the other seat."""
import json, os, sys, collections, statistics as st, subprocess, tempfile
SCR = os.environ.get('FLORENT_SCRATCH', '/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent')
rows = [r for r in map(json.loads, open('ops/scoreboard_rows.jsonl')) if r.get('gid') and r.get('opp') and r.get('seat') and r.get('ver')]
TOP = {'Merch Trader','Pantheon','Fable Maximus','EMPEROR Tung','Clankers','TF','O(1)','Erebus'}
MAPS = ('heimaey','hallands','inari','varanger','tjorn')
Bk = lambda v: 'A' if v <= 49 else 'B'
tmp = tempfile.mkdtemp(); agg = collections.defaultdict(list)
for r in rows:
    if r['opp'] not in TOP or not 46 <= r['ver'] <= 55 or r['map'] not in MAPS: continue
    p = os.path.join(SCR, 'replays', r['gid'] + '.replay26')
    if not os.path.exists(p): continue
    o = os.path.join(tmp, 'x.json')
    subprocess.run([sys.executable, '-I', 'tools/replay/decode.py', p, '--out', o], capture_output=True)
    d = json.load(open(o)); S = 'B' if r['seat'] == 'A' else 'A'; rd = d['rounds']
    def at(n, s, f):
        x = rd[min(n, len(rd) - 1)][s]; return f(x)
    tur = lambda x: sum(v for k, v in x['kinds'].items() if k in ('gunner','sentinel','turret'))
    agg[(r['opp'], r['map'], Bk(r['ver']))].append(dict(
        w=r['result'] == 1.0, rounds=len(rd), ver=r['ver'],
        ob100=at(100, S, lambda x: x['kinds'].get('builder_bot', 0)), oh100=at(100, S, lambda x: x['kinds'].get('harvester', 0)),
        oh250=at(250, S, lambda x: x['kinds'].get('harvester', 0)), ot150=at(150, S, tur),
        oc250=at(250, S, lambda x: x['titanium_collected']), ocf=rd[-1][S]['titanium_collected'], ucf=rd[-1][r['seat']]['titanium_collected'],
        uh100=at(100, r['seat'], lambda x: x['kinds'].get('harvester', 0)), ut250=at(250, r['seat'], lambda x: x['titanium_collected']),
        cond=d['result']['win_condition']))
m = lambda l, k: round(st.median(x[k] for x in l))
print('opp|map|bkt|n|W|opp builders@100|opp harv@100|opp harv@250|opp turrets@150|opp Ti@250|opp Ti final|our Ti final|our harv@100|conds')
for k in sorted(agg):
    l = agg[k]
    print('|'.join(map(str, list(k) + [len(l), sum(x['w'] for x in l)] + [m(l, q) for q in ('ob100','oh100','oh250','ot150','oc250','ocf','ucf','uh100')] + [dict(collections.Counter(x['cond'] for x in l))])))
json.dump({'|'.join(k): v for k, v in agg.items()}, open('experiments/2026-11-30-regression-check/fingerprint.json', 'w'))
