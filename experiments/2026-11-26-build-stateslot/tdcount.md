# task_drop counts (35 server-game reruns, tasklog folder; material only)

games with lines read: 35, lines: 610, games whose tasklog rerun is not the server game: 0

## by path (why)

| why | lines | harvester stands (h=1) | h=1, not connected on my map | of those claim only (co=1) | opponents (unconnected) |
|---|---|---|---|---|---|
| finish_blocked:plan_far | 265 | 30 | 29 | 0 | 5 |
| finish_done:delivered | 142 | 142 | 0 | 0 | 0 |
| finish_blocked:enemy_bld | 113 | 0 | 0 | 0 | 0 |
| finish_done:claim_only | 46 | 46 | 44 | 44 | 5 |
| pick_board_gone | 25 | 2 | 2 | 0 | 2 |
| squad_join | 12 | 0 | 0 | 0 | 0 |
| finish_blocked:other_bld | 4 | 0 | 0 | 0 | 0 |
| finish_blocked:replan_nopath | 3 | 0 | 0 | 0 | 0 |
| total | 610 | 220 | 75 | 44 | 5 |

## by state slot (last finished turn)

| st | lines | harvester stands (h=1) | h=1, not connected on my map | of those claim only (co=1) | opponents (unconnected) |
|---|---|---|---|---|---|
| task | 295 | 191 | 54 | 37 | 5 |
| explore | 230 | 16 | 10 | 2 | 4 |
| ld | 28 | 4 | 3 | 2 | 2 |
| guard | 25 | 2 | 2 | 0 | 2 |
| defend | 17 | 3 | 2 | 1 | 2 |
| sweep | 7 | 2 | 2 | 2 | 1 |
| emergency | 6 | 2 | 2 | 0 | 2 |
| None | 2 | 0 | 0 | 0 | 0 |
| total | 610 | 220 | 75 | 44 | 5 |

## h=1 conn=0: path x state

| path | state | n |
|---|---|---|
| finish_done:claim_only | task | 37 |
| finish_blocked:plan_far | task | 17 |
| finish_blocked:plan_far | explore | 8 |
| pick_board_gone | emergency | 2 |
| finish_done:claim_only | ld | 2 |
| finish_done:claim_only | explore | 2 |
| finish_blocked:plan_far | guard | 2 |
| finish_done:claim_only | sweep | 2 |
| finish_blocked:plan_far | defend | 1 |
| finish_done:claim_only | defend | 1 |
| finish_blocked:plan_far | ld | 1 |

## h=1 conn=0: did this task place the harvester (placed), replans before the drop (rp)

| path | placed=1 | placed=0 | rp values |
|---|---|---|---|
| finish_blocked:plan_far | 14 | 15 | 0: 12, 1: 10, 2: 4, 3: 3 |
| finish_done:claim_only | 37 | 7 | 0: 32, 1: 4, 2: 6, 3: 2 |
| pick_board_gone | 1 | 1 | 0: 1, 2: 1 |

## h=1 conn=0: chain jobs left (conveyor and harvester jobs not done on my map; - = no job list)

| path | left values |
|---|---|
| finish_blocked:plan_far | -: 29 |
| finish_done:claim_only | 0: 44 |
| pick_board_gone | 11: 1, 6: 1 |

## h=1 conn=0: the harvester's fate in the replay (games where the tasklog rerun is the server game)

| path | n | conn_at_drop | later | died | end | no_match | r150 unconnected / connected / gone (drops < r150) |
|---|---|---|---|---|---|---|---|
| finish_blocked:plan_far | 29 | 0 | 1 | 21 | 4 | 3 | 2 / 0 / 7 |
| finish_done:claim_only | 44 | 0 | 0 | 17 | 25 | 2 | 20 / 0 / 5 |
| pick_board_gone | 2 | 0 | 0 | 0 | 0 | 2 | 0 / 0 / 0 |
| total | 75 | 0 | 1 | 38 | 29 | 7 | 22 / 0 / 12 |

no_match (no harvester of ours on the tile at turns r-1..r+1 though my map had one): 7; last turn one stood there before the drop: [138, 386, 382, 80, 321, 182, 118]; first turn after: [None, None, None, None, None, None, None]

