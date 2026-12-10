"""classify.py : classify every lost server game in the on-disk feature files by RULE.txt. Prints a markdown table + totals.
Sources: A = ../2026-12-04-weak/feat_ladder.jsonl (our games, ladder v130-v140, own-seat files only, 'x*' rows are other teams),
B = ../2026-12-04-weak/feat_top5_v139.jsonl (top-5 teams, 35 games), C = ../2026-12-04-v149health/loss.jsonl (v149 vs top 5, 35 games)."""
import json, os, sys, collections
H = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(H, '..', '2026-12-04-weak')
SENS = len(sys.argv) > 1 and sys.argv[1] == 'sens'
SP, LN, RT = (2, 10, 1.0) if SENS else (3, 20, 0.8)
meta = {}
for l in open(os.path.join(W, 'meta_ours.jsonl')):
    g = json.loads(l); meta[os.path.basename(g['file'])] = g
rows = []

def cls(win_wc, hit, tie_ok, esp, lines, ratio, ecore):
    if win_wc == 'core_destroyed':
        return ('D1', 'our core killed') if hit else ('U', 'core_destroyed without first hit')
    if win_wc != 'titanium_collected':
        return 'T', win_wc
    if ratio is None:
        return 'U', 'no r200 checkpoint'
    contact = esp >= SP or lines >= LN
    if contact and ratio < RT:
        return 'D2', ''
    if ecore:
        return 'A', ''
    if not contact:
        return 'E', ''
    return 'U', 'contact, ratio>=%.1f' % RT

for src, name in (('feat_ladder.jsonl', 'A'), ('feat_top5_v139.jsonl', 'B')):
    for l in open(os.path.join(W, src)):
        g = json.loads(l)
        if g['file'].startswith('x') or g['win']: continue
        # B's T5TF games are the same server matches as A's TF139 games (same map, turns, first core hit): count once
        if name == 'B' and g['file'].startswith('T5TF') and any(r['map'] == g['map'] and r['opp'] == 'TF' and r['ev'].split(';')[0].endswith(str(g['first_core_hit']) + ' by sentinel') or (r['map'] == g['map'] and r['opp'] == 'TF' and 'r%s' % g['first_ecore_hit'] in r['ev']) for r in rows): continue
        m = meta.get(g['file'], {}); c2 = g['cp'].get('200')
        ratio = (c2['tc_us'] / c2['tc_them']) if c2 and c2['tc_them'] else None
        esp, lines = (c2['espk_half'], c2['line_lost']) if c2 else (0, 0)
        hit = g['first_core_hit']
        k, why = cls(g['wc'], hit, True, esp, lines, ratio, g['first_ecore_hit'] is not None)
        us_opp = m.get('B' if g['seat'] == 'A' else 'A', g['file'].split('_')[0])
        if g['wc'] == 'core_destroyed':
            ev = 'core dead r%d, first hit r%s by %s; Ti@200 %s' % (g['turns'], hit, max(g['core_hits'], key=g['core_hits'].get) if g['core_hits'] else '?', '%.2f' % ratio if ratio is not None else '-')
        else:
            ev = 'r200 Ti %.2f, enemy spikes on our half %s, lines lost %s, our linked %s vs %s%s' % (ratio, esp, lines, c2['conn_us'], c2['conn_them'], '; our raid hit enemy core r%s' % g['first_ecore_hit'] if g['first_ecore_hit'] is not None else '') if c2 else 'ended r%d' % g['turns']
        rows.append(dict(src=name, mid=(m.get('mid') or '')[:8], file=g['file'].replace('.r26', ''), map=g['map'], opp=us_opp, ver=g['ver'], k=k, why=why, ev=ev, mines=g['x']['built_us'].get('mine', 0), fmine=g['x']['first_us'].get('mine'), mvic=g['x']['mines']['them_victim']))
for l in open(os.path.join(H, '..', '2026-12-04-v149health', 'loss.jsonl')):
    g = json.loads(l)
    if g['win']: continue
    e = g['enemy_spikes_our_half']; e200 = [s for s in e if s['born'] <= 200]
    esp = len(e200); lines = sum(s['kills'] for s in e200)
    eco = g['eco'].get('200'); ratio = (eco['us_tc'] / eco['them_tc']) if eco and eco['them_tc'] else None
    k, why = cls(g['wc'], g['first_core_dmg'], True, esp, lines, ratio, False)
    if g['wc'] == 'core_destroyed':
        ev = 'core dead r%d, first core dmg r%s %s' % (g['turns'], g['first_core_dmg'], list(g['core_hits'])[:1])
    else:
        ev = 'r200 Ti %s, enemy spikes (born<=200) %d killing %d of ours, our linked %s vs %s' % ('%.2f' % ratio if ratio is not None else '-', esp, lines, eco and eco['us_link'], eco and eco['them_link'])
    m = g['our_mines']
    rows.append(dict(src='C', mid='', file=g['game'], map=g['map'], opp=g['opp'], ver=149, k=k, why=why, ev=ev, mines=m['n'] if isinstance(m, dict) else m, fmine=None, mvic=None))
print('| src | match | file | map | opponent | our ver | class | evidence |')
print('|---|---|---|---|---|---|---|---|')
for r in rows:
    print('| %s | %s | %s | %s | %s | %s | %s | %s%s |' % (r['src'], r['mid'], r['file'], r['map'], r['opp'], r['ver'], r['k'], r['ev'], (' [' + r['why'] + ']') if r['why'] else ''))
cnt = collections.Counter(r['k'] for r in rows)
print(); print('TOTAL', len(rows), dict(cnt))
for s in 'ABC':
    cs = collections.Counter(r['k'] for r in rows if r['src'] == s); print(s, sum(cs.values()), dict(cs))
n = len(rows); d = cnt['D1'] + cnt['D2']
print('defense share all %d/%d = %.0f%%, strict core %d/%d = %.0f%%' % (d, n, 100 * d / n, cnt['D1'], n, 100 * cnt['D1'] / n))
json.dump(rows, open(os.path.join(H, 'classified%s.json' % ('_sens' if SENS else '')), 'w'))
