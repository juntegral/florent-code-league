"""Per-game list for TF (and others) on given maps with opponent first turret round, our/opp attacks, time. Run: python3 -I tf_games.py OPP MAP..."""
import json, os, sys, glob, subprocess, tempfile
SCR = os.environ.get('FLORENT_SCRATCH', '/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent')
opp, maps = sys.argv[1], sys.argv[2:]
rows = [r for r in map(json.loads, open('ops/scoreboard_rows.jsonl')) if r.get('gid') and r.get('opp') == opp and r.get('map') in maps and r.get('ver') and 46 <= r['ver'] <= 56]
when = {}
for f in glob.glob('ops/cache/match_info/*.json'):
    m = json.load(open(f)).get('match') or {}; when[m.get('id')] = (m.get('completedAt') or '')[5:16]
tmp = tempfile.mkdtemp()
print('ver|time|map|seat|res|rounds|cond|opp first turret (r,kind)|opp turrets@150|opp core dmg r<=150|our attacks@150|our builders@100|our core dmg')
for r in sorted(rows, key=lambda r: (r['map'], when.get(r['match_id'], ''))):
    p = os.path.join(SCR, 'replays', r['gid'] + '.replay26')
    if not os.path.exists(p): continue
    o = os.path.join(tmp, 'x.json'); subprocess.run([sys.executable, '-I', 'tools/replay/decode.py', p, '--out', o], capture_output=True)
    d = json.load(open(o)); S = 'B' if r['seat'] == 'A' else 'A'; U = r['seat']; rd = d['rounds']; at = lambda n: rd[min(n, len(rd) - 1)]
    ft = min(((e[0], e[4]) for e in d['events'] if e[1] == 'place' and e[3] == S and e[4] in ('gunner', 'sentinel')), default=None)
    print('|'.join(map(str, [r['ver'], when.get(r['match_id']), r['map'], U, 'W' if r['result'] == 1.0 else 'L', len(rd), d['result']['win_condition'], ft,
        sum(v for k, v in at(150)[S]['kinds'].items() if k in ('gunner', 'sentinel')), at(150)[S]['dmg_taken'], at(150)[U]['attacks'], at(100)[U]['kinds'].get('builder_bot', 0), at(150)[U]['dmg_taken']])))
