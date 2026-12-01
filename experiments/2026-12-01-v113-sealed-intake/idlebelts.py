"""Own belts (conveyor / splitter) that move no stack in a round window: the resource moves of decode.py's
distribute_resources (from tile -> to tile) are counted per from-tile, for the belts alive through the whole window.
usage: python3 idlebelts.py REPLAY DECODED.json TEAM R0 R1"""
import collections, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'replay'))
import decode as D  # noqa: E402

rep, dec, T = sys.argv[1], sys.argv[2], sys.argv[3]
R0, R1 = int(sys.argv[4]), int(sys.argv[5])
d = json.load(open(dec))
belts = {(e['x'], e['y']): e for e in d['lifetimes'] if e['team'] == T and e['kind'] in ('conveyor', 'splitter')
         and e['born'] <= R0 and (e['died'] is None or e['died'] > R1)}
b = open(rep, 'rb').read()
i, n, r = 0, len(b), -1
cnt = collections.Counter()
while i < n:
    k, i = D._varint(b, i)
    f, wt = k >> 3, k & 7
    if wt == 0:
        _, i = D._varint(b, i)
        continue
    ln, i = D._varint(b, i)
    a, z = i, i + ln
    i = z
    if f != 3:
        continue
    r += 1
    if r < R0:
        continue
    if r > R1:
        break
    turn = D.parse(b, a, z, 'Turn')
    for u in turn.get('updates', []):
        if 'distribute_resources' in u:
            for m in u['distribute_resources'].get('moves', []):
                fr = D._pos(m.get('from'))
                if fr in belts:
                    cnt[fr] += 1
idle = sorted(p for p in belts if cnt[p] == 0)
print('belts alive r%d-%d: %d, idle (no stack moved out): %d %s' % (R0, R1, len(belts), len(idle),
      [(p, belts[p]['kind'], belts[p]['born']) for p in idle]))
print('least used:', sorted(((cnt[p], p) for p in belts))[:12])
