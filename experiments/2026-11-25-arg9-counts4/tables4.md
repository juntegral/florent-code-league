# counts4 tables (arg9 section 14.9). n = enemy spikes that came to our existing line (counts3 part1 set). `*` = n < 10.

Spikes 5940 in 453 games (of 787 filtered games). Snapshot r = state after turn r. Window W=30 rounds before b; pre-emption window k=1..10.


### 1.0 builder attribution

event = the builder_build event on S's tile at b by an enemy builder; adjacent = no event, the only enemy builder orthogonally adjacent at snapshot b.

| group | n | event | event_multi | adjacent | ambiguous | none | distinct builders |
|---|---|---|---|---|---|---|---|
| ALL | 5940 | 5940/5940 100% | 0/5940 0% | 0/5940 0% | 0/5940 0% | 0/5940 0% | 1324 |
| r1-8 | 3171 | 3171/3171 100% | 0/3171 0% | 0/3171 0% | 0/3171 0% | 0/3171 0% | 806 |
| r9-25 | 2769 | 2769/2769 100% | 0/2769 0% | 0/2769 0% | 0/2769 0% | 0/2769 0% | 518 |
| EMPEROR Tung | 486 | 486/486 100% | 0/486 0% | 0/486 0% | 0/486 0% | 0/486 0% | 147 |
| Pantheon | 415 | 415/415 100% | 0/415 0% | 0/415 0% | 0/415 0% | 0/415 0% | 115 |
| Torsko | 1007 | 1007/1007 100% | 0/1007 0% | 0/1007 0% | 0/1007 0% | 0/1007 0% | 136 |
| Cookie SE | 610 | 610/610 100% | 0/610 0% | 0/610 0% | 0/610 0% | 0/610 0% | 126 |
| Erebus | 847 | 847/847 100% | 0/847 0% | 0/847 0% | 0/847 0% | 0/847 0% | 194 |

### 1.1 builder path in [b-30, b] (window)

in6 = first round the builder is within Chebyshev 6 of our core; in3 = within Chebyshev 3 of S's tile. 'already inside' = first observed position in the window already satisfies it (lead is a lower bound then, so excluded from the lead median). n = spikes with an attributed builder.

| group | n | builder born in window | in6: entered / already inside at window start / never | in6 lead b-t (entered) | in3: entered / already inside / never | in3 lead (entered) |
|---|---|---|---|---|---|---|
| ALL | 5940 | 495/5940 8% | 2165/2401/1374 | 14 (7-22) | 4652/1288/0 | 9 (5-17) |
| r1-8 | 3171 | 363/3171 11% | 1096/1406/669 | 13 (7-21) | 2504/667/0 | 8 (5-17) |
| r9-25 | 2769 | 132/2769 5% | 1069/995/705 | 14 (6-22) | 2148/621/0 | 9 (5-17) |
| EMPEROR Tung | 486 | 58/486 12% | 202/185/99 | 15 (9-21) | 403/83/0 | 7 (5-14) |
| Pantheon | 415 | 41/415 10% | 146/174/95 | 14 (6.2-22.8) | 301/114/0 | 8 (5-18) |
| Torsko | 1007 | 0/1007 0% | 419/355/233 | 15 (7-23) | 793/214/0 | 8 (5-16) |
| Cookie SE | 610 | 77/610 13% | 174/237/199 | 13 (6-21) | 480/130/0 | 9 (5-17) |
| Erebus | 847 | 96/847 11% | 279/456/112 | 13 (7-22) | 698/149/0 | 8 (5-16) |

### 1.2 where the builder came from (window), angle to the our-core to enemy-core axis: front <= 45, flank 45-135, back > 135

origin none = already inside at window start (no outside tile observed).

