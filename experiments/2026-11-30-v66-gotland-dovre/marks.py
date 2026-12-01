"""stdout marks of one team between rounds: marks.py REPO REPLAY TEAM R0 R1 [grep...]; prints counts of first words then lines"""
import collections, os, sys
repo, rp, team, r0, r1 = sys.argv[1:6]
pats = sys.argv[6:]
sys.path.insert(0, os.path.join(repo, 'tools', 'replay'))
import decode
d = decode.decode(rp, with_entities=False)
c = collections.Counter()
lines = []
for e in d['events']:
    if e[1] in ('stdout', 'stdout_error') and e[3] == team and int(r0) <= e[0] <= int(r1):
        for ln in e[5].splitlines():
            w = ' '.join(ln.split()[:2])
            c[w] += 1
            if pats and any(p in ln for p in pats):
                lines.append('r%d %s' % (e[0], ln[:600]))
print(c.most_common(60))
for l in lines[:120]:
    print(l)
