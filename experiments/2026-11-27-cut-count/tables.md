$ python3 -I experiments/2026-11-27-cut-count/tables.py > experiments/2026-11-27-cut-count/tables.md

# tables (cutlib rows)

games with our side, non-oresund: 60 (arm: {'pkg2': 30, 'holdn': 30}); oresund games: 10

### 0. inventory, our Ti harvesters (non-oresund; the two arms pooled)

| quantity | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| games (non-oresund) | 12 | 12 | 12 | 12 | 12 | 60 |
| Ti harvesters | 41 | 56 | 79 | 66 | 67 | 309 |
| born <= r150 | 32 | 49 | 71 | 55 | 43 | 250 |
| ever connected | 28 | 39 | 55 | 50 | 44 | 216 |
| connected at some round <= r150 | 21 | 37 | 53 | 43 | 28 | 182 |
| never connected (whole life) | 13 | 17 | 24 | 16 | 23 | 93 |
| born <= r150 and not connected by r150 | 11 | 12 | 18 | 12 | 15 | 68 |
| first cut at any round (connected, then lost, harvester still standing) | 19 | 28 | 36 | 39 | 29 | 151 |
|   first cut round <= r150 | 18 | 24 | 16 | 17 | 26 | 101 |
|   connected <= r150 and later cut (any round) | 19 | 27 | 35 | 36 | 27 | 144 |
|   connected <= r150 and first cut <= r150 | 18 | 24 | 16 | 17 | 26 | 101 |
| died connected with no cut before | 0 | 7 | 0 | 1 | 11 | 19 |

arm pkg2: games 30, Ti harvesters 161, connected 116, never 45, cut 74, cut<=150 47

arm holdn: games 30, Ti harvesters 148, connected 100, never 48, cut 77, cut<=150 54

