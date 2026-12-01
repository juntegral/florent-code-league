"""Every raider of every game of one cell. usage: pergame.py raiders.jsonl MAP SEAT [minver]"""
import sys, json

minv = int(sys.argv[4]) if len(sys.argv) > 4 else 70
for l in open(sys.argv[1]):
    g = json.loads(l)
    if g['map'] != sys.argv[2] or g['seat'] != sys.argv[3] or g['ver'] < minv:
        continue
    print('%d %s %s r%d spikes150=%d ti150=%d' % (g['ver'], g['gid'][:8], 'W' if g['res'] else 'L', g['rounds'],
                                                    g['spikes150'], g['ti150']))
    for z in g['raiders']:
        cs = [b for b in z['builds'] if b[1] == 'spike' and b[4] == 'core']
        print('   born %3d %-8s half %3d core %4s died %4s%s coreSpk %d (first %s) ourSide %d att %d' % (
            z['born'], '%d,%d' % tuple(z['bxy']), z['t_half'], z['t_core'], z['died'],
            ' MINE@%d,%d' % tuple(z['mine'][1:]) if z['mine'] else '', len(cs), cs[0][0] if cs else '-',
            sum(1 for b in z['builds'] if b[4] == 'ours'), z['attacks']))