| group | n | origin = last tile outside Cheb 6 before entry | entry tile (first tile within Cheb 6) | position at window start |
|---|---|---|---|---|
| ALL | 5940 | front 1882/5940 32% flank 283/5940 5% back 0/5940 0% none 3775/5940 64% | front 3211/5940 54% flank 1241/5940 21% back 114/5940 2% none 1374/5940 23% | front 4579/5940 77% flank 1247/5940 21% back 114/5940 2% |
| r1-8 | 3171 | front 967/3171 30% flank 129/3171 4% back 0/3171 0% none 2075/3171 65% | front 1701/3171 54% flank 740/3171 23% back 61/3171 2% none 669/3171 21% | front 2338/3171 74% flank 772/3171 24% back 61/3171 2% |
| r9-25 | 2769 | front 915/2769 33% flank 154/2769 6% back 0/2769 0% none 1700/2769 61% | front 1510/2769 55% flank 501/2769 18% back 53/2769 2% none 705/2769 25% | front 2241/2769 81% flank 475/2769 17% back 53/2769 2% |
| EMPEROR Tung | 486 | front 197/486 41% flank 5/486 1% back 0/486 0% none 284/486 58% | front 308/486 63% flank 74/486 15% back 5/486 1% none 99/486 20% | front 403/486 83% flank 78/486 16% back 5/486 1% |
| Pantheon | 415 | front 141/415 34% flank 5/415 1% back 0/415 0% none 269/415 65% | front 246/415 59% flank 70/415 17% back 4/415 1% none 95/415 23% | front 329/415 79% flank 82/415 20% back 4/415 1% |
| Torsko | 1007 | front 368/1007 37% flank 51/1007 5% back 0/1007 0% none 588/1007 58% | front 596/1007 59% flank 148/1007 15% back 30/1007 3% none 233/1007 23% | front 846/1007 84% flank 131/1007 13% back 30/1007 3% |
| Cookie SE | 610 | front 140/610 23% flank 34/610 6% back 0/610 0% none 436/610 71% | front 259/610 42% flank 151/610 25% back 1/610 0% none 199/610 33% | front 447/610 73% flank 162/610 27% back 1/610 0% |
| Erebus | 847 | front 221/847 26% flank 58/847 7% back 0/847 0% none 568/847 67% | front 423/847 50% flank 281/847 33% back 31/847 4% none 112/847 13% | front 533/847 63% flank 283/847 33% back 31/847 4% |

### 1.3 builder over its whole life up to b (not windowed)

A builder that stays near our core for a long time has a large lead; this counts lingering, not arrival.

| group | n | ever within Cheb 6 of our core / lead b-t | ever within Cheb 3 of S / lead | origin (life) |
|---|---|---|---|---|
| ALL | 5940 | 4982 / lead 68 (23-134) | 5940 / lead 29 (8-96) | front 4286 flank 353 back 0 none 1301 |
| r1-8 | 3171 | 2654 / lead 58 (19-120) | 3171 / lead 24 (7-81.5) | front 2280 flank 202 back 0 none 689 |
| r9-25 | 2769 | 2328 / lead 81 (30-154.2) | 2769 / lead 38 (10-111) | front 2006 flank 151 back 0 none 612 |
| EMPEROR Tung | 486 | 411 / lead 51 (18-96.5) | 486 / lead 21 (6-81.8) | front 410 flank 1 back 0 none 75 |
| Pantheon | 415 | 346 / lead 50 (16-99.8) | 415 / lead 27 (8-79.5) | front 303 flank 8 back 0 none 104 |
| Torsko | 1007 | 878 / lead 85.5 (30-169) | 1007 / lead 44 (11-127) | front 827 flank 51 back 0 none 129 |
| Cookie SE | 610 | 448 / lead 57 (20-114) | 610 / lead 18 (6-46) | front 331 flank 42 back 0 none 237 |
| Erebus | 847 | 771 / lead 72 (22-146) | 847 / lead 32 (7-104) | front 602 flank 115 back 0 none 130 |

### 2.1 visibility of the builder (window [b-30, b])

seen = some our unit within vision radius² of the builder's snapshot-t tile (builders 20, core 36 over 4 tiles, gunner 13, sentinel 32, launcher 26, spike 8 per docs/florent-docs.md:1366,1370; no occlusion). all = with turrets; b+c = builders and core only (the counts2 approximation). Lead median is over seen spikes; cells 'lead >= k' have denominator = all attributed spikes.

