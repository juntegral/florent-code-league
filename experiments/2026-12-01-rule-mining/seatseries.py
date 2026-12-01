"""Per-opponent, per-seat game win rate averaged over the 15 maps (maps drawn uniformly; seat is fixed for a whole
series - checked: every match_id in ops/scoreboard_rows.jsonl has one seat), and the best-of-7 series win chance
P(>=4 of 7) for each seat. Also the marginal series gain of +0.1 game win rate on one map-seat cell.
usage: seatseries.py ROWS.jsonl MINVER"""
import json, sys, collections, math
rows = [json.loads(l) for l in open(sys.argv[1])]
minv = int(sys.argv[2])
MAPS = 'aland andoya dovre fano gotland hallands heimaey inari lofoten oresund samso senja sognefjord tjorn varanger'.split()
cell = collections.defaultdict(lambda: [0, 0])
for r in rows:
    if r.get('version', 0) < minv or 'seat' not in r or r.get('result') is None:
        continue
    c = cell[(r['opp'], r['seat'], r['map'])]; c[0] += r['result'] == 1; c[1] += 1


def series(p):
    return sum(math.comb(7, k) * p ** k * (1 - p) ** (7 - k) for k in range(4, 8))


for opp in ('TF', 'Clankers', 'Coreflood', 'Merch Trader', 'Pantheon', 'Fable Maximus'):
    out = []
    for seat in 'AB':
        ps = []; miss = []
        for m in MAPS:
            w, n = cell[(opp, seat, m)]
            if n:
                ps.append(w / n)
            else:
                miss.append(m)
        if not ps:
            continue
        p = sum(ps) / len(ps)
        dser = (series(p + 0.1 / 15) - series(p)) * 1000
        out.append(f'{seat}: p={p:.2f} over {len(ps)} maps (no data {",".join(miss) or "-"}), series {series(p):.2f}, '
                   f'+0.1 on one cell -> +{dser:.1f}/1000 series')
    n_games = sum(cell[(opp, s, m)][1] for s in 'AB' for m in MAPS)
    print(opp, f'({n_games} games, v>={minv})'); [print('   ', o) for o in out]
