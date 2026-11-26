# arg11 count part d (approach_rows.jsonl.gz; rounds 0-300)

## 1. mines of the defending side (placed <= r150)

| set | sides | mines per side | Chebyshev to own harvester q1/med/q3 | <= 2 of own harvester | to own core q1/med/q3 | triggered (<= r300) per side | victim enemy builder | victim Cheb to own harvester <= 2 | victim had placed spikes before |
|---|---|---|---|---|---|---|---|---|---|
| U | 994 | 0.00 | - | 0/0 | - | 0.00 | 0 | 0/0 | 0/0 |
| U20 | 178 | 0.00 | - | 0/0 | - | 0.00 | 0 | 0/0 | 0/0 |
| W | 70 | 0.00 | - | 0/0 | - | 0.00 | 0 | 0/0 | 0/0 |
| T | 946 | 8.36 | 2/4/6 | 2050/7912 (26%) | 2/4/6 | 1.16 | 1101 | 242/1101 (22%) | 470/1101 (43%) |
| O | 994 | 6.34 | 1/3/5 | 2257/6299 (36%) | 2/4/6 | 0.58 | 575 | 250/575 (43%) | 138/575 (24%) |

## 2. approach funnel: enemy builder first at Chebyshev <= 2 of a live harvester of the defender (r0 <= r150), outcome in 20 rounds

| set | approaches | per side | spiked | builder died (cause) | harvester died otherwise | left | spiked, by mines near H at r0 = 0 / >= 1 |
|---|---|---|---|---|---|---|---|
| U | 4752 | 4.78 | 1351/4752 (28%) | 56/4752 (1%) {'turret': 26, 'spike': 16, 'other': 13, 'self_removed': 1} | 610/4752 (13%) | 2735/4752 (58%) | 1351/4752 (28%) / 0/0 |
| U20 | 808 | 4.54 | 277/808 (34%) | 13/808 (2%) {'other': 6, 'spike': 6, 'turret': 1} | 118/808 (15%) | 400/808 (50%) | 277/808 (34%) / 0/0 |
| W | 346 | 4.94 | 123/346 (36%) | 11/346 (3%) {'other': 3, 'spike': 4, 'turret': 4} | 45/346 (13%) | 167/346 (48%) | 123/346 (36%) / 0/0 |
| T | 2823 | 2.98 | 668/2823 (24%) | 220/2823 (8%) {'mine': 160, 'spike': 46, 'other': 14} | 144/2823 (5%) | 1791/2823 (63%) | 504/1961 (26%) / 164/862 (19%) |
| O | 4012 | 4.04 | 13/4012 (0%) | 315/4012 (8%) {'mine': 198, 'spike': 67, 'other': 28, 'turret': 13, 'self_removed': 9} | 48/4012 (1%) | 3636/4012 (91%) | 9/3117 (0%) / 4/895 (0%) |

same, only approaches by builders that had placed >= 1 spike before (a spiker):

- U: 2148, spiked 719/2148 (33%), died 31/2148 (1%) {'turret': 8, 'spike': 12, 'other': 11}, h_died 232/2148 (11%), left 1166/2148 (54%); time to outcome q1/med/q3 (spiked) 2/4/9
- T: 1241, spiked 257/1241 (21%), died 66/1241 (5%) {'mine': 44, 'spike': 15, 'other': 7}, h_died 79/1241 (6%), left 839/1241 (68%); time to outcome q1/med/q3 (spiked) 2/4/9
- O: 661, spiked 4/661 (1%), died 29/661 (4%) {'mine': 23, 'spike': 2, 'turret': 1, 'self_removed': 3}, h_died 24/661 (4%), left 604/661 (91%); time to outcome q1/med/q3 (spiked) 2/2/3

## 3. stand of the placing builder for enemy spikes at Chebyshev 1 of a live harvester (<= r300)

- U: 2181 spikes; stand Chebyshev to that harvester: {1: '1022/2181 (47%)', 2: '1159/2181 (53%)'}
- U20: 450 spikes; stand Chebyshev to that harvester: {1: '196/450 (44%)', 2: '254/450 (56%)'}
- W: 203 spikes; stand Chebyshev to that harvester: {1: '94/203 (46%)', 2: '109/203 (54%)'}
- T: 1152 spikes; stand Chebyshev to that harvester: {1: '699/1152 (61%)', 2: '453/1152 (39%)'}
