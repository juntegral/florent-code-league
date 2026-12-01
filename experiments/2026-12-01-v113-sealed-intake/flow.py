"""Resource moves (decode.py distribute_resources: from tile -> to tile, end of round) inside a box, per round, and the
builds / removals of the team in that box. Shows where stacks wait and when a line first delivers.
usage: python3 -I flow.py REPLAY TEAM R0 R1 X0 Y0 X1 Y1"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'replay'))
import decode as D  # noqa: E402

path, T = sys.argv[1], sys.argv[2]
R0, R1, X0, Y0, X1, Y1 = (int(v) for v in sys.argv[3:9])
b = open(path, 'rb').read()
i, n = 0, len(b)
turns = []
while i < n:
    k, i = D._varint(b, i)
    f, wt = k >> 3, k & 7
    if wt == 0:
        _, i = D._varint(b, i)
        continue
    ln, i = D._varint(b, i)
    a, z = i, i + ln
    i = z
    if f == 3:
        if len(turns) <= R1:
            turns.append(D.parse(b, a, z, 'Turn'))
        else:
            break


def inbox(p):
    return p is not None and X0 <= p[0] <= X1 and Y0 <= p[1] <= Y1


ents = {}
for r, turn in enumerate(turns):
    ev, mv = [], []
    for u in turn.get('updates', []):
        if 'place_entity' in u:
            e = u['place_entity'].get('entity', {})
            kind = D._kind_of(e)
            t = D.team_name(e.get('team', 0))
            p = D._pos(e.get('position'))
            ents[e.get('id', 0)] = (p, kind)
            if t == T and inbox(p) and kind not in ('builder_bot',):
                ev.append('+%s%s' % (kind[:4], p))
        elif 'remove_entity' in u:
            p, kind = ents.pop(u['remove_entity'].get('id', 0), (None, None))
            if inbox(p) and kind != 'builder_bot':
                ev.append('-%s%s' % (kind[:4], p))
        elif 'distribute_resources' in u:
            for m in u['distribute_resources'].get('moves', []):
                fr, to = D._pos(m.get('from')), D._pos(m.get('to'))
                if inbox(fr) or inbox(to):
                    mv.append('%s>%s' % (fr, to))
    if R0 <= r <= R1 and (ev or mv):
        print(r, ' '.join(ev), '|', ' '.join(sorted(mv)))