later: rounds from the drop to the first connected turn, median 174 (min 174, max 174)

## h=1 conn=0 lines (all)

| game | opp | map | seat | r | ore | path | state@since | placed | jobs | left | co | rp | sq | board | fate | fate turn | r150 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1304b08d_3 | Pantheon | fano | B | 20 | 8,8 | finish_blocked:plan_far | task@14 | 1 | - | - | 0 | 1 | 0 | 2:0 | died | 27 | gone |
| 1304b08d_3 | Pantheon | fano | B | 43 | 9,6 | finish_blocked:plan_far | task@18 | 1 | - | - | 0 | 1 | 0 | 2:2 | died | 62 | gone |
| 1304b08d_3 | Pantheon | fano | B | 177 | 4,10 | finish_blocked:plan_far | explore@173 | 0 | - | - | 0 | 0 | 0 | 2:3 | no_match | None | None |
| 1304b08d_4 | Pantheon | dovre | B | 64 | 15,7 | finish_done:claim_only | task@48 | 1 | 0 | 0 | 1 | 0 | 0 | 2:3 | died | 140 | gone |
| 1304b08d_4 | Pantheon | dovre | B | 116 | 11,11 | finish_done:claim_only | task@98 | 1 | 0 | 0 | 1 | 0 | 0 | 2:1 | died | 167 | unconnected |
| 1304b08d_4 | Pantheon | dovre | B | 118 | 19,29 | finish_done:claim_only | task@66 | 1 | 0 | 0 | 1 | 2 | 0 | 2:3 | died | 318 | unconnected |
| 1304b08d_4 | Pantheon | dovre | B | 306 | 29,5 | finish_done:claim_only | task@234 | 1 | 0 | 0 | 1 | 0 | 0 | 2:3 | died | 447 | None |
| 1304b08d_5 | Pantheon | hallands | B | 186 | 21,21 | finish_blocked:plan_far | task@42 | 1 | - | - | 0 | 3 | 0 | 2:3 | died | 369 | None |
| 1304b08d_5 | Pantheon | hallands | B | 203 | 21,25 | finish_blocked:plan_far | task@189 | 0 | - | - | 0 | 1 | 0 | 2:3 | died | 245 | None |
| 1304b08d_5 | Pantheon | hallands | B | 207 | 25,17 | finish_blocked:plan_far | explore@204 | 0 | - | - | 0 | 0 | 0 | 2:3 | died | 383 | None |
| 1304b08d_5 | Pantheon | hallands | B | 240 | 25,21 | finish_blocked:plan_far | explore@235 | 0 | - | - | 0 | 0 | 0 | 2:3 | died | 387 | None |
| 1304b08d_5 | Pantheon | hallands | B | 407 | 25,21 | finish_blocked:plan_far | defend@406 | 0 | - | - | 0 | 0 | 0 | 2:2 | no_match | None | None |
| 1304b08d_5 | Pantheon | hallands | B | 423 | 25,17 | finish_done:claim_only | task@404 | 0 | 0 | 0 | 1 | 1 | 0 | 2:0 | no_match | None | None |
| 1304b08d_5 | Pantheon | hallands | B | 526 | 17,25 | finish_done:claim_only | task@501 | 1 | 0 | 0 | 1 | 0 | 0 | 2:1 | end | 999 | None |
| 1304b08d_7 | Pantheon | heimaey | B | 250 | 10,17 | finish_blocked:plan_far | task@202 | 1 | - | - | 0 | 1 | 0 | 2:2 | died | 406 | None |
| 1304b08d_7 | Pantheon | heimaey | B | 342 | 16,18 | finish_blocked:plan_far | task@299 | 1 | - | - | 0 | 1 | 0 | 2:3 | end | 466 | None |
| 539a6e1a_3 | EMPEROR Tu | fano | B | 47 | 8,8 | finish_blocked:plan_far | task@39 | 1 | - | - | 0 | 1 | 0 | 2:0 | died | 73 | gone |
| 539a6e1a_3 | EMPEROR Tu | fano | B | 733 | 7,14 | pick_board_gone | emergency@726 | 0 | 6 | 6 | 0 | 0 | 0 | 1:7 | no_match | None | None |
| 539a6e1a_4 | EMPEROR Tu | dovre | B | 55 | 15,7 | finish_done:claim_only | task@48 | 1 | 0 | 0 | 1 | 0 | 0 | 2:3 | end | 362 | unconnected |
| 539a6e1a_4 | EMPEROR Tu | dovre | B | 74 | 11,11 | finish_done:claim_only | task@69 | 1 | 0 | 0 | 1 | 0 | 0 | 2:3 | end | 362 | unconnected |
| 539a6e1a_6 | EMPEROR Tu | tjorn | B | 35 | 12,15 | finish_blocked:plan_far | task@29 | 1 | - | - | 0 | 1 | 0 | 2:0 | end | 260 | unconnected |
| 539a6e1a_6 | EMPEROR Tu | tjorn | B | 48 | 0,1 | finish_done:claim_only | task@24 | 1 | 0 | 0 | 1 | 0 | 0 | 2:2 | end | 260 | unconnected |
| a5638776_3 | Torsko | fano | A | 89 | 4,10 | finish_done:claim_only | ld@74 | 0 | 0 | 0 | 1 | 0 | 0 | 2:4 | end | 112 | None |
| a5638776_4 | Torsko | dovre | A | 77 | 11,1 | finish_done:claim_only | task@20 | 1 | 0 | 0 | 1 | 1 | 0 | 2:0 | died | 115 | gone |
| a5638776_4 | Torsko | dovre | A | 117 | 19,29 | finish_done:claim_only | task@99 | 1 | 0 | 0 | 1 | 0 | 0 | 2:3 | end | 999 | unconnected |
| a5638776_4 | Torsko | dovre | A | 171 | 11,11 | finish_done:claim_only | ld@142 | 0 | 0 | 0 | 1 | 0 | 0 | 2:2 | died | 652 | None |
| a5638776_4 | Torsko | dovre | A | 228 | 14,14 | finish_blocked:plan_far | explore@226 | 0 | - | - | 0 | 0 | 0 | 2:2 | died | 391 | None |
| a5638776_4 | Torsko | dovre | A | 243 | 14,15 | finish_done:claim_only | task@231 | 1 | 0 | 0 | 1 | 0 | 0 | 2:2 | died | 391 | None |
| a5638776_4 | Torsko | dovre | A | 340 | 1,25 | finish_done:claim_only | task@252 | 1 | 0 | 0 | 1 | 1 | 0 | 2:0 | end | 999 | None |
| a5638776_4 | Torsko | dovre | A | 429 | 7,15 | finish_done:claim_only | explore@341 | 0 | 0 | 0 | 1 | 0 | 0 | 2:0 | died | 689 | None |
| a5638776_4 | Torsko | dovre | A | 610 | 11,1 | finish_done:claim_only | task@602 | 1 | 0 | 0 | 1 | 0 | 0 | 2:2 | died | 738 | None |
| a5638776_5 | Torsko | hallands | A | 94 | 15,17 | finish_done:claim_only | task@80 | 1 | 0 | 0 | 1 | 0 | 0 | 2:1 | end | 653 | unconnected |
| a5638776_5 | Torsko | hallands | A | 102 | 9,25 | finish_done:claim_only | task@86 | 1 | 0 | 0 | 1 | 0 | 0 | 2:0 | end | 653 | unconnected |
| a5638776_5 | Torsko | hallands | A | 110 | 13,21 | finish_done:claim_only | task@104 | 1 | 0 | 0 | 1 | 0 | 0 | 2:0 | end | 653 | unconnected |
| a5638776_5 | Torsko | hallands | A | 124 | 21,21 | finish_done:claim_only | task@113 | 1 | 0 | 0 | 1 | 0 | 0 | 2:0 | end | 653 | unconnected |
| a5638776_5 | Torsko | hallands | A | 127 | 17,25 | finish_done:claim_only | task@105 | 1 | 0 | 0 | 1 | 0 | 0 | 2:2 | end | 653 | unconnected |
| a5638776_5 | Torsko | hallands | A | 195 | 15,13 | finish_blocked:plan_far | task@182 | 1 | - | - | 0 | 3 | 0 | 2:3 | died | 250 | None |
| a5638776_5 | Torsko | hallands | A | 472 | 13,15 | finish_blocked:plan_far | task@380 | 0 | - | - | 0 | 3 | 0 | 2:2 | no_match | None | None |
| a5638776_5 | Torsko | hallands | A | 503 | 15,17 | finish_blocked:plan_far | guard@501 | 0 | - | - | 0 | 0 | 0 | 2:0 | end | 653 | None |
| a5638776_6 | Torsko | tjorn | A | 92 | 15,1 | finish_done:claim_only | task@33 | 1 | 0 | 0 | 1 | 0 | 0 | 2:3 | end | 999 | unconnected |
| a5638776_6 | Torsko | tjorn | A | 101 | 16,1 | finish_done:claim_only | task@96 | 1 | 0 | 0 | 1 | 0 | 0 | 2:3 | end | 999 | unconnected |
| a5638776_6 | Torsko | tjorn | A | 109 | 15,0 | finish_done:claim_only | task@105 | 1 | 0 | 0 | 1 | 0 | 0 | 2:3 | end | 999 | unconnected |
| a5638776_6 | Torsko | tjorn | A | 120 | 16,0 | finish_done:claim_only | task@111 | 1 | 0 | 0 | 1 | 0 | 0 | 2:3 | end | 999 | unconnected |
| a5638776_6 | Torsko | tjorn | A | 379 | 0,1 | finish_done:claim_only | sweep@376 | 0 | 0 | 0 | 1 | 0 | 0 | 2:4 | end | 999 | None |
| a5638776_6 | Torsko | tjorn | A | 382 | 0,0 | finish_done:claim_only | sweep@380 | 0 | 0 | 0 | 1 | 0 | 0 | 2:4 | end | 999 | None |
| a5638776_6 | Torsko | tjorn | A | 390 | 5,1 | finish_done:claim_only | defend@389 | 1 | 0 | 0 | 1 | 2 | 0 | 2:0 | end | 999 | None |
| a5638776_6 | Torsko | tjorn | A | 393 | 5,0 | finish_done:claim_only | task@392 | 1 | 0 | 0 | 1 | 0 | 0 | 2:0 | end | 999 | None |
| a5638776_6 | Torsko | tjorn | A | 563 | 9,15 | finish_blocked:plan_far | explore@499 | 0 | - | - | 0 | 0 | 0 | 2:2 | later | 737 | None |
| b2739e33_3 | Cookie SE | fano | B | 27 | 8,8 | finish_blocked:plan_far | task@26 | 1 | - | - | 0 | 1 | 0 | 2:0 | died | 48 | gone |
| b2739e33_4 | Cookie SE | dovre | B | 55 | 15,7 | finish_done:claim_only | task@48 | 1 | 0 | 0 | 1 | 0 | 0 | 2:3 | died | 134 | gone |
| b2739e33_4 | Cookie SE | dovre | B | 92 | 23,15 | finish_done:claim_only | task@85 | 1 | 0 | 0 | 1 | 2 | 0 | 2:0 | died | 155 | unconnected |
| b2739e33_4 | Cookie SE | dovre | B | 120 | 19,29 | finish_done:claim_only | task@92 | 1 | 0 | 0 | 1 | 1 | 0 | 2:1 | end | 456 | unconnected |
| b2739e33_4 | Cookie SE | dovre | B | 130 | 17,16 | finish_blocked:plan_far | task@117 | 1 | - | - | 0 | 2 | 0 | 2:2 | died | 161 | unconnected |
| b2739e33_4 | Cookie SE | dovre | B | 169 | 15,23 | finish_done:claim_only | task@60 | 1 | 0 | 0 | 1 | 3 | 0 | 2:3 | end | 456 | None |
| b2739e33_4 | Cookie SE | dovre | B | 227 | 19,19 | finish_done:claim_only | explore@185 | 0 | 0 | 0 | 1 | 0 | 0 | 2:0 | no_match | None | None |
| b2739e33_4 | Cookie SE | dovre | B | 423 | 17,14 | finish_done:claim_only | task@376 | 1 | 0 | 0 | 1 | 0 | 0 | 2:1 | end | 456 | None |
| b2739e33_6 | Cookie SE | tjorn | B | 128 | 21,1 | finish_blocked:plan_far | task@91 | 1 | - | - | 0 | 2 | 0 | 2:2 | end | 142 | None |
| b2739e33_7 | Cookie SE | heimaey | B | 174 | 22,2 | pick_board_gone | emergency@152 | 1 | 12 | 11 | 0 | 2 | 0 | 2:3 | no_match | None | None |
| ee861731_1 | Erebus | senja | B | 231 | 15,20 | finish_blocked:plan_far | task@229 | 1 | - | - | 0 | 1 | 0 | 2:5 | died | 305 | None |
| ee861731_3 | Erebus | fano | B | 78 | 11,5 | finish_blocked:plan_far | task@40 | 1 | - | - | 0 | 2 | 0 | 2:1 | died | 126 | gone |
| ee861731_3 | Erebus | fano | B | 82 | 9,8 | finish_blocked:plan_far | task@66 | 0 | - | - | 0 | 1 | 0 | 2:2 | died | 143 | gone |
| ee861731_3 | Erebus | fano | B | 101 | 9,8 | finish_blocked:plan_far | explore@99 | 0 | - | - | 0 | 0 | 0 | 2:1 | died | 143 | gone |
| ee861731_4 | Erebus | dovre | B | 55 | 15,7 | finish_done:claim_only | task@48 | 1 | 0 | 0 | 1 | 0 | 0 | 2:3 | died | 89 | gone |
| ee861731_4 | Erebus | dovre | B | 87 | 17,16 | finish_done:claim_only | task@27 | 1 | 0 | 0 | 1 | 2 | 0 | 2:2 | died | 137 | gone |
| ee861731_4 | Erebus | dovre | B | 88 | 23,15 | finish_done:claim_only | task@70 | 1 | 0 | 0 | 1 | 2 | 0 | 2:0 | died | 167 | unconnected |
| ee861731_4 | Erebus | dovre | B | 126 | 15,23 | finish_done:claim_only | task@60 | 1 | 0 | 0 | 1 | 3 | 0 | 2:3 | died | 156 | unconnected |
| ee861731_4 | Erebus | dovre | B | 147 | 7,15 | finish_done:claim_only | task@123 | 1 | 0 | 0 | 1 | 0 | 0 | 2:2 | died | 571 | unconnected |
| ee861731_4 | Erebus | dovre | B | 163 | 19,19 | finish_done:claim_only | task@84 | 1 | 0 | 0 | 1 | 2 | 0 | 2:1 | died | 262 | None |
| ee861731_4 | Erebus | dovre | B | 171 | 19,29 | finish_blocked:plan_far | task@92 | 1 | - | - | 0 | 2 | 0 | 2:0 | died | 244 | None |
| ee861731_4 | Erebus | dovre | B | 479 | 29,25 | finish_done:claim_only | task@433 | 1 | 0 | 0 | 1 | 0 | 0 | 2:4 | end | 999 | None |
| ee861731_4 | Erebus | dovre | B | 543 | 29,5 | finish_done:claim_only | task@482 | 1 | 0 | 0 | 1 | 0 | 0 | 2:4 | end | 999 | None |
| ee861731_6 | Erebus | tjorn | B | 218 | 21,1 | finish_blocked:plan_far | ld@210 | 0 | - | - | 0 | 0 | 0 | 2:3 | died | 251 | None |
| ee861731_6 | Erebus | tjorn | B | 225 | 12,16 | finish_blocked:plan_far | explore@223 | 0 | - | - | 0 | 0 | 0 | 2:3 | died | 406 | None |
| ee861731_6 | Erebus | tjorn | B | 228 | 21,0 | finish_blocked:plan_far | explore@226 | 0 | - | - | 0 | 0 | 0 | 2:3 | died | 251 | None |
| ee861731_6 | Erebus | tjorn | B | 264 | 12,16 | finish_blocked:plan_far | guard@262 | 0 | - | - | 0 | 0 | 0 | 2:2 | died | 406 | None |
