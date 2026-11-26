$ python3 -I experiments/2026-11-26-build-pkg1b/count.py > count.md

## per game

| game | opp | map | seat | r_div | first commit line (record run) | r_div >= first | acts (pend) | fires/yields | pauses spells/rounds | ends | open | second | hold | deliv (misfire at r / at r±1) | V3ERR/errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1304b08d_1 | Pantheon | senja | B | None | - | - | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| 1304b08d_2 | Pantheon | oresund | B | None | - | - | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| 1304b08d_3 | Pantheon | fano | B | 91 | start r91 end r92 ghost_skip r220 | yes | 1 (0) | 0/0 | 0/0 | h-dead 1 | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| 1304b08d_4 | Pantheon | dovre | B | 160 | ghost_skip r160 | yes | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| 1304b08d_5 | Pantheon | hallands | B | 66 | fire r66 start r67 end r73 ghost_skip r88 | yes | 2 (1) | 1/0 | 0/0 | done 1 occupied 1 | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| 1304b08d_6 | Pantheon | tjorn | B | None | - | - | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| 1304b08d_7 | Pantheon | heimaey | B | 103 | ghost_skip r103 | yes | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| 539a6e1a_1 | EMPEROR Tung | senja | B | 42 | fire r42 start r43 end r47 | yes | 2 (1) | 1/0 | 0/0 | deliv 2 | 0 | 0 | 0/0 | 2 (0/0) | 0/0 |
| 539a6e1a_2 | EMPEROR Tung | oresund | B | None | - | - | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| 539a6e1a_3 | EMPEROR Tung | fano | B | 31 | start r31 pause r33 resume r45 end r59 fire r78 yield r79 ghost_skip r85 | yes | 4 (2) | 3/1 | 1/8 | deliv 1 late 1 spike 2 | 0 | 0 | 0/0 | 1 (0/0) | 0/0 |
| 539a6e1a_4 | EMPEROR Tung | dovre | B | 88 | start r88 pause r89 resume r121 end r126 | yes | 1 (0) | 0/0 | 1/32 | deliv 1 | 0 | 0 | 0/0 | 1 (0/0) | 0/0 |
| 539a6e1a_5 | EMPEROR Tung | hallands | B | None | - | - | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| 539a6e1a_6 | EMPEROR Tung | tjorn | B | None | - | - | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| 539a6e1a_7 | EMPEROR Tung | heimaey | B | None | - | - | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| a5638776_1 | Torsko | senja | A | None | - | - | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| a5638776_2 | Torsko | oresund | A | None | - | - | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| a5638776_3 | Torsko | fano | A | 55 | ghost_skip r55 | yes | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| a5638776_4 | Torsko | dovre | A | 165 | fire r165 start r166 pause r170 resume r198 end r210 ghost_skip r280 | yes | 1 (1) | 1/0 | 1/28 | late 1 | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| a5638776_5 | Torsko | hallands | A | 127 | ghost_skip r127 | yes | 1 (0) | 0/0 | 0/0 | done 1 | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| a5638776_6 | Torsko | tjorn | A | 188 | ghost_skip r188 | yes | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| a5638776_7 | Torsko | heimaey | A | 77 | start r77 ghost_skip r79 end r82 | yes | 1 (0) | 0/0 | 0/0 | deliv 1 | 0 | 0 | 0/0 | 1 (0/0) | 0/0 |
| b2739e33_1 | Cookie SE | senja | B | 37 | start r37 fire r37 yield r38 ghost_skip r43 end r46 | yes | 3 (0) | 1/1 | 0/0 | deliv 2 occupied 1 | 0 | 0 | 0/0 | 2 (0/0) | 0/0 |
| b2739e33_2 | Cookie SE | oresund | B | None | - | - | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| b2739e33_3 | Cookie SE | fano | B | 27 | start r27 fire r27 pause r29 end r30 ghost_skip r43 | yes | 4 (1) | 1/0 | 1/1 | deliv 1 done 1 h-dead 1 occupied 1 | 0 | 0 | 0/0 | 1 (0/0) | 0/0 |
| b2739e33_4 | Cookie SE | dovre | B | 160 | ghost_skip r160 | yes | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| b2739e33_5 | Cookie SE | hallands | B | None | - | - | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| b2739e33_6 | Cookie SE | tjorn | B | None | - | - | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| b2739e33_7 | Cookie SE | heimaey | B | 366 | ghost_skip r366 | yes | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| ee861731_1 | Erebus | senja | B | 261 | ghost_skip r261 | yes | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| ee861731_2 | Erebus | oresund | B | None | - | - | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| ee861731_3 | Erebus | fano | B | 110 | ghost_skip r110 | yes | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| ee861731_4 | Erebus | dovre | B | 101 | ghost_skip r101 | yes | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| ee861731_5 | Erebus | hallands | B | None | - | - | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| ee861731_6 | Erebus | tjorn | B | 86 | ghost_skip r86 | yes | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |
| ee861731_7 | Erebus | heimaey | B | None | - | - | 0 (0) | 0/0 | 0/0 | - | 0 | 0 | 0/0 | 0 (0/0) | 0/0 |

## totals

games 35, games with an act 10, opponents with an act 4 (Cookie SE 7, EMPEROR Tung 7, Pantheon 3, Torsko 3)
r_div earlier than the first commit line: 0
starts         20
pend           6
fires          8
yields         2
spells         4
prounds        69
open           0
second         0
held           0
core_hold      0
interrupted    0
deliv          8
deliv_mis      0
deliv_mis_any  0
v3err          0
errors         0
ends by why: deliv 8, done 3, h-dead 2, late 2, occupied 3, spike 2

## deliv ends (truth: H in the flow-graph reach at turn r-1, r, r+1)

- 539a6e1a_1 EMPEROR Tung senja r47 1 u37009095 H 22,24 note=- used=4 paused=0: 1 1 1
- 539a6e1a_1 EMPEROR Tung senja r56 2 u59347008 H 14,20 note=bundle used=7 paused=0: 1 1 1
- 539a6e1a_3 EMPEROR Tung fano r65 3 u455760432 H 7,14 note=- used=6 paused=0: 1 1 1
- 539a6e1a_4 EMPEROR Tung dovre r126 2 u427004793 H 23,15 note=- used=6 paused=32: 1 1 1
- a5638776_7 Torsko heimaey r82 4 u729434066 H 9,2 note=- used=5 paused=0: 1 1 1
- b2739e33_1 Cookie SE senja r66 0 u550385722 H 22,24 note=- used=9 paused=0: 1 1 1
- b2739e33_1 Cookie SE senja r68 0 u550385722 H 23,24 note=bundle used=2 paused=0: 1 1 1
- b2739e33_3 Cookie SE fano r43 2 u918985634 H 11,5 note=- used=6 paused=0: 1 1 1