| group | n | seen (all units) / n | lead b-t median (Q1-Q3) | seen builders+core only / n | lead (b+c) | lead >= 1 | lead >= 5 | lead >= 10 | of which already seen at window start (lead capped 30) | first seen inside window (not censored): n / lead | whole life: lead_all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 5940 | 5713/5940 | 30 (21-30) | 5617/5940 | 30 (19-30) | 5705/5940 96% | 5547/5940 93% | 5162/5940 87% | 3385/5940 57% | 2328 / 17 (10-25) | 90 (39-174) |
| r1-8 | 3171 | 3066/3171 | 30 (20-30) | 3027/3171 | 30 (18-30) | 3065/3171 97% | 2996/3171 94% | 2759/3171 87% | 1812/3171 57% | 1254 / 16 (10-24) | 73 (29-141) |
| r9-25 | 2769 | 2647/2769 | 30 (22-30) | 2590/2769 | 30 (20-30) | 2640/2769 95% | 2551/2769 92% | 2403/2769 87% | 1573/2769 57% | 1074 / 18 (10-25) | 111 (53-217.8) |
| EMPEROR Tung | 486 | 479/486 | 30 (18.5-30) | 469/486 | 30 (16-30) | 478/486 98% | 469/486 97% | 431/486 89% | 271/486 56% | 208 / 16 (10-23) | 58 (28-101.5) |
| Pantheon | 415 | 404/415 | 30 (20-30) | 400/415 | 30 (19-30) | 404/415 97% | 393/415 95% | 353/415 85% | 234/415 56% | 170 / 16 (8.2-24) | 100 (35-214) |
| Torsko | 1007 | 961/1007 | 30 (24-30) | 942/1007 | 30 (23-30) | 956/1007 95% | 933/1007 93% | 893/1007 89% | 598/1007 59% | 363 / 20 (12-26) | 148.5 (72-254.2) |
| Cookie SE | 610 | 570/610 | 30 (19-30) | 556/610 | 30 (18-30) | 570/610 93% | 550/610 90% | 513/610 84% | 327/610 54% | 243 / 18 (10-25) | 74 (32-140) |
| Erebus | 847 | 832/847 | 30 (19-30) | 825/847 | 30 (18-30) | 832/847 98% | 819/847 97% | 750/847 89% | 507/847 60% | 325 / 15 (9-24) | 72 (23-145.2) |

### 2.2 our builder within Chebyshev 1 of S's tile in [b-10, b]

R-BLD-02: only a conveyor can be built on a tile where a Builder Bot stands (rules/register.jsonl:32, engine P02 confirmed; doc silent). 'On the tile' in an earlier snapshot is not a block at b unless the unit stays; snapshot order inside a round is not known.

| group | n | any round in b-10..b-1 | any round in b-10..b | ON S's tile in b-10..b-1 | rounds (b-10..b-1) when >0, median |
|---|---|---|---|---|---|
| ALL | 5940 | 2351/5940 40% | 2425/5940 41% | 680/5940 11% | 5 (3-8) |
| r1-8 | 3171 | 1354/3171 43% | 1385/3171 44% | 438/3171 14% | 5 (3-8) |
| r9-25 | 2769 | 997/2769 36% | 1040/2769 38% | 242/2769 9% | 4 (2-8) |
| EMPEROR Tung | 486 | 197/486 41% | 201/486 41% | 61/486 13% | 6 (4-8) |
| Pantheon | 415 | 219/415 53% | 223/415 54% | 76/415 18% | 6 (3-9) |
| Torsko | 1007 | 272/1007 27% | 284/1007 28% | 67/1007 7% | 4 (2-8) |
| Cookie SE | 610 | 218/610 36% | 224/610 37% | 67/610 11% | 5 (3-8) |
| Erebus | 847 | 402/847 47% | 409/847 48% | 141/847 17% | 5 (3-8) |

### 3.1 pre-emption feasibility: at snapshot b-k, S's tile empty (no building, buildable terrain) AND orthogonally adjacent to one of our builders

counts only; says nothing about Ti, cooldown, whether we would have chosen to build. Denominator = all spikes in the group (those with b < k are cut short).

