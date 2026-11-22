"""Candidate turning rounds per game from read_pm.json (docs/postmortem-method.md step 2: the first round after which
it could not be undone). Three readings, all from the per-round curves:
  conn   the round after the last round where our connected harvesters >= Big O's (from then on Big O has more, to the end)
  rate   the round after the last round where our titanium collected over the previous 20 rounds >= Big O's
  zero   the first round of our final run of connected harvesters = 0 (None if it never comes)
plus, per game, Big O's lead in titanium collected at those rounds and at the end.
Usage: python3 -I turning.py > turning.txt"""
import json
import os
G = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "read_pm.json")))
for g in G:
    F, O = g["curves"]["F"], g["curves"]["O"]
    N = len(F["conn"])
    last_conn = max((r for r in range(N) if F["conn"][r] >= O["conn"][r]), default=None)
    rate = [(F["ti_col"][r] - F["ti_col"][max(0, r - 20)]) - (O["ti_col"][r] - O["ti_col"][max(0, r - 20)]) for r in range(N)]
    last_rate = max((r for r in range(25, N) if rate[r] >= 0), default=None)
    last_pos = max((r for r in range(N) if F["conn"][r] > 0), default=None)
    zero = None if last_pos is None or last_pos + 1 >= N else last_pos + 1
    def gap(r):
        return None if r is None or r >= N else O["ti_col"][r] - F["ti_col"][r]
    t_conn = None if last_conn is None or last_conn + 1 >= N else last_conn + 1
    t_rate = None if last_rate is None or last_rate + 1 >= N else last_rate + 1
    print("game %d %-8s conn-turn r%s (gap %s)  rate-turn r%s (gap %s)  zero r%s  end gap %s  winner %s" % (
        g["game"], g["map"], t_conn, gap(t_conn), t_rate, gap(t_rate), zero, gap(N - 1), g["winner"]))
