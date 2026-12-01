import json, sys
d = json.load(open(sys.argv[1])); R = int(sys.argv[2])
print(d['replay'][:12], d['team'], d['core'], 'spawns', d['spawns'][:7], 'deaths', d['deaths'][:7])
for k, ops in d['sched'].items():
    if int(k) > 6: break
    out = []; mv = 0; last = None
    for a in ops:
        if a[0] > R: break
        if a[1] == 'm':
            mv += 1; last = (a[0], a[2], a[3]); continue
        if a[1] == 'b':
            out.append('%d:%s@%d,%d%s' % (a[0], a[2][:3], a[3], a[4], (a[5] or '')[:1]))
        else:
            out.append('%d:%s@%s' % (a[0], a[1], a[2:]))
    print('b%s mv%d last%s | %s' % (k, mv, last, ' '.join(out)))