| group | n | feasible at k=1 | k=2 | k=3 | k=5 | k=10 | feasible at some k in 1..10 | same, tile also free of any bot | tile empty at all k=1..10 | our builder orth-adjacent at some k |
|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 5940 | 555/5940 9% | 550/5940 9% | 571/5940 10% | 583/5940 10% | 526/5940 9% | 1765/5940 30% | 1733/5940 29% | 5252/5940 88% | 1851/5940 31% |
| r1-8 | 3171 | 336/3171 11% | 340/3171 11% | 357/3171 11% | 358/3171 11% | 336/3171 11% | 1079/3171 34% | 1063/3171 34% | 2806/3171 88% | 1118/3171 35% |
| r9-25 | 2769 | 219/2769 8% | 210/2769 8% | 214/2769 8% | 225/2769 8% | 190/2769 7% | 686/2769 25% | 670/2769 24% | 2446/2769 88% | 733/2769 26% |
| EMPEROR Tung | 486 | 36/486 7% | 53/486 11% | 61/486 13% | 62/486 13% | 46/486 9% | 170/486 35% | 170/486 35% | 436/486 90% | 173/486 36% |
| Pantheon | 415 | 76/415 18% | 65/415 16% | 72/415 17% | 61/415 15% | 52/415 13% | 168/415 40% | 166/415 40% | 362/415 87% | 173/415 42% |
| Torsko | 1007 | 48/1007 5% | 50/1007 5% | 51/1007 5% | 62/1007 6% | 56/1007 6% | 187/1007 19% | 185/1007 18% | 917/1007 91% | 197/1007 20% |
| Cookie SE | 610 | 49/610 8% | 54/610 9% | 48/610 8% | 47/610 8% | 60/610 10% | 166/610 27% | 166/610 27% | 530/610 87% | 175/610 29% |
| Erebus | 847 | 82/847 10% | 81/847 10% | 92/847 11% | 99/847 12% | 100/847 12% | 322/847 38% | 315/847 37% | 780/847 92% | 334/847 39% |

### 3.2 builder vs our gunners / sentinels in [b-10, b]

range uses snapshot-t positions of the builder and of our turrets (Euclid² <= r² per docs/florent-docs.md:1370); ray = forward line of the turret's facing, obstacles ignored. A hit is an update_hp < 0 on the builder in that turn with an our fire_turret on its tile (this or previous turn tile) or an our builder_attack on it.

| group | n | within gunner r² 13 (circle) some round | on a gunner's forward ray within r² 13 | within sentinel r² 32 | on a sentinel's ray | lost HP in window | lost HP traced to our turret/builder | of which turret | of which builder | HP at b < 40 | HP at b median |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 5940 | 1073/5940 18% | 249/5940 4% | 16/5940 0% | 1/5940 0% | 489/5940 8% | 486/5940 8% | 486/5940 8% | 0/5940 0% | 1550/5940 26% | 40 (33-40) |
| r1-8 | 3171 | 528/3171 17% | 129/3171 4% | 3/3171 0% | 0/3171 0% | 335/3171 11% | 334/3171 11% | 334/3171 11% | 0/3171 0% | 956/3171 30% | 40 (28-40) |
| r9-25 | 2769 | 545/2769 20% | 120/2769 4% | 13/2769 0% | 1/2769 0% | 154/2769 6% | 152/2769 5% | 152/2769 5% | 0/2769 0% | 594/2769 21% | 40 (40-40) |
| EMPEROR Tung | 486 | 49/486 10% | 7/486 1% | 0/486 0% | 0/486 0% | 11/486 2% | 11/486 2% | 11/486 2% | 0/486 0% | 39/486 8% | 40 (40-40) |
| Pantheon | 415 | 50/415 12% | 13/415 3% | 0/415 0% | 0/415 0% | 56/415 13% | 56/415 13% | 56/415 13% | 0/415 0% | 161/415 39% | 40 (26-40) |
| Torsko | 1007 | 178/1007 18% | 43/1007 4% | 1/1007 0% | 0/1007 0% | 37/1007 4% | 37/1007 4% | 37/1007 4% | 0/1007 0% | 117/1007 12% | 40 (40-40) |
| Cookie SE | 610 | 134/610 22% | 37/610 6% | 0/610 0% | 0/610 0% | 52/610 9% | 52/610 9% | 52/610 9% | 0/610 0% | 177/610 29% | 40 (33-40) |
| Erebus | 847 | 146/847 17% | 40/847 5% | 2/847 0% | 0/847 0% | 151/847 18% | 151/847 18% | 151/847 18% | 0/847 0% | 374/847 44% | 40 (28-40) |

### 4.1 where S's tile lies along our line

