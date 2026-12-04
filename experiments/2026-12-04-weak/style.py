"""style.py FEAT.. : opponent style per team. In our games (file label without x / T5 prefix) the opponent is 'them';
in x-games (focus = that team) and T5 games, see flags. Medians; 'n/a' first-times count as 1000."""
import json, sys, statistics as st
groups = {}
for f in sys.argv[1:]:
    for l in open(f):
        g = json.loads(l); lab = g['file'].split('_')[0]
        if lab.startswith('w'):
            continue
        if lab.startswith('x'):
            side = 'us'; key = 'vsOthers:' + lab[1:].replace('Erebus', '').replace('Chiki', '').replace('TF', '')
        elif lab.startswith('T5'):
            side = 'them'; key = 'T5vsUs:' + lab[2:]
        else:
            side = 'them'; key = 'vsUs:' + ''.join(c for c in lab if not c.isdigit()).replace('v', '')
        groups.setdefault(key, []).append((g, side))
def med(v):
    return '%5.0f' % st.median(v) if v else '    -'
cols = ['spk1', 'lau1', 'sen1', 'gun1', 'min1', 'bar1', 'turHalf1', 'senCore6_1', 'spk#', 'lau#', 'sen#', 'gun#', 'mine#', 'bar#', 'bld#', 'harv100', 'bld100', 'tc100', 'tc200', 'turHalf200', 'barCore3_200', 'mineHalf200', 'sentCore6_400']
print('%-22s %3s ' % ('group', 'n') + ' '.join('%5s' % c[:5] for c in cols))
for k in sorted(groups):
    rows = groups[k]
    def F(g, s):
        x = g['x']; o = 'us' if s == 'us' else 'them'
        fi = x['first_' + o]; bu = x['built_' + o]
        k1 = x.get('k100_' + o, {}); i2 = x.get('inv200_' + o, {}); i4 = x.get('inv400_' + o, {})
        ti = x['ti_r']; idx = 0 if s == 'us' else 1
        return [fi.get('spike', 1000), fi.get('launcher', 1000), fi.get('sentinel', 1000), fi.get('gunner', 1000), fi.get('mine', 1000), fi.get('barrier', 1000),
                x['first_tur_half_' + o] or 1000, x['first_sent_core6_' + o] or 1000,
                bu.get('spike', 0), bu.get('launcher', 0), bu.get('sentinel', 0), bu.get('gunner', 0), bu.get('mine', 0), bu.get('barrier', 0), bu.get('builder_bot', 0),
                k1.get('harvester', 0), k1.get('builder_bot', 0), ti.get('100', [0, 0])[idx], ti.get('200', [0, 0])[idx],
                i2.get('tur_half', 0), i2.get('bar_core3', 0), i2.get('mine_half', 0), i4.get('sent_core6', 0)]
    vals = [F(g, s) for g, s in rows]
    print('%-22s %3d ' % (k, len(rows)) + ' '.join(med([v[i] for v in vals]) for i in range(len(cols))))
