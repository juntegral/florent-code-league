"""Per-unit CPU time per round from a replay: builder ids of team, exec_time_us series, tle flags, positions."""
import sys, json, collections
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'replay'))
import decode as D
path, team = sys.argv[1], sys.argv[2]
rp = D.read_replay(path)
turns = rp.get('turns', [])
kind = {}; tm = {}; pos = {}
for c in rp.get('map', {}).get('cores', []):
    kind[c.get('id', 0)] = 'core'; tm[c.get('id', 0)] = D.team_name(c.get('team', 0))
ser = collections.defaultdict(dict)   # id -> {r: (us, tled, x, y)}
for r, turn in enumerate(turns):
    for u in turn.get('updates', []):
        if 'place_entity' in u:
            e = u['place_entity'].get('entity', {})
            k = D._kind_of(e)
            if k:
                kind[e.get('id', 0)] = k; tm[e.get('id', 0)] = D.team_name(e.get('team', 0)); pos[e.get('id', 0)] = D._pos(e.get('position'))
        elif 'move_builder_bot' in u:
            mv = u['move_builder_bot']
            i = mv.get('id', 0)
            for key in ('to', 'position', 'new_position'):
                if key in mv:
                    pos[i] = D._pos(mv[key]); break
        elif 'bot_output' in u:
            bo = u['bot_output']; i = bo.get('id', 0)
            if tm.get(i) == team:
                ser[i][r] = (bo.get('exec_time_us', 0), 1 if bo.get('tled') else 0) + tuple(pos.get(i, (None, None)))
json.dump({'kind': {str(i): kind.get(i) for i in ser}, 'ser': {str(i): s for i, s in ser.items()}}, open(sys.argv[3], 'w'))
for i, s in ser.items():
    if kind.get(i) != 'builder_bot': continue
    rs = sorted(s)
    print(i, 'rounds', rs[0], '-', rs[-1], 'n', len(rs), 'tle', sum(v[1] for v in s.values()),
          'p50/p90/max us', sorted(v[0] for v in s.values())[len(s)//2], sorted(v[0] for v in s.values())[int(len(s)*.9)], max(v[0] for v in s.values()))
