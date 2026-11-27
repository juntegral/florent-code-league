$ python3 -I experiments/2026-11-27-arg11-material/ident27.py > experiments/2026-11-27-arg11-material/ident27.md

games 35
pkg2 first divergence null: 35 ; reruns needed: 0
pkg2 result same & rounds same: 35
pkg2log vs server null: 35 ; pkg2log vs pkg2 null: 35 ; result_same: 35
tle sum (our units, pkg2 run): 0 ; v3err sum: 0
unit-turn exec us: per-game p99 median 573, max over games of p99 858, max single turn 3728 (local machine, two to four games at once)

| game | opponent | map | seat | rounds server / local | result | first divergence (pkg2 / pkg2log vs server / pkg2log vs pkg2) | p99 us | max us | tle |
|---|---|---|---|---|---|---|---|---|---|
| 2e944f24_1 | Erebus | senja | A | [802, 802] | [{'winner': 'B', 'win_condition': 'core_destroyed', 'turns': 802}, {'winner': 'B', 'win_condition': 'core_destroyed', 'turns': 802}] | None / None / None | 823 | 1529 | 0 |
| 2e944f24_2 | Erebus | oresund | A | [1000, 1000] | [{'winner': 'B', 'win_condition': 'titanium_collected', 'turns': 1000}, {'winner': 'B', 'win_condition': 'titanium_collected', 'turns': 1000}] | None / None / None | 119 | 528 | 0 |
| 2e944f24_3 | Erebus | fano | A | [310, 310] | [{'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 310}, {'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 310}] | None / None / None | 459 | 1486 | 0 |
| 2e944f24_4 | Erebus | dovre | A | [1000, 1000] | [{'winner': 'B', 'win_condition': 'titanium_collected', 'turns': 1000}, {'winner': 'B', 'win_condition': 'titanium_collected', 'turns': 1000}] | None / None / None | 632 | 1787 | 0 |
| 2e944f24_5 | Erebus | hallands | A | [1000, 1000] | [{'winner': 'B', 'win_condition': 'titanium_collected', 'turns': 1000}, {'winner': 'B', 'win_condition': 'titanium_collected', 'turns': 1000}] | None / None / None | 573 | 1329 | 0 |
| 2e944f24_6 | Erebus | tjorn | A | [652, 652] | [{'winner': 'B', 'win_condition': 'core_destroyed', 'turns': 652}, {'winner': 'B', 'win_condition': 'core_destroyed', 'turns': 652}] | None / None / None | 439 | 769 | 0 |
| 2e944f24_7 | Erebus | heimaey | A | [410, 410] | [{'winner': 'B', 'win_condition': 'core_destroyed', 'turns': 410}, {'winner': 'B', 'win_condition': 'core_destroyed', 'turns': 410}] | None / None / None | 666 | 1072 | 0 |
| 6fb6ec3e_1 | Cookie SE | senja | A | [229, 229] | [{'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 229}, {'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 229}] | None / None / None | 835 | 1520 | 0 |
| 6fb6ec3e_2 | Cookie SE | oresund | A | [1000, 1000] | [{'winner': 'A', 'win_condition': 'titanium_collected', 'turns': 1000}, {'winner': 'A', 'win_condition': 'titanium_collected', 'turns': 1000}] | None / None / None | 103 | 439 | 0 |
| 6fb6ec3e_3 | Cookie SE | fano | A | [1000, 1000] | [{'winner': 'B', 'win_condition': 'titanium_collected', 'turns': 1000}, {'winner': 'B', 'win_condition': 'titanium_collected', 'turns': 1000}] | None / None / None | 757 | 1299 | 0 |
| 6fb6ec3e_4 | Cookie SE | dovre | A | [330, 330] | [{'winner': 'B', 'win_condition': 'core_destroyed', 'turns': 330}, {'winner': 'B', 'win_condition': 'core_destroyed', 'turns': 330}] | None / None / None | 858 | 1064 | 0 |
| 6fb6ec3e_5 | Cookie SE | hallands | A | [413, 413] | [{'winner': 'B', 'win_condition': 'core_destroyed', 'turns': 413}, {'winner': 'B', 'win_condition': 'core_destroyed', 'turns': 413}] | None / None / None | 847 | 1333 | 0 |
| 6fb6ec3e_6 | Cookie SE | tjorn | A | [460, 460] | [{'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 460}, {'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 460}] | None / None / None | 538 | 959 | 0 |
| 6fb6ec3e_7 | Cookie SE | heimaey | A | [306, 306] | [{'winner': 'B', 'win_condition': 'core_destroyed', 'turns': 306}, {'winner': 'B', 'win_condition': 'core_destroyed', 'turns': 306}] | None / None / None | 686 | 950 | 0 |
| 9b01ccd6_1 | Pantheon | senja | B | [170, 170] | [{'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 170}, {'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 170}] | None / None / None | 777 | 963 | 0 |
| 9b01ccd6_2 | Pantheon | oresund | B | [1000, 1000] | [{'winner': 'B', 'win_condition': 'titanium_collected', 'turns': 1000}, {'winner': 'B', 'win_condition': 'titanium_collected', 'turns': 1000}] | None / None / None | 99 | 641 | 0 |
| 9b01ccd6_3 | Pantheon | fano | B | [241, 241] | [{'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 241}, {'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 241}] | None / None / None | 550 | 745 | 0 |
| 9b01ccd6_4 | Pantheon | dovre | B | [1000, 1000] | [{'winner': 'A', 'win_condition': 'titanium_collected', 'turns': 1000}, {'winner': 'A', 'win_condition': 'titanium_collected', 'turns': 1000}] | None / None / None | 525 | 1531 | 0 |
| 9b01ccd6_5 | Pantheon | hallands | B | [1000, 1000] | [{'winner': 'A', 'win_condition': 'titanium_collected', 'turns': 1000}, {'winner': 'A', 'win_condition': 'titanium_collected', 'turns': 1000}] | None / None / None | 651 | 1756 | 0 |
| 9b01ccd6_6 | Pantheon | tjorn | B | [945, 945] | [{'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 945}, {'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 945}] | None / None / None | 494 | 3288 | 0 |
| 9b01ccd6_7 | Pantheon | heimaey | B | [297, 297] | [{'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 297}, {'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 297}] | None / None / None | 584 | 942 | 0 |
| d330ff23_1 | EMPEROR Tung | senja | B | [101, 101] | [{'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 101}, {'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 101}] | None / None / None | 598 | 1102 | 0 |
| d330ff23_2 | EMPEROR Tung | oresund | B | [1000, 1000] | [{'winner': 'A', 'win_condition': 'titanium_collected', 'turns': 1000}, {'winner': 'A', 'win_condition': 'titanium_collected', 'turns': 1000}] | None / None / None | 78 | 973 | 0 |
| d330ff23_3 | EMPEROR Tung | fano | B | [191, 191] | [{'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 191}, {'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 191}] | None / None / None | 539 | 958 | 0 |
| d330ff23_4 | EMPEROR Tung | dovre | B | [311, 311] | [{'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 311}, {'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 311}] | None / None / None | 804 | 1771 | 0 |
| d330ff23_5 | EMPEROR Tung | hallands | B | [1000, 1000] | [{'winner': 'A', 'win_condition': 'titanium_collected', 'turns': 1000}, {'winner': 'A', 'win_condition': 'titanium_collected', 'turns': 1000}] | None / None / None | 555 | 1872 | 0 |
| d330ff23_6 | EMPEROR Tung | tjorn | B | [164, 164] | [{'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 164}, {'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 164}] | None / None / None | 606 | 1084 | 0 |
| d330ff23_7 | EMPEROR Tung | heimaey | B | [168, 168] | [{'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 168}, {'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 168}] | None / None / None | 686 | 1386 | 0 |
| e54891ce_1 | Torsko | senja | A | [165, 165] | [{'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 165}, {'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 165}] | None / None / None | 556 | 963 | 0 |
| e54891ce_2 | Torsko | oresund | A | [1000, 1000] | [{'winner': 'A', 'win_condition': 'titanium_collected', 'turns': 1000}, {'winner': 'A', 'win_condition': 'titanium_collected', 'turns': 1000}] | None / None / None | 136 | 467 | 0 |
| e54891ce_3 | Torsko | fano | A | [1000, 1000] | [{'winner': 'B', 'win_condition': 'titanium_collected', 'turns': 1000}, {'winner': 'B', 'win_condition': 'titanium_collected', 'turns': 1000}] | None / None / None | 403 | 925 | 0 |
| e54891ce_4 | Torsko | dovre | A | [178, 178] | [{'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 178}, {'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 178}] | None / None / None | 559 | 1179 | 0 |
| e54891ce_5 | Torsko | hallands | A | [1000, 1000] | [{'winner': 'B', 'win_condition': 'titanium_collected', 'turns': 1000}, {'winner': 'B', 'win_condition': 'titanium_collected', 'turns': 1000}] | None / None / None | 800 | 3728 | 0 |
| e54891ce_6 | Torsko | tjorn | A | [1000, 1000] | [{'winner': 'B', 'win_condition': 'titanium_collected', 'turns': 1000}, {'winner': 'B', 'win_condition': 'titanium_collected', 'turns': 1000}] | None / None / None | 509 | 1575 | 0 |
| e54891ce_7 | Torsko | heimaey | A | [145, 145] | [{'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 145}, {'winner': 'A', 'win_condition': 'core_destroyed', 'turns': 145}] | None / None / None | 707 | 939 | 0 |
