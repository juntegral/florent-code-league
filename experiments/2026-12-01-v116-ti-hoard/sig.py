"""Per hoard game: what our builders did while the stock sat >= 500 (server replays, no stdout).
usage: sig.py HOARD.jsonl DEC_DIR [HR]
For each game: window = rounds with our stock >= 500; per our builder alive in the window: builder-rounds at core walk
distance 14 / 15 (dist_core of bots/v15/builder.py: Manhattan to the 2x2 core box; defend's 'far' gate is
heal_radius + 6 = 14), moves that cross 14 <-> 15 (the far-gate edge), moves in all; our builds placed in the window by
kind; builders alive (mean); spend in the window (sum of stock drops)."""
import json, sys, os, collections

HR = int(sys.argv[3]) if len(sys.argv) > 3 else 14


def dcore(c, x, y):
    dx = max(c[0] - x, 0, x - (c[0] + 1))
    dy = max(c[1] - y, 0, y - (c[1] + 1))
    return dx + dy


for l in open(sys.argv[1]):
    o = json.loads(l)
    d = json.load(open(os.path.join(sys.argv[2], o['gid'] + '.json')))
    us = o['seat']; R = d['rounds']
    win = [i for i, x in enumerate(R) if x[us]['titanium'] >= 500]
    W0, W1 = win[0], win[-1]
    ws = set(win)
    c = [k['pos'] for k in d['header']['cores'] if k['team'] == us][0]
    at = collections.Counter(); cross = 0; moves = 0; alive = 0
    for e in d['lifetimes']:
        if e['team'] != us or e['kind'] != 'builder_bot':
            continue
        born = e['born']; died = e['died'] if e['died'] is not None else len(R)
        path = [(born, e['x'], e['y'])] + [tuple(p) for p in (e.get('path') or [])]
        k = 0; pos = (e['x'], e['y']); prev = None
        for r in range(max(born, 0), min(died, len(R))):
            while k < len(path) and path[k][0] <= r:
                pos = (path[k][1], path[k][2]); k += 1
            if r in ws:
                alive += 1
                dd = dcore(c, *pos)
                if dd in (HR, HR + 1):
                    at[dd] += 1
                if prev is not None and prev != pos:
                    moves += 1
                    a, b = dcore(c, *prev), dcore(c, *pos)
                    if {a, b} == {HR, HR + 1}:
                        cross += 1
            prev = pos
    builds = collections.Counter()
    for ev in d['events']:
        if ev[1] == 'place' and ev[3] == us and ev[0] in ws and ev[4] != 'builder_bot':
            builds[ev[4]] += 1
    spend = sum(max(0, R[i - 1][us]['titanium'] - R[i][us]['titanium']) for i in win if i > 0)
    nb = len(win)
    print('%s %s %-6s %-10s %s %s w=%d..%d n=%d alive/r=%.1f at14=%d at15=%d edge_frac=%.2f cross=%d moves=%d spend=%d builds=%s' % (
        o['gid'][:8], o['gid'][-1], o['opp'][:4], o['map'], o['seat'], o['res'], W0, W1, nb, alive / nb,
        at[HR], at[HR + 1], (at[HR] + at[HR + 1]) / max(1, alive), cross, moves, spend, dict(builds)))
