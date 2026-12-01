"""Cost of an extracted race schedule under the cost-scale rule (R-SCALE-01/04/06, R-DES-01)."""
import importlib.util, sys, collections, math
spec = importlib.util.spec_from_file_location('s', sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
S = getattr(m, sys.argv[2])
BASE = {'conveyor': 3, 'splitter': 6, 'barrier': 3, 'mine': 6, 'harvester': 20, 'launcher': 20, 'spike': 20, 'builder': 30, 'gunner': 20, 'sentinel': 30}
C = {'conveyor': 1, 'splitter': 1, 'barrier': 1, 'mine': 1, 'harvester': 5, 'launcher': 10, 'spike': 10, 'builder': 20, 'gunner': 20, 'sentinel': 20}


def events(s):
    ev = []
    for i, (r, x, y) in enumerate(s['spawns']):
        ev.append((r, 0, 'spawn', i, None))
    for i, d in enumerate(s['deaths']):
        if d is not None:
            ev.append((d, 3, 'death', i, None))
    for bi, ops in s['ops'].items():
        for op in ops:
            if op[0] == 'b':
                ev.append((op[1], 1, 'build', bi, op))
            elif op[0] == 'd':
                ev.append((op[1], 1, 'destroy', bi, op))
    ev.sort(key=lambda e: (e[0], e[1]))
    return ev


def run(ev, builder_extra=0):
    """builder_extra: percent added while any builder lives (what-if); 0 = as played."""
    scale = 100; tiles = {}; spend = 0; per = collections.Counter(); scale_part = collections.Counter()
    alive = 0
    for r, _, k, bi, op in ev:
        if k == 'spawn':
            c = math.floor(30 * scale / 100); spend += c; per['builder'] += c; scale += 20; alive += 1
        elif k == 'death':
            scale -= 20; alive -= 1
        elif k == 'build':
            t = op[2]; c = math.floor(BASE[t] * scale / 100); spend += c; per[t] += c
            scale_part['builders_alive'] += BASE[t] * 20 * alive / 100
            scale += C[t]; tiles[(op[3], op[4])] = t
        elif k == 'destroy':
            t = tiles.pop((op[2], op[3]), None)
            if t:
                scale -= C[t]
    return spend, scale, per, scale_part


if __name__ == '__main__':
    for mp, d in S.items():
        for core, s in d.items():
            ev = events(s)
            kinds = collections.Counter(op[0] for ops in s['ops'].values() for op in ops)
            btypes = collections.Counter(op[2] for ops in s['ops'].values() for op in ops if op[0] == 'b')
            sp, sc, per, part = run(ev)
            base = sum(BASE[t] * n for t, n in btypes.items()) + 30 * len(s['spawns'])
            last_build = max(op[1] for ops in s['ops'].values() for op in ops if op[0] == 'b')
            print(mp, core, 'final', s['final'], 'spend', sp, 'base', base, 'scale_end', sc, 'last_build_r', last_build)
            print('   ops', dict(kinds), 'types', dict(btypes))
            print('   spend by type', dict(per), ' part paid for live builders ~', round(part['builders_alive']))
            print('   spawns', s['spawns'], 'deaths', s['deaths'])