primary class = class of the beside conveyor/splitter with the smallest belt-step distance to the core at snapshot b-1 (dc = 1 for a tile that feeds the core). Belt walk as scene.chain_connected, own implementation `meas4.flow`.

| group | n | core3 (beside a line tile within 3 belt steps of the core) | middle | harv3 (within 3 steps of a harvester, not core3) | line not connected to core | beside harvester only | short line (core3 and harv3) | dc median (steps to core of the core-most beside tile) | any beside tile of class (counts, overlapping) |
|---|---|---|---|---|---|---|---|---|---|
| ALL | 5940 | 1485/5940 25% | 675/5940 11% | 364/5940 6% | 3091/5940 52% | 325/5940 5% | 173/5940 3% | 2 (1-7) | core3 1485 middle 1196 harv3 684 harvester 1438 no_core_path 3456 |
| r1-8 | 3171 | 821/3171 26% | 323/3171 10% | 209/3171 7% | 1659/3171 52% | 159/3171 5% | 90/3171 3% | 2 (1-6) | core3 821 middle 649 harv3 404 harvester 827 no_core_path 1860 |
| r9-25 | 2769 | 664/2769 24% | 352/2769 13% | 155/2769 6% | 1432/2769 52% | 166/2769 6% | 83/2769 3% | 3 (1-7) | core3 664 middle 547 harv3 280 harvester 611 no_core_path 1596 |
| EMPEROR Tung | 486 | 153/486 31% | 43/486 9% | 23/486 5% | 251/486 52% | 16/486 3% | 14/486 3% | 1 (1-6) | core3 153 middle 85 harv3 49 harvester 146 no_core_path 279 |
| Pantheon | 415 | 106/415 26% | 40/415 10% | 27/415 7% | 219/415 53% | 23/415 6% | 5/415 1% | 3 (1-5) | core3 106 middle 97 harv3 51 harvester 85 no_core_path 250 |
| Torsko | 1007 | 185/1007 18% | 124/1007 12% | 41/1007 4% | 601/1007 60% | 56/1007 6% | 19/1007 2% | 3 (1-9) | core3 185 middle 180 harv3 79 harvester 185 no_core_path 652 |
| Cookie SE | 610 | 145/610 24% | 100/610 16% | 53/610 9% | 283/610 46% | 29/610 5% | 16/610 3% | 4 (1-10.8) | core3 145 middle 173 harv3 105 harvester 172 no_core_path 334 |
| Erebus | 847 | 192/847 23% | 57/847 7% | 55/847 6% | 492/847 58% | 51/847 6% | 27/847 3% | 2 (1-5) | core3 192 middle 137 harv3 101 harvester 227 no_core_path 540 |

### 4.2 spike-able tiles at snapshot b-1, per spike

empty = no building, not wall/void, outside our core's 4x4 block (R-SPK-02); units standing on a tile are ignored. median (Q1-Q3).

| group | n | empty tiles within Cheb 1 of our line AND within Cheb 6 of our core | same, ore tiles excluded | alt: line tile within Cheb 6, neighbour any distance | our line tiles (all) |
|---|---|---|---|---|---|
| ALL | 5940 | 19 (13-25) | 19 (12-24) | 21 (13-28) | 28 (17-44) |
| r1-8 | 3171 | 19 (12-25) | 18 (12-24) | 20 (13-28) | 26 (15-40) |
| r9-25 | 2769 | 20 (13-25) | 20 (13-24) | 22 (14-28) | 32 (19-47) |
| EMPEROR Tung | 486 | 21.5 (13-28) | 21 (13-27) | 24 (13-33) | 27 (15-40) |
| Pantheon | 415 | 19 (14-23) | 18 (14-22) | 22 (16-25.5) | 28 (18-45.5) |
| Torsko | 1007 | 15 (11-22) | 15 (11-22) | 16 (12-24.5) | 29 (17-44) |
| Cookie SE | 610 | 19 (13-27) | 18 (12-25) | 19.5 (13-29) | 28 (15-49) |
| Erebus | 847 | 17 (11-24) | 16 (11-23) | 18 (12-26) | 21 (13.5-30) |

### 4.3 spike-able tiles per game (all filtered games; game = one row; value at snapshot r)

