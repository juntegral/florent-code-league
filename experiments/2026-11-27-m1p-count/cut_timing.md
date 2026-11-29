$ FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-m1p-count/cut_timing.py > experiments/2026-11-27-m1p-count/cut_timing.md

| game | opponent | map | H | R | r_place | arm: last conn <= R (vs r_place) | base: last conn <= R | base conn at R-1 | arm: our line pieces within Cheb 2 of H removed in (last conn - 3, R + 40], with killing spike tiles (Cheb to H; retry?) |
|---|---|---|---|---|---|---|---|---|---|
| 1304b08d_3 | Pantheon | fano | (14, 7) | 41 | 32 | 41 (after r_place) | 36 | False | (12, 9) r46 [(11, 9) c3]; (12, 8) r46 [(11, 9) c3] |
| 1304b08d_5 | Pantheon | hallands | (21, 25) | 225 | 216 | 220 (after r_place) | 47 | False | (22, 26) r221 [(21, 27) c2 arm-only]; (22, 24) r235 [(21, 23) c2]; (21, 24) r235 [(21, 23) c2]; (23, 24) r239 [(22, 23) c2R arm-only] |
| 1304b08d_7 | Pantheon | heimaey | (25, 9) | 200 | 195 | 43 (before r_place) | 43 | False | - |
| 539a6e1a_3 | EMPEROR Tung | fano | (14, 7) | 61 | 52 | 56 (after r_place) | 56 | False | (12, 9) r57 [(11, 8) c3R arm-only]; (12, 8) r57 [(11, 8) c3R arm-only]; (12, 7) r57 [(11, 8) c3R arm-only] |
| 539a6e1a_4 | EMPEROR Tung | dovre | (29, 25) | 70 | 61 | 70 (after r_place) | 65 | False | - |
| 539a6e1a_5 | EMPEROR Tung | hallands | (21, 25) | 66 | 57 | 45 (before r_place) | 45 | False | (23, 26) r53 [(24, 25) c3]; (22, 26) r62 [(23, 26) c2R arm-only]; (22, 25) r62 [(23, 26) c2R arm-only] |
| 539a6e1a_7 | EMPEROR Tung | heimaey | (25, 9) | 73 | 64 | 26 (before r_place) | 26 | False | (23, 9) r69 [(22, 8) c3R arm-only]; (23, 8) r69 [(22, 8) c3R arm-only]; (23, 7) r69 [(22, 8) c3R arm-only] |
| a5638776_4 | Torsko | dovre | (5, 1) | 85 | 76 | 85 (after r_place) | 80 | False | - |
| a5638776_5 | Torsko | hallands | (13, 5) | 172 | 163 | 109 (before r_place) | 109 | False | (13, 3) r156 [(12, 3) c2]; (13, 4) r156 [(12, 3) c2] |
| b2739e33_1 | Cookie SE | senja | (22, 17) | 60 | 51 | 60 (after r_place) | 29 | False | - |
| b2739e33_3 | Cookie SE | fano | (14, 7) | 31 | 22 | 29 (after r_place) | 26 | False | (12, 9) r30 [(11, 8) c3R arm-only]; (12, 8) r30 [(11, 8) c3R arm-only]; (12, 7) r30 [(11, 8) c3R arm-only]; (12, 6) r49 [(13, 5) c2R arm-only] |
| b2739e33_5 | Cookie SE | hallands | (25, 17) | 64 | 55 | 64 (after r_place) | 59 | False | - |
| b2739e33_7 | Cookie SE | heimaey | (22, 2) | 119 | 110 | None (never) | None | False | - |
| ee861731_1 | Erebus | senja | (22, 17) | 40 | 31 | 40 (after r_place) | 35 | False | - |
| ee861731_3 | Erebus | fano | (7, 14) | 27 | 18 | None (never) | None | False | (8, 12) r18 [(9, 12) c2]; (8, 13) r18 [(9, 12) c2] |
| ee861731_4 | Erebus | dovre | (29, 25) | 54 | 45 | 54 (after r_place) | 49 | False | - |
| ee861731_6 | Erebus | tjorn | (21, 1) | 251 | 242 | 101 (before r_place) | 101 | False | (20, 2) r239 [(19, 2) c2R arm-only]; (20, 1) r239 [(19, 2) c2R arm-only]; (20, 0) r247 [(19, 1) c2R] |
| ee861731_7 | Erebus | heimaey | (25, 9) | 50 | 41 | 34 (before r_place) | 34 | False | (23, 7) r42 [(24, 6) c3R arm-only] |

counts: {'blocked': 18, 'horizon_0_0': 9, 'z_arm_cut_before_R': 8, 'z_base_cut_before_R': 9, 'z_first_cut_by_spike': 7, 'z_first_cut_spike_cheb2': 2, 'z_first_cut_spike_retry': 5, 'z_cut_before_place': 6, 'z_cut_after_place': 2, 'z_never': 1, 'z_after_place_by_arm_only_spike': 2}
