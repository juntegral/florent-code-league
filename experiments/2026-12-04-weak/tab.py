import json, sys
rows = [json.loads(l) for l in open(sys.argv[1])]
filt = sys.argv[2] if len(sys.argv) > 2 else ''
rows = [g for g in rows if g['file'].startswith(filt) or not filt]
rows.sort(key=lambda g: g['file'])
def rat(a, b): return '%.2f' % (a / b) if b else 'inf'
print('file W wc turns | ti200 ratio | conn150 us-them | harv150 us/them | bld100 us/them | espk_half200 | raidK200 lineLost200 | firstSentThem firstTurHalfThem | them k200 tur | core hits by')
for g in rows:
    cp = {int(k): v for k, v in g['cp'].items()}; x = g['x']
    c2 = cp.get(200) or cp.get(150) or cp.get(100) or {}
    c15 = cp.get(150) or {}
    c1 = cp.get(100) or {}
    k2 = x.get('k200_them', {})
    tur = '/'.join(str(k2.get(k, 0)) for k in ('spike', 'sentinel', 'launcher', 'gunner', 'barrier', 'mine'))
    print(g['file'][:-4], 'W' if g['win'] else 'L', g['wc'][:5], g['turns'], '|',
          rat(c2.get('tc_us', 0), c2.get('tc_them', 0)), '|', c15.get('conn_us'), '-', c15.get('conn_them'), '|',
          c15.get('harv_us'), '/', c15.get('harv_them'), '|', c1.get('bld_us'), '/', c1.get('bld_them'), '|',
          c2.get('espk_half'), '|', c2.get('raid_kills'), c2.get('line_lost'), '|', x['first_them'].get('sentinel'),
          x['first_tur_half_them'], '|', tur, '|', g['core_hits'], g['first_core_hit'],
          'final', g['tc_us'], g['tc_them'])
