$ FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-m1p-count/m1p_count.py > experiments/2026-11-27-m1p-count/m1p_count.md

## A. (ㄱ) blocked cases (R = r_death): the arm harvester's connection (truth)

| game | opponent | map | H | born | gate g (from job) | conn at g/g+1 | conn rounds [born, R] | first conn | conn at R | horizon arm/base conn | revived / spent | cost miss | early mines |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1304b08d_3 | Pantheon | fano | (14, 7) | 13 | 14 (True) | True | 29 / 29 | 13 | True | 5 / 0 | 12.5 / 127.8 | True | 0 |
| 1304b08d_5 | Pantheon | hallands | (21, 25) | 42 | 43 (True) | True | 7 / 184 | 42 | False | 19 / 0 | 47.5 / 43.8 | False | 0 |
| 1304b08d_7 | Pantheon | heimaey | (25, 9) | 14 | 15 (True) | True | 30 / 187 | 14 | False | 0 / 0 | 0.0 / 32.6 | True | 0 |
| 539a6e1a_3 | EMPEROR Tung | fano | (14, 7) | 13 | 14 (True) | True | 44 / 49 | 13 | False | 0 / 0 | 0.0 / 97.3 | True | 0 |
| 539a6e1a_4 | EMPEROR Tung | dovre | (29, 25) | 9 | 9 (False) | True | 62 / 62 | 9 | True | 41 / 0 | 102.5 / 67.0 | False | 4 |
| 539a6e1a_5 | EMPEROR Tung | hallands | (21, 25) | 43 | 44 (True) | True | 3 / 24 | 43 | False | 0 / 0 | 0.0 / 108.2 | True | 1 |
| 539a6e1a_7 | EMPEROR Tung | heimaey | (25, 9) | 14 | 15 (True) | True | 13 / 60 | 14 | False | 0 / 0 | 0.0 / 31.0 | True | 0 |
| a5638776_4 | Torsko | dovre | (5, 1) | 7 | 8 (True) | True | 79 / 79 | 7 | True | 41 / 0 | 102.5 / 132.1 | True | 2 |
| a5638776_5 | Torsko | hallands | (13, 5) | 52 | 53 (True) | True | 58 / 121 | 52 | False | 0 / 0 | 0.0 / 2.5 | True | 0 |
| b2739e33_1 | Cookie SE | senja | (22, 17) | 20 | 21 (True) | True | 41 / 41 | 20 | True | 41 / 0 | 102.5 / 87.0 | False | 3 |
| b2739e33_3 | Cookie SE | fano | (14, 7) | 13 | 14 (True) | True | 17 / 19 | 13 | False | 0 / 0 | 0.0 / 97.9 | True | 0 |
| b2739e33_5 | Cookie SE | hallands | (25, 17) | 41 | 42 (True) | True | 24 / 24 | 41 | True | 41 / 0 | 102.5 / 149.3 | True | 2 |
| b2739e33_7 | Cookie SE | heimaey | (22, 2) | 108 | 109 (True) | False | 0 / 12 | None | False | 0 / 0 | 0.0 / 2.5 | True | 0 |
| ee861731_1 | Erebus | senja | (22, 17) | 20 | 21 (True) | True | 21 / 21 | 20 | True | 41 / 0 | 102.5 / 88.2 | False | 3 |
| ee861731_3 | Erebus | fano | (7, 14) | 20 | 21 (True) | False | 0 / 8 | None | False | 33 / 0 | 82.5 / 39.5 | False | 1 |
| ee861731_4 | Erebus | dovre | (29, 25) | 9 | 9 (False) | True | 46 / 46 | 9 | True | 41 / 0 | 102.5 / 65.7 | False | 4 |
| ee861731_6 | Erebus | tjorn | (21, 1) | 95 | 96 (True) | True | 7 / 157 | 95 | False | 0 / 0 | 0.0 / 39.5 | True | 0 |
| ee861731_7 | Erebus | heimaey | (25, 9) | 14 | 15 (True) | True | 21 / 37 | 14 | False | 0 / 0 | 0.0 / 33.9 | True | 0 |

counts A: {'blocked': 18, 'cost_miss': 12, 'horizon_0_0': 9, 'horizon_0_0_and_cost_miss': 9, 'conn_gate': 16, 'ever_conn_birth_R': 16, 'horizon_0_0_and_conn_gate': 8, 'horizon_0_0_and_ever_conn': 8, 'kept': 16, 'kept_cost_miss': 11}
by opponent A: {'EMPEROR Tung': {'kept': 4, 'kept_cost_miss': 3, 'blocked': 4}, 'Pantheon': {'kept': 3, 'kept_cost_miss': 2, 'blocked': 3}, 'Torsko': {'kept': 2, 'kept_cost_miss': 2, 'blocked': 2}, 'Cookie SE': {'kept': 3, 'kept_cost_miss': 2, 'blocked': 4}, 'Erebus': {'kept': 4, 'kept_cost_miss': 2, 'blocked': 5}}

