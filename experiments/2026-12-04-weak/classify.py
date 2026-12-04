"""classify.py FEAT META : one row per game of our matches. Class:
 core_kill(sentinel|gunner|builder|spike) by the main shooter at our core; we_kill; econ-nocontact (no turret of either side
 by r400 within ... -> turrets total 0 per match info); econ-raided (our line pieces killed by enemy >= 20 by r300 handled in linek);
 else econ."""
import json, sys
meta = {}
for l in open(sys.argv[2]):
    g = json.loads(l); meta[g['file'].split('/')[-1]] = g
rows = [json.loads(l) for l in open(sys.argv[1])]
rows = [g for g in rows if not g['file'].startswith('x')]
rows.sort(key=lambda g: g['file'])
print('| match | map | seat | res | end | Ti@200 | Ti@1000 | linked150 us-them | espk_half200 | lineLost200 | first enemy sentinel | class |')
print('|---|---|---|---|---|---|---|---|---|---|---|---|')
for g in rows:
    m = meta[g['file']]; us = g['seat']; th = 'B' if us == 'A' else 'A'
    cp = g['cp']; c2 = cp.get('200') or {}; c15 = cp.get('150') or {}
    tu, tt = m['tur' + us] or {}, m['tur' + th] or {}
    notur = not tu.get('spike') and not tt.get('spike') and not tu.get('sentinel') and not tt.get('sentinel')
    hits = g['core_hits']
    if g['win']:
        cls = 'WIN ' + ('core' if g['wc'] == 'core_destroyed' else 'econ')
    elif g['wc'] == 'core_destroyed':
        k = max(hits, key=hits.get) if hits else '?'
        cls = 'core kill (%s, first hit r%s)' % (k, g['first_core_hit'])
    elif notur:
        cls = 'econ, no contact'
    else:
        cls = 'econ tiebreak (contact)'
    r2 = c2.get('tc_us', 0) / c2['tc_them'] if c2.get('tc_them') else None
    print('| %s | %s | %s | %s | %s r%d | %s | %.2f | %s-%s | %s | %s | %s | %s |' % (
        g['file'].split('_')[0], g['map'], us, 'W' if g['win'] else 'L', g['wc'][:9], g['turns'],
        '%.2f' % r2 if r2 is not None else '-', g['tc_us'] / max(1, g['tc_them']), c15.get('conn_us'), c15.get('conn_them'),
        c2.get('espk_half'), c2.get('line_lost'), g['x']['first_them'].get('sentinel'), cls))