reconcile holdn (m1p rule: connected at the deciding spike's placement round - 1): Ti harvesters dead by spike with a deciding spike 72; connected 26; cut before 32; never connected 14

reconcile pkg2 (m1p rule: connected at the deciding spike's placement round - 1): Ti harvesters dead by spike with a deciding spike 63; connected 26; cut before 21; never connected 16

(cut events with cause core_destroyed (our core died, game end) are left out of every cut table: 4 harvesters)

### 1. first cut of a connected Ti harvester, <= r150 (the cut round)

| quantity | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| first cuts | 18 | 24 | 16 | 17 | 26 | 101 |
|   cause spike | 18 | 14 | 16 | 16 | 25 | 89 |
|   cause builder | 0 | 4 | 0 | 1 | 1 | 6 |
|   cause turret | 0 | 6 | 0 | 0 | 0 | 6 |
|   cause self_removed | 0 | 0 | 0 | 0 | 0 | 0 |
|   cause other | 0 | 0 | 0 | 0 | 0 | 0 |
|   cause mine | 0 | 0 | 0 | 0 | 0 | 0 |
|   cause pit | 0 | 0 | 0 | 0 | 0 | 0 |
|   cause rotated | 0 | 0 | 0 | 0 | 0 | 0 |
|   cause no_change_on_path | 0 | 0 | 0 | 0 | 0 | 0 |
|   kind conveyor | 18 | 24 | 16 | 17 | 26 | 101 |
|   kind splitter | 0 | 0 | 0 | 0 | 0 | 0 |
|   all removed tiles spiked (cause of every removed path tile = spike) | 18 | 14 | 16 | 16 | 25 | 89 |
| removed path tiles per cut (median Q1-Q3) | 3 (2-3.8) | 2 (1-4.2) | 2.5 (1.8-3) | 3 (3-5) | 2.5 (2-3) | 3 (2-4) |
| critical removed tiles (bridge) | 3 (2-3.8) | 2 (1-4.2) | 2.5 (1.8-3) | 3 (3-5) | 2.5 (2-3) | 3 (1-3) |
| cut round (median Q1-Q3) | 46 (36-64) | 54 (42.5-71.2) | 91 (71-110) | 60 (30-85) | 57 (36-101) | 57 (38-91) |
| Chebyshev primary tile -> our core (median Q1-Q3) | 2.5 (2-3) | 3 (2-3) | 3 (1-3) | 4 (3-6) | 3 (3-4) | 3 (2-4) |
|   share d_core <= 4 | 18/18 (100%) | 22/24 (92%) | 16/16 (100%) | 12/17 (71%) | 22/26 (85%) | 90/101 (89%) |
| Chebyshev primary tile -> harvester (median Q1-Q3) | 2 (1-3) | 2 (1-4) | 4 (1.8-7) | 1 (1-3) | 1 (1-4) | 2 (1-4) |
| steps from harvester along the flow (median Q1-Q3) | 3 (1-4) | 3 (2-5) | 7 (1.8-11) | 1 (1-5) | 1 (1-5) | 3 (1-7) |
| chain length harvester -> core in tiles (median Q1-Q3) | 6 (5-7) | 7 (6-10) | 9.5 (6-13.2) | 8 (6-14) | 7 (6-10) | 7 (6-12) |
| age of the cut building in rounds (median Q1-Q3) | 28.5 (21-46) | 34 (26.8-47.5) | 73.5 (63-85) | 23 (16-43) | 27 (19-49) | 34 (21-57) |
|   age <= 4 | 0/18 (0%) | 0/24 (0%) | 0/16 (0%) | 0/17 (0%) | 1/26 (4%) | 1/101 (1%) |
| harvester age at the cut (median Q1-Q3) | 18.5 (8.2-44) | 20.5 (8-31) | 58.5 (29.8-70.2) | 14 (11-20) | 18.5 (11-47.2) | 21 (11-44) |
| rounds connected before the cut (median Q1-Q3) | 13.5 (8.2-44) | 20.5 (8-31) | 58.5 (29.8-70.2) | 14 (11-20) | 17.5 (8.8-34.2) | 20 (11-40) |

### 1. first cut of a connected Ti harvester, whole game (the cut round)

| quantity | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| first cuts | 19 | 28 | 36 | 39 | 29 | 151 |
|   cause spike | 19 | 14 | 30 | 34 | 27 | 124 |
|   cause builder | 0 | 8 | 5 | 5 | 1 | 19 |
|   cause turret | 0 | 6 | 1 | 0 | 1 | 8 |
|   cause self_removed | 0 | 0 | 0 | 0 | 0 | 0 |
|   cause other | 0 | 0 | 0 | 0 | 0 | 0 |
|   cause mine | 0 | 0 | 0 | 0 | 0 | 0 |
|   cause pit | 0 | 0 | 0 | 0 | 0 | 0 |
|   cause rotated | 0 | 0 | 0 | 0 | 0 | 0 |
|   cause no_change_on_path | 0 | 0 | 0 | 0 | 0 | 0 |
|   kind conveyor | 19 | 28 | 36 | 39 | 29 | 151 |
|   kind splitter | 0 | 0 | 0 | 0 | 0 | 0 |
|   all removed tiles spiked (cause of every removed path tile = spike) | 19 | 14 | 30 | 34 | 27 | 124 |
| removed path tiles per cut (median Q1-Q3) | 3 (2-3.5) | 1 (1-4) | 3 (1-3) | 3 (1-4) | 2 (2-3) | 2 (1-3) |
| critical removed tiles (bridge) | 3 (2-3.5) | 1 (1-3.2) | 3 (1-3) | 2 (1-3.5) | 2 (1-3) | 2 (1-3) |
| cut round (median Q1-Q3) | 46 (36-66) | 57 (47-83) | 168.5 (105.2-195.5) | 169 (68-222.5) | 57 (36-123) | 91 (50.5-171) |
| Chebyshev primary tile -> our core (median Q1-Q3) | 2 (1.5-3) | 3 (2-3.2) | 3 (3-4) | 4 (3-6) | 3 (3-4) | 3 (2-4) |
|   share d_core <= 4 | 19/19 (100%) | 23/28 (82%) | 28/36 (78%) | 22/39 (56%) | 25/29 (86%) | 117/151 (77%) |
| Chebyshev primary tile -> harvester (median Q1-Q3) | 2 (1-3) | 2 (1-6.5) | 4 (1-7) | 1 (1-3.5) | 1 (1-4) | 2 (1-5) |
| steps from harvester along the flow (median Q1-Q3) | 3 (1-4) | 3 (2-9) | 7 (1.8-11.2) | 1 (1-4.5) | 1 (1-5) | 3 (1-8.5) |
| chain length harvester -> core in tiles (median Q1-Q3) | 6 (4-7) | 7 (6-14) | 13.5 (7.8-16) | 11 (6.5-14) | 7 (6-10) | 9 (6-14) |
| age of the cut building in rounds (median Q1-Q3) | 29 (21-50) | 37 (27.8-54.8) | 92 (71.2-138) | 81 (25-162) | 31 (19-68) | 55 (27.5-106) |
|   age <= 4 | 0/19 (0%) | 0/28 (0%) | 0/36 (0%) | 0/39 (0%) | 1/29 (3%) | 1/151 (1%) |
| harvester age at the cut (median Q1-Q3) | 24 (8.5-46.5) | 21 (8.8-36.2) | 73.5 (48.2-125.2) | 57 (14.5-146.5) | 20 (11-67) | 37 (14-90) |
| rounds connected before the cut (median Q1-Q3) | 14 (8.5-46.5) | 21 (8.8-36.2) | 70.5 (48.2-125.2) | 57 (14.5-146.5) | 18 (11-48) | 34 (14-90) |

all cut events (first and later) in our non-oresund games: 162; later cuts (after a reconnection): 11; harvesters with >= 2 cuts: 10

### 2a. spike-caused first cuts, <= r150

| quantity | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| first cuts by an enemy spike (spike identified) | 18 | 14 | 16 | 16 | 25 | 89 |
|   identified by 'fired at the tile' / 'adjacent fired' | 18 / 0 | 14 / 0 | 16 / 0 | 16 / 0 | 25 / 0 | 89 / 0 |
| spike -> our core Chebyshev (median Q1-Q3) | 2 (2-2) | 2 (2-3.5) | 2 (2-2.2) | 3 (2-5.5) | 3 (2-4) | 2 (2-3) |
|   spike within Chebyshev 4 / 8 of our core | 18 / 18 | 12 / 14 | 16 / 16 | 11 / 13 | 20 / 25 | 77 / 86 |
| our path tiles on its 8 neighbours at the cut (median Q1-Q3) | 3 (2-3.8) | 4.5 (2.2-5) | 2.5 (1.8-3) | 3.5 (3-5) | 3 (2-3) | 3 (2-4) |
| our belts (any) on its 8 neighbours at the cut (median Q1-Q3) | 4 (4-5) | 5 (5-5) | 3.5 (3-4) | 4 (4-5) | 4 (3-5) | 4 (3-5) |
| tile at the build round of the cut building: spike already stood | 0 | 0 | 0 | 0 | 1 | 1 |
|   spike placed later, tile empty at the build round | 18 | 14 | 16 | 15 | 23 | 86 |
|   spike placed later, tile held another building at the build round | 0 | 0 | 0 | 1 | 1 | 2 |
| rounds from the spike placement to the cut (median Q1-Q3) | 5 (5-5) | 5 (5-5) | 5 (5-5) | 5 (5-5) | 5 (5-5) | 5 (5-5) |
| cut building was already standing when the spike was placed | 18 | 14 | 16 | 16 | 24 | 88 |
| placer found (builder_build event) | 18 | 14 | 16 | 16 | 25 | 89 |
| placer seen by any of our vision before the placing round | 18 | 14 | 16 | 16 | 25 | 89 |
| placer seen by one of our builder bots before the placing round | 18 | 14 | 14 | 16 | 25 | 87 |
| placer never seen up to and including the placing round | 0 | 0 | 0 | 0 | 0 | 0 |
| placer visible (any of our vision) in >= 1 of the 11 rounds up to the placing round | 18 | 14 | 16 | 16 | 25 | 89 |
|   in >= 6 of them | 18 | 14 | 16 | 15 | 24 | 87 |
| placer visible to one of our builder bots in >= 1 of the 11 rounds | 17 | 14 | 10 | 15 | 25 | 81 |
| spike tile in our vision at some round between its placement and the cut (any / builder bot) | 18 / 16 | 14 / 12 | 16 / 11 | 15 / 14 | 25 / 23 | 88 / 76 |
| lead = placing round - first seen (median Q1-Q3, seen cases) | 31 (22-47.5) | 13 (11-18.8) | 37 (23-53.8) | 18.5 (10.2-58) | 13 (11-72) | 23 (11-52) |

### 2a. spike-caused first cuts, whole game

| quantity | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| first cuts by an enemy spike (spike identified) | 19 | 14 | 30 | 34 | 27 | 124 |
|   identified by 'fired at the tile' / 'adjacent fired' | 19 / 0 | 14 / 0 | 30 / 0 | 33 / 1 | 27 / 0 | 123 / 1 |
| spike -> our core Chebyshev (median Q1-Q3) | 2 (2-2) | 2 (2-3.5) | 2 (2-4.5) | 4 (2-7) | 3 (2-4) | 2 (2-4) |
|   spike within Chebyshev 4 / 8 of our core | 19 / 19 | 12 / 14 | 22 / 27 | 20 / 28 | 22 / 27 | 95 / 115 |
| our path tiles on its 8 neighbours at the cut (median Q1-Q3) | 3 (2-3.5) | 4.5 (2.2-5) | 3 (2-3) | 3 (2-4) | 3 (2-3) | 3 (2-4) |
| our belts (any) on its 8 neighbours at the cut (median Q1-Q3) | 4 (3.5-5) | 5 (5-5) | 4 (3-5.8) | 5 (4-5) | 4 (2.5-5) | 4 (3-5) |
| tile at the build round of the cut building: spike already stood | 0 | 0 | 0 | 0 | 1 | 1 |
|   spike placed later, tile empty at the build round | 19 | 14 | 30 | 31 | 23 | 117 |
|   spike placed later, tile held another building at the build round | 0 | 0 | 0 | 3 | 3 | 6 |
| rounds from the spike placement to the cut (median Q1-Q3) | 5 (5-5) | 5 (5-5) | 5 (5-5) | 5 (5-5) | 5 (5-5) | 5 (5-5) |
| cut building was already standing when the spike was placed | 19 | 14 | 30 | 34 | 26 | 123 |
| placer found (builder_build event) | 19 | 14 | 30 | 34 | 27 | 124 |
| placer seen by any of our vision before the placing round | 19 | 14 | 30 | 33 | 27 | 123 |
| placer seen by one of our builder bots before the placing round | 19 | 14 | 28 | 33 | 26 | 120 |
| placer never seen up to and including the placing round | 0 | 0 | 0 | 1 | 0 | 1 |
| placer visible (any of our vision) in >= 1 of the 11 rounds up to the placing round | 19 | 14 | 29 | 29 | 27 | 118 |
|   in >= 6 of them | 19 | 14 | 29 | 28 | 25 | 115 |
| placer visible to one of our builder bots in >= 1 of the 11 rounds | 18 | 14 | 22 | 23 | 26 | 103 |
| spike tile in our vision at some round between its placement and the cut (any / builder bot) | 19 / 17 | 14 / 12 | 27 / 19 | 29 / 22 | 27 / 24 | 116 / 94 |
| lead = placing round - first seen (median Q1-Q3, seen cases) | 31 (22-50) | 13 (11-18.8) | 84 (37-142.5) | 58 (17-111) | 13 (10.5-80.5) | 38 (13.5-84.5) |

### 2b. reconnection after the first cut, <= r150

| quantity | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| all first cuts: n | 18 | 24 | 16 | 17 | 26 | 101 |
|     reconnected later (same harvester) | 1/18 (6%) | 2/24 (8%) | 3/16 (19%) | 5/17 (29%) | 2/26 (8%) | 13/101 (13%) |
|     delay in rounds (median Q1-Q3) | 54 (54-54) | 69.5 (53.2-85.8) | 9 (7-74) | 22 (20-36) | 12.5 (6.8-18.2) | 24 (15-54) |
|     reconnected within 10 / 30 rounds | 0 / 0 | 0 / 0 | 2 / 2 | 0 / 3 | 1 / 2 | 3 / 7 |
|     harvester died / game ended still cut | 15 / 2 | 15 / 7 | 7 / 6 | 12 / 0 | 23 / 1 | 72 / 16 |
|     new path tiles rebuilt (median Q1-Q3) | 5 (5-5) | 11 (10-12) | 3 (2.5-8) | 5 (3-6) | 1.5 (1.2-1.8) | 5 (2-9) |
|     rebuilt by the harvester's own builder | 0 | 1 | 1 | 1 | 1 | 4 |
|     rebuilt on the cut tile itself | 0 | 0 | 0 | 1 | 1 | 2 |
|     the reconnection was cut again later | 1 | 2 | 2 | 4 | 1 | 10 |
|       ... by the same spike | 0 | 0 | 0 | 1 | 0 | 1 |
|   by spike: n | 18 | 14 | 16 | 16 | 25 | 89 |
|     reconnected later (same harvester) | 1/18 (6%) | 2/14 (14%) | 3/16 (19%) | 5/16 (31%) | 2/25 (8%) | 13/89 (15%) |
|     delay in rounds (median Q1-Q3) | 54 (54-54) | 69.5 (53.2-85.8) | 9 (7-74) | 22 (20-36) | 12.5 (6.8-18.2) | 24 (15-54) |
|     reconnected within 10 / 30 rounds | 0 / 0 | 0 / 0 | 2 / 2 | 0 / 3 | 1 / 2 | 3 / 7 |
|     harvester died / game ended still cut | 15 / 2 | 11 / 1 | 7 / 6 | 11 / 0 | 22 / 1 | 66 / 10 |
|     new path tiles rebuilt (median Q1-Q3) | 5 (5-5) | 11 (10-12) | 3 (2.5-8) | 5 (3-6) | 1.5 (1.2-1.8) | 5 (2-9) |
|     rebuilt by the harvester's own builder | 0 | 1 | 1 | 1 | 1 | 4 |
|     rebuilt on the cut tile itself | 0 | 0 | 0 | 1 | 1 | 2 |
|     the reconnection was cut again later | 1 | 2 | 2 | 4 | 1 | 10 |
|       ... by the same spike | 0 | 0 | 0 | 1 | 0 | 1 |
|   not by spike: n | 0 | 10 | 0 | 1 | 1 | 12 |
|     reconnected later (same harvester) | 0/0 | 0/10 (0%) | 0/0 | 0/1 (0%) | 0/1 (0%) | 0/12 (0%) |
|     delay in rounds (median Q1-Q3) | - | - | - | - | - | - |
|     reconnected within 10 / 30 rounds | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
|     harvester died / game ended still cut | 0 / 0 | 4 / 6 | 0 / 0 | 1 / 0 | 1 / 0 | 6 / 6 |
|     new path tiles rebuilt (median Q1-Q3) | - | - | - | - | - | - |
|     rebuilt by the harvester's own builder | 0 | 0 | 0 | 0 | 0 | 0 |
|     rebuilt on the cut tile itself | 0 | 0 | 0 | 0 | 0 | 0 |
|     the reconnection was cut again later | 0 | 0 | 0 | 0 | 0 | 0 |
|       ... by the same spike | 0 | 0 | 0 | 0 | 0 | 0 |

### 2b. reconnection after the first cut, whole game

| quantity | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| all first cuts: n | 19 | 28 | 36 | 39 | 29 | 151 |
|     reconnected later (same harvester) | 1/19 (5%) | 2/28 (7%) | 3/36 (8%) | 5/39 (13%) | 2/29 (7%) | 13/151 (9%) |
|     delay in rounds (median Q1-Q3) | 54 (54-54) | 69.5 (53.2-85.8) | 9 (7-74) | 22 (20-36) | 12.5 (6.8-18.2) | 24 (15-54) |
|     reconnected within 10 / 30 rounds | 0 / 0 | 0 / 0 | 2 / 2 | 0 / 3 | 1 / 2 | 3 / 7 |
|     harvester died / game ended still cut | 16 / 2 | 19 / 7 | 15 / 18 | 31 / 3 | 26 / 1 | 107 / 31 |
|     new path tiles rebuilt (median Q1-Q3) | 5 (5-5) | 11 (10-12) | 3 (2.5-8) | 5 (3-6) | 1.5 (1.2-1.8) | 5 (2-9) |
|     rebuilt by the harvester's own builder | 0 | 1 | 1 | 1 | 1 | 4 |
|     rebuilt on the cut tile itself | 0 | 0 | 0 | 1 | 1 | 2 |
|     the reconnection was cut again later | 1 | 2 | 2 | 4 | 1 | 10 |
|       ... by the same spike | 0 | 0 | 0 | 1 | 0 | 1 |
|   by spike: n | 19 | 14 | 30 | 34 | 27 | 124 |
|     reconnected later (same harvester) | 1/19 (5%) | 2/14 (14%) | 3/30 (10%) | 5/34 (15%) | 2/27 (7%) | 13/124 (10%) |
|     delay in rounds (median Q1-Q3) | 54 (54-54) | 69.5 (53.2-85.8) | 9 (7-74) | 22 (20-36) | 12.5 (6.8-18.2) | 24 (15-54) |
|     reconnected within 10 / 30 rounds | 0 / 0 | 0 / 0 | 2 / 2 | 0 / 3 | 1 / 2 | 3 / 7 |
|     harvester died / game ended still cut | 16 / 2 | 11 / 1 | 15 / 12 | 27 / 2 | 24 / 1 | 93 / 18 |
|     new path tiles rebuilt (median Q1-Q3) | 5 (5-5) | 11 (10-12) | 3 (2.5-8) | 5 (3-6) | 1.5 (1.2-1.8) | 5 (2-9) |
|     rebuilt by the harvester's own builder | 0 | 1 | 1 | 1 | 1 | 4 |
|     rebuilt on the cut tile itself | 0 | 0 | 0 | 1 | 1 | 2 |
|     the reconnection was cut again later | 1 | 2 | 2 | 4 | 1 | 10 |
|       ... by the same spike | 0 | 0 | 0 | 1 | 0 | 1 |
|   not by spike: n | 0 | 14 | 6 | 5 | 2 | 27 |
|     reconnected later (same harvester) | 0/0 | 0/14 (0%) | 0/6 (0%) | 0/5 (0%) | 0/2 (0%) | 0/27 (0%) |
|     delay in rounds (median Q1-Q3) | - | - | - | - | - | - |
|     reconnected within 10 / 30 rounds | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
|     harvester died / game ended still cut | 0 / 0 | 8 / 6 | 0 / 6 | 4 / 1 | 2 / 0 | 14 / 13 |
|     new path tiles rebuilt (median Q1-Q3) | - | - | - | - | - | - |
|     rebuilt by the harvester's own builder | 0 | 0 | 0 | 0 | 0 | 0 |
|     rebuilt on the cut tile itself | 0 | 0 | 0 | 0 | 0 | 0 |
|     the reconnection was cut again later | 0 | 0 | 0 | 0 | 0 | 0 |
|       ... by the same spike | 0 | 0 | 0 | 0 | 0 | 0 |

### 2c. what became of a harvester after its first cut (whole game, first cuts by spike or not, harvesters never reconnected before death)

  cut by other -> died: builder: 6
  cut by other -> died: spike: 8
  cut by other -> stood to the game end: 13
  cut by spike -> died: builder: 3
  cut by spike -> died: spike: 93
  cut by spike -> died: turret: 6
  cut by spike -> stood to the game end: 22

rounds from the first cut to the harvester's death (median Q1-Q3): 29.5 (4-120.2); among harvesters first cut by a spike and then killed by a spike, the killing (deciding) spike was placed in the same round as the cutting spike: 38/93

### 3. never connected Ti harvesters (non-oresund, whole life)

| quantity | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| never connected harvesters (whole life) | 13 | 17 | 24 | 16 | 23 | 93 |
|   blocked_enemy_barrier | 0 | 5 | 0 | 0 | 0 | 5 |
|   blocked_enemy_belt_refuses | 0 | 1 | 0 | 0 | 0 | 1 |
|   chain_unfinished_dead_end_empty | 4 | 0 | 1 | 3 | 6 | 14 |
|   no_chain_started | 9 | 11 | 23 | 13 | 17 | 73 |
| harvester died (not game end) / still standing at the end | 4 / 9 | 10 / 7 | 3 / 21 | 9 / 7 | 18 / 5 | 44 / 49 |
|   death cause among died: spike / builder / turret / self_removed / other | 4 / 0 / 0 / 0 / 0 | 1 / 8 / 1 / 0 / 0 | 3 / 0 / 0 / 0 / 0 | 9 / 0 / 0 / 0 / 0 | 13 / 4 / 1 / 0 / 0 | 30 / 12 / 2 / 0 / 0 |
| life length in rounds (median Q1-Q3) | 126 (70-243) | 142 (77-269) | 549 (101.8-884.8) | 93.5 (40-236) | 73 (33-181) | 126 (62-385) |
| enemy-caused belt loss within Chebyshev 3 during its life | 5 | 3 | 1 | 9 | 10 | 28 |
| forward belts from the harvester at its last round (median Q1-Q3) | 0 (0-4) | 0 (0-6) | 0 (0-0) | 0 (0-0) | 0 (0-0.5) | 0 (0-0) |
| harvester Chebyshev to our core / born round (median Q1-Q3) | 12 (11-17) / 68 (47-90) | 11 (7-16) / 117 (64-156) | 12 (11-19) / 111.5 (97.8-167.2) | 9.5 (7-12) / 96 (74.2-151.5) | 12 (8-12.5) / 132 (91-169) | 12 (8-16) / 113 (76-162) |
|   same for the connected harvesters | 4 (3-8) / 35 (14-118.2) | 4 (4-7) / 34 (14-65.5) | 6 (4-11) / 52 (20-78) | 6.5 (4-11) / 46 (17.5-88) | 4 (2-6.2) / 60.5 (19.5-293.2) | 4 (4-8) / 42 (15.8-92) |
| our belts built within Chebyshev 2 of it while it stood: none / 1-3 / >= 4 | 9 / 3 / 1 | 14 / 2 / 1 | 23 / 0 / 1 | 9 / 6 / 1 | 19 / 2 / 2 | 74 / 13 / 6 |
| builder of the harvester found | 13 | 17 | 24 | 16 | 23 | 93 |
|   builder died within 30 rounds after the harvester was built | 0 | 0 | 2 | 2 | 5 | 9 |
|   builds by that builder in the 30 rounds after (not the harvester): 0 / 1-3 / >= 4 | 8 / 3 / 2 | 10 / 6 / 1 | 14 / 10 / 0 | 9 / 1 / 6 | 17 / 3 / 3 | 58 / 23 / 12 |
|   of them none within Chebyshev 6 of the harvester | 9 | 11 | 17 | 11 | 19 | 67 |
|   builder Chebyshev to the harvester 10 / 30 rounds after (median) | 4 (3-7) / 6.5 (3.8-10) | 5 (4-6) / 9 (4-12) | 6 (4-6) / 10 (7-13) | 6 (3.5-7) / 7 (4.5-14.5) | 4 (3.2-6) / 10 (6-12) | 5 (3.8-6) / 9 (4-12) |
| never connected by r150 and born <= r150 (incl. connected later) | 11 | 12 | 18 | 12 | 15 | 68 |

terminus class counts (dead end farthest from the harvester): {'empty': 14, None: 73, 'enemy:barrier': 5, 'enemy_belt_refuses': 1}

label x builder state:
   ('blocked_enemy_barrier', 'builder_built_near_in_30') 3
   ('blocked_enemy_barrier', 'builder_no_near_build_in_30') 2
   ('blocked_enemy_belt_refuses', 'builder_no_near_build_in_30') 1
   ('chain_unfinished_dead_end_empty', 'builder_built_near_in_30') 5
   ('chain_unfinished_dead_end_empty', 'builder_died<=30') 3
   ('chain_unfinished_dead_end_empty', 'builder_no_near_build_in_30') 6
   ('no_chain_started', 'builder_built_near_in_30') 16
   ('no_chain_started', 'builder_died<=30') 6
   ('no_chain_started', 'builder_no_near_build_in_30') 51

label x life length x end:
   ('blocked_enemy_barrier', 'age<=30', 'stood') 1
   ('blocked_enemy_barrier', 'age>100', 'stood') 4
   ('blocked_enemy_belt_refuses', 'age>100', 'stood') 1
   ('chain_unfinished_dead_end_empty', 'age<=100', 'died') 3
   ('chain_unfinished_dead_end_empty', 'age<=100', 'stood') 1
   ('chain_unfinished_dead_end_empty', 'age<=30', 'died') 3
   ('chain_unfinished_dead_end_empty', 'age<=30', 'stood') 1
   ('chain_unfinished_dead_end_empty', 'age>100', 'died') 1
   ('chain_unfinished_dead_end_empty', 'age>100', 'stood') 5
   ('no_chain_started', 'age<=100', 'died') 18
   ('no_chain_started', 'age<=100', 'stood') 5
   ('no_chain_started', 'age<=30', 'died') 6
   ('no_chain_started', 'age<=30', 'stood') 2
   ('no_chain_started', 'age>100', 'died') 13
   ('no_chain_started', 'age>100', 'stood') 29

### 4. cover of k empty tiles beside our chain within Chebyshev 4 of the core (<= r150, first cuts), n=89 spike cuts

| group | n | rank <= 8 | rank <= 12 | rank <= 20 | rank <= 30 | in E but rank > 30 | spike stood before chain (spike_first) | not in E: outside4 | not in E: occupied at ref | not in E: no chain adj at ref | block/wall |
|---|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR Tung | 18 | 18 | 18 | 18 | 18 | 0 | 0 | 0 | 0 | 0 | 0 |
| Pantheon | 14 | 12 | 12 | 12 | 12 | 0 | 0 | 2 | 0 | 0 | 0 |
| Torsko | 16 | 11 | 16 | 16 | 16 | 0 | 0 | 0 | 0 | 0 | 0 |
| Cookie SE | 16 | 11 | 11 | 11 | 11 | 0 | 0 | 5 | 0 | 0 | 0 |
| Erebus | 25 | 18 | 18 | 20 | 20 | 0 | 1 | 5 | 0 | 0 | 0 |
| all | 89 | 70 | 75 | 77 | 77 | 0 | 1 | 12 | 0 | 0 | 0 |

### 4. cover of k empty tiles beside our chain within Chebyshev 4 of the core (<= r150, all cut events), n=92 spike cuts

| group | n | rank <= 8 | rank <= 12 | rank <= 20 | rank <= 30 | in E but rank > 30 | spike stood before chain (spike_first) | not in E: outside4 | not in E: occupied at ref | not in E: no chain adj at ref | block/wall |
|---|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR Tung | 19 | 19 | 19 | 19 | 19 | 0 | 0 | 0 | 0 | 0 | 0 |
| Pantheon | 14 | 12 | 12 | 12 | 12 | 0 | 0 | 2 | 0 | 0 | 0 |
| Torsko | 16 | 11 | 16 | 16 | 16 | 0 | 0 | 0 | 0 | 0 | 0 |
| Cookie SE | 17 | 12 | 12 | 12 | 12 | 0 | 1 | 5 | 0 | 0 | 0 |
| Erebus | 26 | 19 | 19 | 21 | 21 | 0 | 1 | 5 | 0 | 0 | 0 |
| all | 92 | 73 | 78 | 80 | 80 | 0 | 2 | 12 | 0 | 0 | 0 |

### 4. cover of k empty tiles beside our chain within Chebyshev 4 of the core (whole game, first cuts), n=124 spike cuts

| group | n | rank <= 8 | rank <= 12 | rank <= 20 | rank <= 30 | in E but rank > 30 | spike stood before chain (spike_first) | not in E: outside4 | not in E: occupied at ref | not in E: no chain adj at ref | block/wall |
|---|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR Tung | 19 | 19 | 19 | 19 | 19 | 0 | 0 | 0 | 0 | 0 | 0 |
| Pantheon | 14 | 12 | 12 | 12 | 12 | 0 | 0 | 2 | 0 | 0 | 0 |
| Torsko | 30 | 17 | 22 | 22 | 22 | 0 | 0 | 8 | 0 | 0 | 0 |
| Cookie SE | 34 | 20 | 20 | 20 | 20 | 0 | 0 | 14 | 0 | 0 | 0 |
| Erebus | 27 | 19 | 19 | 22 | 22 | 0 | 1 | 5 | 0 | 0 | 0 |
| all | 124 | 87 | 92 | 95 | 95 | 0 | 1 | 29 | 0 | 0 | 0 |

### 4. cover of k empty tiles beside our chain within Chebyshev 4 of the core (whole game, all cut events), n=133 spike cuts

| group | n | rank <= 8 | rank <= 12 | rank <= 20 | rank <= 30 | in E but rank > 30 | spike stood before chain (spike_first) | not in E: outside4 | not in E: occupied at ref | not in E: no chain adj at ref | block/wall |
|---|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR Tung | 20 | 20 | 20 | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 |
| Pantheon | 15 | 12 | 12 | 12 | 12 | 0 | 0 | 3 | 0 | 0 | 0 |
| Torsko | 32 | 19 | 24 | 24 | 24 | 0 | 0 | 8 | 0 | 0 | 0 |
| Cookie SE | 38 | 23 | 23 | 23 | 23 | 0 | 1 | 15 | 0 | 0 | 0 |
| Erebus | 28 | 20 | 20 | 23 | 23 | 0 | 1 | 5 | 0 | 0 | 0 |
| all | 133 | 94 | 99 | 102 | 102 | 0 | 2 | 31 | 0 | 0 | 0 |

size of E at the placement round - 1 (median Q1-Q3): 11 (9-15)

### 4b. distinct spike tiles per game and pooled by (map, our core): in-sample top-k share of all spike cut events (hindsight, not a rule)

games with >= 1 spike cut: 46 of 60; distinct spike tiles per such game (median Q1-Q3): 2 (1-3); cut events per game: 3 (2-4)

12 (map, core) groups with spike cuts; total spike cut events 133
  top-8 tiles per (map, core) group cover 127/133 = 95% of spike cut events (in-sample)
  top-12 tiles per (map, core) group cover 132/133 = 99% of spike cut events (in-sample)
  top-20 tiles per (map, core) group cover 133/133 = 100% of spike cut events (in-sample)
  top-30 tiles per (map, core) group cover 133/133 = 100% of spike cut events (in-sample)
  distinct tiles per group (median Q1-Q3): 5.5 (3.8-7.2)

per (map, core) group: events / distinct tiles / top-3 tile shares
  hallands core[1, 1]: 23 events, 13 tiles, top [([4, 1], 4), ([8, 9], 4), ([4, 7], 3)]
  hallands core[28, 28]: 19 events, 8 tiles, top [([27, 26], 9), ([24, 25], 2), ([21, 26], 2)]
  fano core[11, 11]: 18 events, 9 tiles, top [([13, 8], 5), ([9, 12], 4), ([10, 9], 3)]
  fano core[3, 3]: 13 events, 7 tiles, top [([2, 6], 2), ([6, 2], 2), ([2, 7], 2)]
  senja core[18, 21]: 12 events, 5 tiles, top [([22, 22], 5), ([21, 21], 2), ([21, 22], 2)]
  dovre core[27, 27]: 11 events, 4 tiles, top [([28, 25], 5), ([25, 28], 4), ([30, 27], 1)]
  heimaey core[3, 5]: 10 events, 7 tiles, top [([6, 6], 3), ([6, 5], 2), ([2, 11], 1)]
  heimaey core[21, 13]: 7 events, 3 tiles, top [([21, 11], 3), ([18, 18], 3), ([24, 8], 1)]
  dovre core[2, 2]: 7 events, 6 tiles, top [([2, 5], 2), ([5, 2], 1), ([0, 4], 1)]
  tjorn core[3, 13]: 6 events, 2 tiles, top [([1, 11], 4), ([1, 12], 2)]
  senja core[18, 3]: 5 events, 4 tiles, top [([21, 6], 2), ([24, 2], 1), ([20, 1], 1)]
  tjorn core[17, 13]: 2 events, 1 tiles, top [([15, 16], 2)]