| group | games | r=20 | r=30 | r=40 | r=60 | r=80 | r=100 | spikes per game (games with >=1) |
|---|---|---|---|---|---|---|---|---|
| ALL | 787 | 25 (12-32) [n=787] | 22 (15-33) [n=787] | 23 (15-33) [n=787] | 25 (17-33) [n=786] | 25 (17-34) [n=778] | 24 (16-33) [n=767] | 10 (4-19) [n=453] |
| r1-8 | 303 | 24 (12-32) [n=303] | 20 (15-32) [n=303] | 21 (15-32.5) [n=303] | 24 (16-33) [n=303] | 24 (16-34) [n=303] | 23 (15-32.5) [n=299] | 12 (5-19) [n=247] |
| r9-25 | 400 | 22.5 (11-32) [n=400] | 20 (14-33) [n=400] | 23 (15-33) [n=400] | 24 (17-32) [n=399] | 24.5 (17-33) [n=392] | 24 (17-33) [n=386] | 8 (4-18.5) [n=206] |
| EMPEROR Tung | 53 | 17 (11-27) [n=53] | 18 (15-29) [n=53] | 19 (15-30) [n=53] | 24 (18-36) [n=53] | 24 (17-32) [n=53] | 20 (14-29) [n=53] | 7 (2-13.5) [n=47] |
| Pantheon | 53 | 24 (12-32) [n=53] | 21 (15-34) [n=53] | 21 (15-33) [n=53] | 22 (17-30) [n=53] | 23 (17-30) [n=53] | 21 (16-28) [n=53] | 9 (6-16) [n=37] |
| Torsko | 66 | 26 (12-32) [n=66] | 26.5 (15-34.8) [n=66] | 26 (15.2-34.8) [n=66] | 27 (18-32) [n=66] | 26 (17-33) [n=65] | 27 (17-34) [n=64] | 15 (8-40) [n=45] |
| Cookie SE | 46 | 27 (12-32) [n=46] | 24 (15-33) [n=46] | 23 (15.2-33) [n=46] | 25 (17-34.8) [n=46] | 27 (18-35.8) [n=46] | 26 (18.5-35.5) [n=46] | 14.5 (10.8-20) [n=40] |
| Erebus | 63 | 24 (12-32) [n=63] | 19 (13-30) [n=63] | 20 (15-28) [n=63] | 23 (13-31.5) [n=63] | 21 (12.5-35) [n=63] | 21 (14-34) [n=63] | 17 (12-20) [n=52] |

### 4.4 per game: median of n_open over that game's spikes (games with spikes)

| group | games | per-game median n_open: median (Q1-Q3) | min | max |
|---|---|---|---|---|
| ALL | 453 | 20.5 (14-27) | 2 | 44.0 |
| r1-8 | 247 | 20 (13.2-26.8) | 4.5 | 44.0 |
| r9-25 | 206 | 21 (14-28) | 2 | 41 |
| EMPEROR Tung | 47 | 24 (11.5-30) | 6 | 37.5 |
| Pantheon | 37 | 20 (14-24.5) | 10 | 33 |
| Torsko | 45 | 20 (13-31) | 8 | 37 |
| Cookie SE | 40 | 22.2 (16.5-29.6) | 9.0 | 37 |
| Erebus | 52 | 16.2 (12.8-23.2) | 6.0 | 42.0 |

### 4.5 rounds b of the spikes (context)

| group | n | b median (Q1-Q3) | b <= 30 | b <= 60 |
|---|---|---|---|---|
| ALL | 5940 | 186.5 (97-317) | 360/5940 6% | 834/5940 14% |
| r1-8 | 3171 | 171 (80-294) | 273/3171 9% | 601/3171 19% |
| r9-25 | 2769 | 208 (116-348) | 87/2769 3% | 233/2769 8% |
| EMPEROR Tung | 486 | 159.5 (68.5-309) | 44/486 9% | 105/486 22% |
| Pantheon | 415 | 164 (67-369.5) | 39/415 9% | 93/415 22% |
| Torsko | 1007 | 244 (144-396.5) | 0/1007 0% | 21/1007 2% |
| Cookie SE | 610 | 200.5 (115.2-288.5) | 43/610 7% | 84/610 14% |
| Erebus | 847 | 150 (68-243) | 81/847 10% | 191/847 23% |