## B. PKG2 server games: ring-having titanium harvesters (ni27 instances), M1' gate (truth connection at the gate round)

| quantity | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| inst | 17 | 27 | 29 | 31 | 27 | 131 |
| conn_gate | 11 | 22 | 24 | 25 | 16 | 98 |
| ever_conn | 12 | 22 | 25 | 25 | 19 | 103 |
| complete | 8 | 14 | 19 | 15 | 10 | 66 |
| complete_conn_gate | 5 | 12 | 17 | 12 | 6 | 52 |
| complete_spike | 5 | 1 | 3 | 9 | 6 | 24 |
| complete_spike_conn_gate | 3 | 1 | 3 | 8 | 4 | 19 |
| kept_ii_a | 0 | 0 | 6 | 6 | 6 | 18 |
| kept_ii_b | 5 | 10 | 10 | 11 | 6 | 42 |
| open_spike | 6 | 4 | 3 | 11 | 12 | 36 |
| open_spike_conn_gate | 4 | 4 | 2 | 8 | 9 | 27 |

branches of ring-complete spike deaths, kept / dropped by the gate: {'EMPEROR Tung': {'kept_branch_e8b': 3, 'dropped_branch_e8b': 1, 'dropped_branch_e10': 1}, 'Pantheon': {'kept_branch_e1': 1}, 'Torsko': {'kept_branch_e8a': 1, 'kept_branch_e1': 1, 'kept_branch_e10': 1}, 'Cookie SE': {'kept_branch_e10': 3, 'kept_branch_e8a': 1, 'kept_branch_e9': 3, 'dropped_branch_e9': 1, 'kept_branch_e7': 1}, 'Erebus': {'kept_branch_e8a': 4, 'dropped_branch_e8a': 1, 'dropped_branch_e13': 1}}
e13 instance(s): [{'gid': '2e944f24-c948-4edb-8bd6-cd65522a98e3_game_5', 'team': 'Erebus', 'map': 'hallands', 'O': (13, 5), 'born': 556, 'death': 657, 'gate': 556, 'gate_from_job': False, 'conn_gate': False, 'ever_conn': False, 'complete': True, 'spike_death': True, 'branch': 'e13', 'ringmine_kill': True, 'stood9': True, 'early_only': True}]

per opponent games:  {'EMPEROR Tung': {'games': 7, 'non_oresund': 6, 'games_kept': 6, 'games_kept_complete': 3, 'kept_total': 11, 'games_any_ring': 6}, 'Pantheon': {'games': 7, 'non_oresund': 6, 'games_kept': 6, 'games_kept_complete': 5, 'kept_total': 22, 'games_any_ring': 6}, 'Torsko': {'games': 7, 'non_oresund': 6, 'games_kept': 6, 'games_kept_complete': 6, 'kept_total': 24, 'games_any_ring': 6}, 'Cookie SE': {'games': 7, 'non_oresund': 6, 'games_kept': 6, 'games_kept_complete': 6, 'kept_total': 25, 'games_any_ring': 6}, 'Erebus': {'games': 7, 'non_oresund': 6, 'games_kept': 5, 'games_kept_complete': 5, 'kept_total': 16, 'games_any_ring': 6}}

## C. v20 holdn server games (no M1): titanium harvesters with >= 1 empty ring tile at birth, connected at birth/birth+1 (lo) or ever (up); non-oresund

per opponent: {'EMPEROR Tung': {'games': 7, 'non_oresund': 6, 'games_lo': 6, 'games_up': 6, 'harv_lo': 13, 'harv_up': 14}, 'Pantheon': {'games': 7, 'non_oresund': 6, 'games_lo': 6, 'games_up': 6, 'harv_lo': 13, 'harv_up': 13}, 'Torsko': {'games': 7, 'non_oresund': 6, 'games_lo': 6, 'games_up': 6, 'harv_lo': 25, 'harv_up': 25}, 'Cookie SE': {'games': 7, 'non_oresund': 6, 'games_lo': 6, 'games_up': 6, 'harv_lo': 21, 'harv_up': 22}, 'Erebus': {'games': 7, 'non_oresund': 6, 'games_lo': 6, 'games_up': 6, 'harv_lo': 14, 'harv_up': 14}}

## D. firing band over the 30 non-oresund games

- B (PKG2 server, gate proxy): 29 / 30 games, p = 0.967; band >= 27 (P(X <= 26) = 0.017)
- C (v20 holdn, lower): 30 / 30 games, p = 1.000; band >= 30 (P(X <= 29) = 0.000)
