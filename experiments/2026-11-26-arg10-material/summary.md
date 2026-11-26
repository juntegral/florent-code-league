# arg10 서버 판 재료 (1단계 기계 일, 판정 없음)

창 v26 = PKG1 (base26 + P1 `line.relay="act"` + P5 `claim.ghost="core"` + MARK), dissect 티켓 5장 x 맵 7 = 35판. 규칙: `docs/selection-argument-10.md` §14(P1), §16+§17(P5). 아래는 셈과 규칙이 정한 코드뿐이다.

## 1. 동일성 (올린 폴더 pkg1 대 서버 판)

| 판 | 상대 | 맵 | 자리 | 첫 갈림 pkg1 (재실행) | 결과·라운드 같음 | pkg1log 대 서버 / 대 pkg1 | CPU p99 / max (µs) / TLE | V3ERR |
|---|---|---|---|---|---|---|---|---|
| d70f4ec0_1 | Cookie SE | senja | A | None | yes | None / None | 696 / 1352 / 0 | 0 |
| d70f4ec0_2 | Cookie SE | oresund | A | None | yes | None / None | 104 / 736 / 0 | 0 |
| d70f4ec0_3 | Cookie SE | fano | A | None | yes | None / None | 621 / 1383 / 0 | 0 |
| d70f4ec0_4 | Cookie SE | dovre | A | None | yes | None / None | 664 / 1348 / 0 | 0 |
| d70f4ec0_5 | Cookie SE | hallands | A | None | yes | None / None | 661 / 1808 / 0 | 0 |
| d70f4ec0_6 | Cookie SE | tjorn | A | None | yes | None / None | 518 / 1194 / 0 | 0 |
| d70f4ec0_7 | Cookie SE | heimaey | A | None | yes | None / None | 670 / 3986 / 0 | 0 |
| 23d2a2cf_1 | EMPEROR Tung | senja | A | None | yes | None / None | 858 / 1082 / 0 | 0 |
| 23d2a2cf_2 | EMPEROR Tung | oresund | A | None | yes | None / None | 123 / 1032 / 0 | 0 |
| 23d2a2cf_3 | EMPEROR Tung | fano | A | None | yes | None / None | 586 / 1370 / 0 | 0 |
| 23d2a2cf_4 | EMPEROR Tung | dovre | A | None | yes | None / None | 886 / 1807 / 0 | 0 |
| 23d2a2cf_5 | EMPEROR Tung | hallands | A | None | yes | None / None | 593 / 1741 / 0 | 0 |
| 23d2a2cf_6 | EMPEROR Tung | tjorn | A | None | yes | None / None | 681 / 1257 / 0 | 0 |
| 23d2a2cf_7 | EMPEROR Tung | heimaey | A | None | yes | None / None | 713 / 1215 / 0 | 0 |
| 36de4c66_1 | Erebus | senja | A | None | yes | None / None | 692 / 1081 / 0 | 0 |
| 36de4c66_2 | Erebus | oresund | A | None | yes | None / None | 150 / 677 / 0 | 0 |
| 36de4c66_3 | Erebus | fano | A | None | yes | None / None | 474 / 902 / 0 | 0 |
| 36de4c66_4 | Erebus | dovre | A | None | yes | None / None | 682 / 1443 / 0 | 0 |
| 36de4c66_5 | Erebus | hallands | A | None | yes | None / None | 625 / 2214 / 0 | 0 |
| 36de4c66_6 | Erebus | tjorn | A | None | yes | None / None | 530 / 3715 / 0 | 0 |
| 36de4c66_7 | Erebus | heimaey | A | None | yes | None / None | 600 / 882 / 0 | 0 |
| 2350c6e1_1 | Pantheon | senja | B | None | yes | None / None | 966 / 1528 / 0 | 0 |
| 2350c6e1_2 | Pantheon | oresund | B | None | yes | None / None | 104 / 563 / 0 | 0 |
| 2350c6e1_3 | Pantheon | fano | B | None | yes | None / None | 591 / 2650 / 0 | 0 |
| 2350c6e1_4 | Pantheon | dovre | B | None | yes | None / None | 876 / 1791 / 0 | 0 |
| 2350c6e1_5 | Pantheon | hallands | B | None | yes | None / None | 836 / 1660 / 0 | 0 |
| 2350c6e1_6 | Pantheon | tjorn | B | None | yes | None / None | 679 / 1287 / 0 | 0 |
| 2350c6e1_7 | Pantheon | heimaey | B | None | yes | None / None | 738 / 1572 / 0 | 0 |
| 91bcf95a_1 | Torsko | senja | B | None | yes | None / None | 737 / 1678 / 0 | 0 |
| 91bcf95a_2 | Torsko | oresund | B | None | yes | None / None | 104 / 979 / 0 | 0 |
| 91bcf95a_3 | Torsko | fano | B | None | yes | None / None | 422 / 868 / 0 | 0 |
| 91bcf95a_4 | Torsko | dovre | B | None | yes | None / None | 775 / 1543 / 0 | 0 |
| 91bcf95a_5 | Torsko | hallands | B | None | yes | None / None | 657 / 1497 / 0 | 0 |
| 91bcf95a_6 | Torsko | tjorn | B | None | yes | None / None | 610 / 1080 / 0 | 0 |
| 91bcf95a_7 | Torsko | heimaey | B | None | yes | None / None | 938 / 1280 / 0 | 0 |

첫 갈림 null: pkg1 35/35 (재실행이 필요했던 판 0), pkg1log(서버와 pkg1 모두) 35/35. 유닛 턴 최대 µs: 3986.

## 2. P1 (§14.2)

### 2.1 켜짐, 끝 까닭, 잘못 켜짐 (서버 판 = pkg1log 기록 판)

| 판 | 상대 | 맵 | acts (pend) | fires/yields | pauses 횟수/라운드 | W 쓴 라운드(멈춤 제외) / 멈춘 | 끝 까닭 | 열린 채 | 둘째 act (소유 H) | hold 줄 / 코어 hold | deliv (참값 이어짐 아님: r에서 / r-1..r+1 모두) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| d70f4ec0_1 | Cookie SE | senja | 1 (0) | 0/0 | 1/1 | 6 / 1 | spike 1 | 0 | 0 | 0/0 | 0 (0/0) |
| d70f4ec0_2 | Cookie SE | oresund | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| d70f4ec0_3 | Cookie SE | fano | 1 (0) | 0/0 | 1/24 | 6 / 24 | h-dead 1 | 0 | 0 | 0/0 | 0 (0/0) |
| d70f4ec0_4 | Cookie SE | dovre | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| d70f4ec0_5 | Cookie SE | hallands | 1 (1) | 1/0 | 1/18 | 15 / 18 | deliv 1 | 0 | 0 | 0/0 | 1 (0/0) |
| d70f4ec0_6 | Cookie SE | tjorn | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| d70f4ec0_7 | Cookie SE | heimaey | 1 (0) | 1/1 | 0/0 | 13 / 0 | deliv 1 | 0 | 0 | 0/0 | 1 (0/0) |
| 23d2a2cf_1 | EMPEROR Tung | senja | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| 23d2a2cf_2 | EMPEROR Tung | oresund | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| 23d2a2cf_3 | EMPEROR Tung | fano | 2 (0) | 1/1 | 0/0 | 14 / 0 | deliv 1 ti 1 | 0 | 0 | 0/0 | 1 (0/0) |
| 23d2a2cf_4 | EMPEROR Tung | dovre | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| 23d2a2cf_5 | EMPEROR Tung | hallands | 1 (0) | 0/0 | 0/0 | 7 / 0 | deliv 1 | 0 | 0 | 0/0 | 1 (0/0) |
| 23d2a2cf_6 | EMPEROR Tung | tjorn | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| 23d2a2cf_7 | EMPEROR Tung | heimaey | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| 36de4c66_1 | Erebus | senja | 2 (1) | 1/0 | 0/0 | 10 / 0 | deliv 1 spike 1 | 0 | 0 | 0/0 | 1 (0/0) |
| 36de4c66_2 | Erebus | oresund | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| 36de4c66_3 | Erebus | fano | 1 (1) | 1/0 | 0/0 | 4 / 0 | h-dead 1 | 0 | 0 | 0/0 | 0 (0/0) |
| 36de4c66_4 | Erebus | dovre | 1 (0) | 0/0 | 0/0 | 7 / 0 | done 1 | 0 | 0 | 0/0 | 0 (0/0) |
| 36de4c66_5 | Erebus | hallands | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| 36de4c66_6 | Erebus | tjorn | 1 (1) | 1/0 | 0/0 | 4 / 0 | deliv 1 | 0 | 0 | 0/0 | 1 (0/0) |
| 36de4c66_7 | Erebus | heimaey | 1 (0) | 0/0 | 0/0 | 0 / 0 | - | 1 | 0 | 0/0 | 0 (0/0) |
| 2350c6e1_1 | Pantheon | senja | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| 2350c6e1_2 | Pantheon | oresund | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| 2350c6e1_3 | Pantheon | fano | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| 2350c6e1_4 | Pantheon | dovre | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| 2350c6e1_5 | Pantheon | hallands | 2 (1) | 1/0 | 0/0 | 10 / 0 | done 1 spike 1 | 0 | 0 | 0/0 | 0 (0/0) |
| 2350c6e1_6 | Pantheon | tjorn | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| 2350c6e1_7 | Pantheon | heimaey | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| 91bcf95a_1 | Torsko | senja | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| 91bcf95a_2 | Torsko | oresund | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| 91bcf95a_3 | Torsko | fano | 4 (2) | 2/0 | 1/6 | 26 / 6 | deliv 3 late 1 | 0 | 0 | 0/0 | 3 (0/0) |
| 91bcf95a_4 | Torsko | dovre | 1 (0) | 0/0 | 2/6 | 15 / 6 | occupied 1 | 0 | 0 | 0/0 | 0 (0/0) |
| 91bcf95a_5 | Torsko | hallands | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| 91bcf95a_6 | Torsko | tjorn | 0 (0) | 0/0 | 0/0 | 0 / 0 | - | 0 | 0 | 0/0 | 0 (0/0) |
| 91bcf95a_7 | Torsko | heimaey | 3 (3) | 3/0 | 6/54 | 32 / 54 | deliv 2 late 1 | 0 | 0 | 0/0 | 2 (1/1) |

합계: act가 있는 판 15/35. acts 23 (pend 10), fires 12, yields 2, 멈춤 12회 / 109라운드, W 쓴 라운드 169 (멈춘 109), 열린 채 1, 둘째 act 0, hold 줄 0, 코어 hold 0, interrupted 0, V3ERR 0, errors 0.

끝 까닭 합계: deliv 11, done 2, h-dead 2, late 2, occupied 1, spike 3, ti 1

deliv 끝 11개 중 참값 흐름 그래프에서 H가 코어에 이어지지 않은 것: 끝 라운드 r에서 1, r-1..r+1 모두에서 1.

### 2.2 상대별

| 상대 | act 판/7 | acts | fires | yields | 멈춤 횟수/라운드 | 끝 까닭 |
|---|---|---|---|---|---|---|
| Cookie SE | 4 | 4 | 2 | 1 | 3/43 | deliv 2, h-dead 1, spike 1 |
| EMPEROR Tung | 2 | 3 | 1 | 1 | 0/0 | deliv 2, ti 1 |
| Erebus | 5 | 6 | 3 | 0 | 0/0 | deliv 2, done 1, h-dead 1, spike 1 |
| Pantheon | 1 | 2 | 1 | 0 | 0/0 | done 1, spike 1 |
| Torsko | 3 | 8 | 5 | 0 | 9/66 | deliv 5, late 2, occupied 1 |

### 2.3 판마다 첫 act: 같은 판 반사실(PKG1 대 PKG1_NOP1, P1만 끈 판, 둘 다 react 인형 min(r_div)-1부터)

서버 판 시점(arm = 서버 판)과 같은 인형 시점(arm = pkg1log react 판)을 함께 적는다. 분류 열은 규칙의 코드 목록으로 붙인 표시(적중·빗나감 판정 아님).

| 판 | 상대 | 맵 | r_div(NOP1) | 반사실 | 첫 act (r0, H, W/멈춤) | 끝 | 코드 | r_c | 유지 | 반사실 r_c+4 (산 채 끊김/죽음/이어짐) | 분류 (서버 시점) | 같은 인형 시점 코드 / 분류 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| d70f4ec0_1 | Cookie SE | senja | 68 | nop1log react from 67 | r68 (14, 5) W18/1 | r75 spike note=h | spike_new | None | no | - | explained miss | spike_new / explained miss |
| d70f4ec0_3 | Cookie SE | fano | 222 | nop1log react from 221 | r222 (1, 8) W18/24 | r252 h-dead note=hgone | h_dead_truth | None | no | - | explained miss | h_dead_truth / explained miss |
| d70f4ec0_5 | Cookie SE | hallands | 217 | nop1log react from 216 | r218 (9, 5) W20/18 | r251 deliv | reconnected_stays | 250 | yes | -/-/conn | not distinguishable (cf connected) | reconnected_stays / not distinguishable (cf connected) |
| d70f4ec0_7 | Cookie SE | heimaey | 39 | nop1log react from 38 | r39 (9, 2) W16/0 | r52 deliv note=bundle | reconnected_stays | 51 | yes | cut/-/- | local hit (cf alive-cut) | reconnected_stays / local hit (cf alive-cut) |
| 23d2a2cf_3 | EMPEROR Tung | fano | 34 | nop1log react from 33 | r34 (4, 10) W11/0 | r39 deliv | reconnected_stays | 38 | yes | -/-/conn | not distinguishable (cf connected) | reconnected_stays / not distinguishable (cf connected) |
| 23d2a2cf_5 | EMPEROR Tung | hallands | 157 | nop1log react from 156 | r157 (5, 13) W15/0 | r164 deliv note=bundle | reconnected_stays | 163 | yes | cut/-/- | local hit (cf alive-cut) | reconnected_stays / local hit (cf alive-cut) |
| 36de4c66_1 | Erebus | senja | 45 | nop1log react from 44 | r45 (14, 5) W13/0 | r47 spike note=tile | spike_old_or_none | None | no | - | unexplained miss | spike_old_or_none / unexplained miss |
| 36de4c66_3 | Erebus | fano | 577 | nop1log react from 576 | r578 (7, 8) W16/0 | r582 h-dead | h_dead_truth | None | no | - | explained miss | h_dead_truth / explained miss |
| 36de4c66_4 | Erebus | dovre | 91 | nop1log react from 90 | r91 (7, 15) W13/0 | r98 done | outside_missing | None | no | - | explained miss | outside_missing / explained miss |
| 36de4c66_6 | Erebus | tjorn | 73 | nop1log react from 72 | r74 (9, 15) W12/0 | r78 deliv | reconnected_stays | 77 | yes | cut/-/- | local hit (cf alive-cut) | reconnected_stays / local hit (cf alive-cut) |
| 36de4c66_7 | Erebus | heimaey | 277 | nop1log react from 276 | r277 (0, 10) W28/0 | r280 gameover | gameover | None | no | - | explained miss | gameover / explained miss |
| 2350c6e1_5 | Pantheon | hallands | 66 | nop1log react from 65 | r67 (25, 17) W15/0 | r73 done | outside_missing | None | no | - | explained miss | outside_missing / explained miss |
| 91bcf95a_3 | Torsko | fano | 76 | nop1log react from 75 | r76 (8, 8) W13/0 | r90 late | late | None | no | - | unexplained miss | late / unexplained miss |
| 91bcf95a_4 | Torsko | dovre | 145 | nop1log react from 144 | r145 (19, 19) W17/6 | r166 occupied note=22,21 | occupied_other | None | no | - | unexplained miss | occupied_other / unexplained miss |
| 91bcf95a_7 | Torsko | heimaey | 75 | nop1log react from 74 | r76 (23, 1) W13/28 | r118 late | late | None | no | - | unexplained miss | late / unexplained miss |

첫 act 분류 합계(서버 시점): explained miss 6, local hit (cf alive-cut) 3, not distinguishable (cf connected) 2, unexplained miss 4

### 2.4 상대별 첫 act

- Cookie SE: d70f4ec0_1 explained miss [spike_new]; d70f4ec0_3 explained miss [h_dead_truth]; d70f4ec0_5 not distinguishable (cf connected) [reconnected_stays]; d70f4ec0_7 local hit (cf alive-cut) [reconnected_stays]
- EMPEROR Tung: 23d2a2cf_3 not distinguishable (cf connected) [reconnected_stays]; 23d2a2cf_5 local hit (cf alive-cut) [reconnected_stays]
- Erebus: 36de4c66_1 unexplained miss [spike_old_or_none]; 36de4c66_3 explained miss [h_dead_truth]; 36de4c66_4 explained miss [outside_missing]; 36de4c66_6 local hit (cf alive-cut) [reconnected_stays]; 36de4c66_7 explained miss [gameover]
- Pantheon: 2350c6e1_5 explained miss [outside_missing]
- Torsko: 91bcf95a_3 unexplained miss [late]; 91bcf95a_4 unexplained miss [occupied_other]; 91bcf95a_7 unexplained miss [late]

### 2.5 모든 act의 코드와 반사실 다시 잇기 (서버 시점)

| 판 | 상대 | act (u, H, r0) | 끝 | 코드 | 분류 | r_c / 늦은 r_c(<=r0+40) | 유지 | 지음 수 / 쓴 Ti / act 라운드 | 반사실이 r0..r0+40에 H를 다시 이음 | 둘째 act | 잘못 켜짐 지음 순간 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| d70f4ec0_1 | Cookie SE | u199 (14, 5) r68 | r75 spike h | spike_new | explained miss | None / None | no | 0 / 0 / 7 | None | no | 0 |
| d70f4ec0_3 | Cookie SE | u9950 (1, 8) r222 | r252 h-dead hgone | h_dead_truth | explained miss | None / None | no | 0 / 0 / 30 | None | no | 0 |
| d70f4ec0_5 | Cookie SE | u8889 (9, 5) r218 | r251 deliv | reconnected_stays | not distinguishable (cf connected) | 250 / None | yes | 3 / 33 / 33 | 252 | no | 0 |
| d70f4ec0_7 | Cookie SE | u7701 (9, 2) r39 | r52 deliv bundle | reconnected_stays | local hit (cf alive-cut) | 51 / None | yes | 5 / 31 / 13 | None | no | 0 |
| 23d2a2cf_3 | EMPEROR Tung | u8350 (4, 10) r34 | r39 deliv | reconnected_stays | not distinguishable (cf connected) | 38 / None | yes | 3 / 18 / 5 | 41 | no | 0 |
| 23d2a2cf_3 | EMPEROR Tung | u5278 (1, 8) r102 | r111 ti | reconnected_stays | cf H dead (needs reading) | 112 / None | yes | 1 / 7 / 9 | None | no | 0 |
| 23d2a2cf_5 | EMPEROR Tung | u5821 (5, 13) r157 | r164 deliv bundle | reconnected_stays | local hit (cf alive-cut) | 163 / None | yes | 1 / 8 / 7 | None | no | 0 |
| 36de4c66_1 | Erebus | u4182 (14, 5) r45 | r47 spike tile | spike_old_or_none | unexplained miss | None / None | no | 0 / 0 / 2 | None | no | 0 |
| 36de4c66_1 | Erebus | u1706 (22, 1) r49 | r57 deliv | reconnected_stays | local hit (cf alive-cut) | 56 / None | yes | 3 / 24 / 8 | None | no | 0 |
| 36de4c66_3 | Erebus | u1673 (7, 8) r578 | r582 h-dead | h_dead_truth | explained miss | None / None | no | 0 / 0 / 4 | None | no | 0 |
| 36de4c66_4 | Erebus | u9783 (7, 15) r91 | r98 done | outside_missing | explained miss | None / None | no | 2 / 14 / 7 | None | no | 0 |
| 36de4c66_6 | Erebus | u2287 (9, 15) r74 | r78 deliv | reconnected_stays | local hit (cf alive-cut) | 77 / None | yes | 2 / 12 / 4 | None | no | 0 |
| 36de4c66_7 | Erebus | u9217 (0, 10) r277 | r280 gameover | gameover | explained miss | None / None | no | 0 / 0 / 3 | None | no | 0 |
| 2350c6e1_5 | Pantheon | u1303 (25, 17) r67 | r73 done | outside_missing | explained miss | None / 96 | no | 2 / 12 / 6 | None | no | 0 |
| 2350c6e1_5 | Pantheon | u6800 (21, 25) r102 | r106 spike tile | spike_old_or_none | unexplained miss | None / None | no | 0 / 0 / 4 | None | no | 0 |
| 91bcf95a_3 | Torsko | u1967 (8, 8) r76 | r90 late | late | unexplained miss | None / 106 | no | 0 / 0 / 14 | 104 | no | 0 |
| 91bcf95a_3 | Torsko | u8376 (11, 5) r91 | r102 deliv | reconnected_stays | not distinguishable (cf connected) | 101 / None | yes | 0 / 0 / 11 | 101 | no | 0 |
| 91bcf95a_3 | Torsko | u8376 (8, 8) r103 | r107 deliv | reconnected_stays | not distinguishable (cf connected) | 106 / None | yes | 3 / 23 / 4 | 104 | no | 0 |
| 91bcf95a_3 | Torsko | u1967 (11, 5) r106 | r109 deliv | deliv_connected | explained miss | None / None | no | 0 / 0 / 3 | None | no | 0 |
| 91bcf95a_4 | Torsko | u8526 (19, 19) r145 | r166 occupied 22,21 | occupied_other | unexplained miss | None / None | no | 6 / 48 / 21 | None | no | 0 |
| 91bcf95a_7 | Torsko | u3557 (23, 1) r76 | r118 late | late | unexplained miss | None / None | no | 6 / 53 / 42 | None | no | 0 |
| 91bcf95a_7 | Torsko | u375 (22, 2) r77 | r119 deliv | deliv_misfire | unexplained miss | None / None | no | 1 / 8 / 42 | None | no | 0 |
| 91bcf95a_7 | Torsko | u3557 (22, 2) r124 | r126 deliv | reconnected_stays | local hit (cf alive-cut) | 125 / None | yes | 1 / 9 / 2 | None | no | 0 |

코드 합계(서버 시점, 모든 act): deliv_connected 1, deliv_misfire 1, gameover 1, h_dead_truth 2, late 2, occupied_other 1, outside_missing 2, reconnected_stays 10, spike_new 1, spike_old_or_none 2

국소 반사실 치우침(§14.2 6): H가 r0-1에 끊긴 act 22개 중 P1을 끈 반사실이 r0..r0+40 안에 H를 다시 이은 것 5개. 반사실이 서버 판과 같은 판(P1 끈 기록 판이 서버 판을 떠나지 않음)인 act는 위 칸이 비어 있다.
첫 act만: H가 r0-1에 끊긴 첫 act 15개 중 반사실이 r0..r0+40에 H를 다시 이은 것 3개.
같은 인형 시점(arm = react 판)과 서버 시점의 act 목록(r0, 코드, r_c, 유지)이 다른 판: 0.

짓는 순간 잘못 켜짐(모든 build 줄, 참값 r-1: H 죽음 / 칸·H 곁 산 적 가시 / 칸의 비빌더 건물): 0건. r에서만 새로 생긴 가시 0건(따로).

### 2.6 적중 후보의 비용과 상대의 답 (첫 act, 서버 시점)

| 판 | 상대 | 비용 Ti = 쓴 Ti + act 라운드 x2.5 | 배달 = 연속 이어진 라운드 x2.5 (지평) | 비용>배달 | 상대 40라운드: 같은 줄 가시 arm/cf | 다른 곳 가시 arm/cf | 적 빌더 라운드 arm/cf |
|---|---|---|---|---|---|---|---|
| d70f4ec0_1 | Cookie SE | (유지 없음: 지음 0, 쓴 Ti 0, act 라운드 7) | - | - | 1 / 1 | 1 / 1 | 17 / 19 |
| d70f4ec0_3 | Cookie SE | (유지 없음: 지음 0, 쓴 Ti 0, act 라운드 30) | - | - | 2 / 2 | 3 / 3 | 40 / 40 |
| d70f4ec0_5 | Cookie SE | 115 = 33 + 33 x2.5 | 7.5 = 3 x2.5 (지평 r252, 합 7.5) | yes | 0 / 0 | 0 / 0 | 35 / 35 |
| d70f4ec0_7 | Cookie SE | 63 = 31 + 13 x2.5 | 17.5 = 7 x2.5 (지평 r62, 합 17.5) | yes | 3 / 3 | 0 / 0 | 40 / 40 |
| 23d2a2cf_3 | EMPEROR Tung | 30 = 18 + 5 x2.5 | 10.0 = 4 x2.5 (지평 r41, 합 10.0) | yes | 1 / 0 | 1 / 2 | 22 / 22 |
| 23d2a2cf_5 | EMPEROR Tung | 25 = 8 + 7 x2.5 | 25.0 = 10 x2.5 (지평 r177, 합 25.0) | yes | 3 / 3 | 0 / 0 | 36 / 36 |
| 36de4c66_1 | Erebus | (유지 없음: 지음 0, 쓴 Ti 0, act 라운드 2) | - | - | 2 / 2 | 1 / 1 | 40 / 40 |
| 36de4c66_3 | Erebus | (유지 없음: 지음 0, 쓴 Ti 0, act 라운드 4) | - | - | 0 / 0 | 1 / 1 | 40 / 40 |
| 36de4c66_4 | Erebus | (유지 없음: 지음 2, 쓴 Ti 14, act 라운드 7) | - | - | 4 / 4 | 2 / 2 | 35 / 35 |
| 36de4c66_6 | Erebus | 22 = 12 + 4 x2.5 | 22.5 = 9 x2.5 (지평 r95, 합 22.5) | no | 3 / 0 | 0 / 2 | 35 / 35 |
| 36de4c66_7 | Erebus | (유지 없음: 지음 0, 쓴 Ti 0, act 라운드 3) | - | - | 0 / 0 | 0 / 0 | 0 / 0 |
| 2350c6e1_5 | Pantheon | (유지 없음: 지음 2, 쓴 Ti 12, act 라운드 6) | - | - | 2 / 1 | 0 / 0 | 3 / 3 |
| 91bcf95a_3 | Torsko | (유지 없음: 지음 0, 쓴 Ti 0, act 라운드 14) | - | - | 0 / 0 | 4 / 4 | 40 / 40 |
| 91bcf95a_4 | Torsko | (유지 없음: 지음 6, 쓴 Ti 48, act 라운드 21) | - | - | 3 / 3 | 1 / 1 | 15 / 15 |
| 91bcf95a_7 | Torsko | (유지 없음: 지음 6, 쓴 Ti 53, act 라운드 42) | - | - | 2 / 2 | 1 / 1 | 9 / 11 |

## 3. P5 (§16 + §17)

### 3.1 skip, 에피소드, 잘못 켜짐 (서버 판)

| 판 | 상대 | 맵 | skip 줄 (에피소드) | 첫 skip r | 마크 수 | (가) 잘못 / 미확인 | (나) | (다) |
|---|---|---|---|---|---|---|---|---|
| d70f4ec0_1 | Cookie SE | senja | 0 (0) | None | 12 | 0 / 0 | 0 | 0 |
| d70f4ec0_2 | Cookie SE | oresund | 0 (0) | None | 0 | 0 / 0 | 0 | 0 |
| d70f4ec0_3 | Cookie SE | fano | 13 (2) | 121 | 15 | 0 / 0 | 0 | 0 |
| d70f4ec0_4 | Cookie SE | dovre | 373 (15) | 243 | 49 | 0 / 0 | 0 | 0 |
| d70f4ec0_5 | Cookie SE | hallands | 32 (2) | 335 | 41 | 0 / 0 | 0 | 0 |
| d70f4ec0_6 | Cookie SE | tjorn | 12 (4) | 128 | 33 | 0 / 0 | 0 | 0 |
| d70f4ec0_7 | Cookie SE | heimaey | 1 (1) | 73 | 24 | 0 / 0 | 0 | 0 |
| 23d2a2cf_1 | EMPEROR Tung | senja | 0 (0) | None | 5 | 0 / 0 | 0 | 0 |
| 23d2a2cf_2 | EMPEROR Tung | oresund | 0 (0) | None | 0 | 0 / 0 | 0 | 0 |
| 23d2a2cf_3 | EMPEROR Tung | fano | 14 (2) | 43 | 9 | 0 / 0 | 0 | 0 |
| 23d2a2cf_4 | EMPEROR Tung | dovre | 16 (12) | 97 | 67 | 0 / 0 | 0 | 0 |
| 23d2a2cf_5 | EMPEROR Tung | hallands | 9 (5) | 160 | 38 | 0 / 0 | 0 | 0 |
| 23d2a2cf_6 | EMPEROR Tung | tjorn | 0 (0) | None | 27 | 0 / 0 | 0 | 0 |
| 23d2a2cf_7 | EMPEROR Tung | heimaey | 1 (1) | 82 | 27 | 0 / 0 | 0 | 0 |
| 36de4c66_1 | Erebus | senja | 0 (0) | None | 7 | 0 / 0 | 0 | 0 |
| 36de4c66_2 | Erebus | oresund | 0 (0) | None | 0 | 0 / 0 | 0 | 0 |
| 36de4c66_3 | Erebus | fano | 16 (13) | 100 | 31 | 0 / 0 | 0 | 0 |
| 36de4c66_4 | Erebus | dovre | 10 (7) | 103 | 79 | 0 / 0 | 0 | 0 |
| 36de4c66_5 | Erebus | hallands | 12 (3) | 95 | 58 | 0 / 0 | 0 | 0 |
| 36de4c66_6 | Erebus | tjorn | 6 (4) | 127 | 32 | 0 / 0 | 0 | 0 |
| 36de4c66_7 | Erebus | heimaey | 32 (7) | 67 | 89 | 0 / 0 | 0 | 0 |
| 2350c6e1_1 | Pantheon | senja | 0 (0) | None | 30 | 0 / 0 | 0 | 0 |
| 2350c6e1_2 | Pantheon | oresund | 0 (0) | None | 0 | 0 / 0 | 0 | 0 |
| 2350c6e1_3 | Pantheon | fano | 322 (10) | 37 | 17 | 0 / 0 | 0 | 0 |
| 2350c6e1_4 | Pantheon | dovre | 2 (2) | 511 | 56 | 0 / 0 | 0 | 0 |
| 2350c6e1_5 | Pantheon | hallands | 1 (1) | 88 | 56 | 0 / 0 | 0 | 0 |
| 2350c6e1_6 | Pantheon | tjorn | 6 (6) | 97 | 45 | 0 / 0 | 0 | 0 |
| 2350c6e1_7 | Pantheon | heimaey | 46 (7) | 100 | 74 | 0 / 0 | 0 | 0 |
| 91bcf95a_1 | Torsko | senja | 0 (0) | None | 24 | 0 / 0 | 0 | 0 |
| 91bcf95a_2 | Torsko | oresund | 0 (0) | None | 0 | 0 / 0 | 0 | 0 |
| 91bcf95a_3 | Torsko | fano | 28 (8) | 124 | 28 | 0 / 0 | 0 | 0 |
| 91bcf95a_4 | Torsko | dovre | 96 (12) | 175 | 67 | 0 / 0 | 0 | 0 |
| 91bcf95a_5 | Torsko | hallands | 25 (5) | 121 | 29 | 0 / 0 | 0 | 0 |
| 91bcf95a_6 | Torsko | tjorn | 0 (0) | None | 37 | 0 / 0 | 0 | 0 |
| 91bcf95a_7 | Torsko | heimaey | 0 (0) | None | 57 | 0 / 0 | 0 | 0 |

합계: skip 줄 1073, 에피소드 129, skip이 있는 판 22/35, 상대 5. (가) 잘못 0 (미확인 0), (나) 0, (다) 0.

| 상대 | skip 판/7 | skip 줄 | 에피소드 |
|---|---|---|---|
| Cookie SE | 5 | 431 | 24 |
| EMPEROR Tung | 4 | 40 | 20 |
| Erebus | 5 | 76 | 34 |
| Pantheon | 5 | 377 | 26 |
| Torsko | 3 | 149 | 25 |

### 3.2 판마다 첫 skip 시행: 창 [s, s+40], 같은 판 반사실(PKG1 대 PKG1_NOP5)

| 판 | 상대 | 맵 | r_div(NOP5) | s, 광석 e1, 일꾼 w1 (빈 일꾼 / 받은 쪽) | 풀린 일꾼 길: w1이 받은 다른 광석 e2 (r_g) | 팔 이어짐 | 반사실 w1 유령 묶임 | 반사실 e2 이어짐(맞바꿈) | 끝 갈래(w1) | 광석 길: 다른 일꾼 w2 (r_g) | 팔 이어짐 r_c | 반사실 e1 (산 채 끊김 r_c+4 / 창 안 이어짐) | 끝 갈래(w2) | 시행 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| d70f4ec0_3 | Cookie SE | fano | 121 | s=121 e1=(7, 7) w1=0 (others=2, to=1) | - | - | - | - | w1 no other ore | w1 (r121) | no_connection | - / None | open | no hit |
| d70f4ec0_4 | Cookie SE | dovre | 243 | s=243 e1=(13, 14) w1=4 (others=0, to=none) | (14, 15) (r243) | no_connection | yes | - | open | - | - | - | e1 to=none | no hit |
| d70f4ec0_5 | Cookie SE | hallands | 335 | s=335 e1=(9, 9) w1=1 (others=1, to=2) | - | - | - | - | w1 no other ore | w2 (r335) | no_connection | - / None | open | no hit |
| d70f4ec0_6 | Cookie SE | tjorn | 128 | s=128 e1=(0, 0) w1=1 (others=0, to=none) | - | - | - | - | w1 no other ore | - | - | - | e1 to=none | no hit |
| d70f4ec0_7 | Cookie SE | heimaey | 73 | s=73 e1=(9, 2) w1=0 (others=0, to=none) | (9, 1) (r73) | no_connection | yes | - | open | - | - | - | e1 to=none | no hit |
| 23d2a2cf_3 | EMPEROR Tung | fano | 43 | s=43 e1=(8, 1) w1=1 (others=0, to=none) | (7, 14) (r43) | no_connection | yes | - | plan_far | w2 (r47) | no_connection | - / None | open | no hit |
| 23d2a2cf_4 | EMPEROR Tung | dovre | 97 | s=97 e1=(5, 1) w1=0 (others=0, to=none) | (19, 19) (r97) | no_connection | yes | - | plan_far | w3 (r116) | no_connection | - / None | other:finish_blocked:replan_nopath | no hit |
| 23d2a2cf_5 | EMPEROR Tung | hallands | 160 | s=160 e1=(13, 15) w1=3 (others=0, to=none) | - | - | - | - | w1 no other ore | w0 (r163) | no_connection | - / None | open | no hit |
| 23d2a2cf_7 | EMPEROR Tung | heimaey | 82 | s=82 e1=(9, 2) w1=0 (others=0, to=none) | (9, 1) (r82) | conn_before | yes | already_connected_before_s | open | - | - | - | e1 to=none | no hit |
| 36de4c66_3 | Erebus | fano | 100 | s=100 e1=(6, 7) w1=0 (others=2, to=1) | - | - | - | - | w1 no other ore | w1 (r100) | no_connection | - / None | plan_far | no hit |
| 36de4c66_4 | Erebus | dovre | 103 | s=103 e1=(5, 1) w1=0 (others=1, to=1) | (7, 15) (r103) | no_connection | yes | - | plan_far | w1 (r103) | no_connection | - / None | direct | no hit |
| 36de4c66_5 | Erebus | hallands | 95 | s=95 e1=(9, 9) w1=3 (others=0, to=none) | (13, 21) (r104) | no_connection | yes | - | plan_far | w1 (r133) | no_connection | - / None | other:finish_blocked:enemy_bld | no hit |
| 36de4c66_6 | Erebus | tjorn | 127 | s=127 e1=(9, 15) w1=0 (others=2, to=2) | (12, 15) (r127) | no_connection | yes | - | other:finish_blocked:enemy_bld | w2 (r127) | no_connection | - / None | open | no hit |
| 36de4c66_7 | Erebus | heimaey | 67 | s=67 e1=(9, 2) w1=0 (others=0, to=none) | (9, 1) (r67) | no_connection | yes | - | plan_far | - | - | - | e1 to=none | no hit |
| 2350c6e1_3 | Pantheon | fano | 37 | s=37 e1=(9, 8) w1=0 (others=0, to=none) | (9, 6) (r37) | no_connection | yes | - | open | - | - | - | e1 to=none | no hit |
| 2350c6e1_4 | Pantheon | dovre | 511 | s=511 e1=(17, 16) w1=2 (others=0, to=none) | (15, 23) (r511) | no_connection | yes | - | open | - | - | - | e1 to=none | no hit |
| 2350c6e1_5 | Pantheon | hallands | 88 | s=88 e1=(25, 21) w1=0 (others=0, to=none) | (21, 25) (r88) | no_connection | yes | - | open | - | - | - | e1 to=none | no hit |
| 2350c6e1_6 | Pantheon | tjorn | 97 | s=97 e1=(12, 15) w1=0 (others=1, to=2) | (21, 1) (r128) | no_connection | yes | already_connected_before_s | open | w2 (r97) | no_connection | - / None | open | no hit |
| 2350c6e1_7 | Pantheon | heimaey | 100 | s=100 e1=(16, 17) w1=0 (others=0, to=none) | (1, 18) (r100) | no_connection | yes | - | plan_far | w3 (r140) | no_connection | - / None | open | no hit |
| 91bcf95a_3 | Torsko | fano | 124 | s=124 e1=(11, 5) w1=3 (others=1, to=2) | - | - | - | - | w1 no other ore | w2 (r124) | no_connection | - / None | direct | no hit |
| 91bcf95a_4 | Torsko | dovre | 175 | s=175 e1=(23, 15) w1=0 (others=0, to=none) | (5, 1) (r175) | no_connection | yes | - | other:finish_blocked:enemy_bld | w2 (r191) | no_connection | - / None | claim_only | no hit |
| 91bcf95a_5 | Torsko | hallands | 121 | s=121 e1=(25, 21) w1=0 (others=0, to=none) | (9, 9) (r121) | no_connection | yes | - | plan_far | - | - | - | e1 to=none | no hit |

같은 인형 시점(arm = react 판)과 서버 시점의 시행 사실(s, e1, w1, r_g, 적중, 끝 갈래, 맞바꿈)이 다른 판: 0.

시행 22판: no hit 22

### 3.3 상대별 시행 결과 (풀린 일꾼 길 적중 / 광석 길 적중 / 끝 갈래)

- Cookie SE: d70f4ec0_3 no hit [freed hit=False, ore hit=False; w1 w1 no other ore, w2 open]; d70f4ec0_4 no hit [freed hit=False, ore hit=False; w1 open, w2 e1 to=none]; d70f4ec0_5 no hit [freed hit=False, ore hit=False; w1 w1 no other ore, w2 open]; d70f4ec0_6 no hit [freed hit=False, ore hit=False; w1 w1 no other ore, w2 e1 to=none]; d70f4ec0_7 no hit [freed hit=False, ore hit=False; w1 open, w2 e1 to=none]
- EMPEROR Tung: 23d2a2cf_3 no hit [freed hit=False, ore hit=False; w1 plan_far, w2 open]; 23d2a2cf_4 no hit [freed hit=False, ore hit=False; w1 plan_far, w2 other:finish_blocked:replan_nopath]; 23d2a2cf_5 no hit [freed hit=False, ore hit=False; w1 w1 no other ore, w2 open]; 23d2a2cf_7 no hit [freed hit=False, ore hit=False; w1 open, w2 e1 to=none]
- Erebus: 36de4c66_3 no hit [freed hit=False, ore hit=False; w1 w1 no other ore, w2 plan_far]; 36de4c66_4 no hit [freed hit=False, ore hit=False; w1 plan_far, w2 direct]; 36de4c66_5 no hit [freed hit=False, ore hit=False; w1 plan_far, w2 other:finish_blocked:enemy_bld]; 36de4c66_6 no hit [freed hit=False, ore hit=False; w1 other:finish_blocked:enemy_bld, w2 open]; 36de4c66_7 no hit [freed hit=False, ore hit=False; w1 plan_far, w2 e1 to=none]
- Pantheon: 2350c6e1_3 no hit [freed hit=False, ore hit=False; w1 open, w2 e1 to=none]; 2350c6e1_4 no hit [freed hit=False, ore hit=False; w1 open, w2 e1 to=none]; 2350c6e1_5 no hit [freed hit=False, ore hit=False; w1 open, w2 e1 to=none]; 2350c6e1_6 no hit [freed hit=False, ore hit=False; w1 open, w2 open]; 2350c6e1_7 no hit [freed hit=False, ore hit=False; w1 plan_far, w2 open]
- Torsko: 91bcf95a_3 no hit [freed hit=False, ore hit=False; w1 w1 no other ore, w2 direct]; 91bcf95a_4 no hit [freed hit=False, ore hit=False; w1 other:finish_blocked:enemy_bld, w2 claim_only]; 91bcf95a_5 no hit [freed hit=False, ore hit=False; w1 plan_far, w2 e1 to=none]

### 3.4 해로움 칸 (§17.4, 서버 시점)

- d70f4ec0_3 Cookie SE: w2 닫음 False (None), 반사실이 s+190 안에 같은 H를 이음 None, 반사실 상대 행동 첫 갈림 170 -> 후보 False, 구분 안 됨 False
- d70f4ec0_5 Cookie SE: w2 닫음 False (None), 반사실이 s+190 안에 같은 H를 이음 None, 반사실 상대 행동 첫 갈림 351 -> 후보 False, 구분 안 됨 False
- 23d2a2cf_3 EMPEROR Tung: w2 닫음 False (None), 반사실이 s+190 안에 같은 H를 이음 None, 반사실 상대 행동 첫 갈림 43 -> 후보 False, 구분 안 됨 False
- 23d2a2cf_4 EMPEROR Tung: w2 닫음 False (None), 반사실이 s+190 안에 같은 H를 이음 None, 반사실 상대 행동 첫 갈림 98 -> 후보 False, 구분 안 됨 False
- 23d2a2cf_5 EMPEROR Tung: w2 닫음 False (None), 반사실이 s+190 안에 같은 H를 이음 None, 반사실 상대 행동 첫 갈림 160 -> 후보 False, 구분 안 됨 False
- 36de4c66_3 Erebus: w2 닫음 True (plan_far), 반사실이 s+190 안에 같은 H를 이음 None, 반사실 상대 행동 첫 갈림 105 -> 후보 False, 구분 안 됨 False
- 36de4c66_4 Erebus: w2 닫음 True (direct), 반사실이 s+190 안에 같은 H를 이음 None, 반사실 상대 행동 첫 갈림 132 -> 후보 False, 구분 안 됨 False
- 36de4c66_5 Erebus: w2 닫음 False (None), 반사실이 s+190 안에 같은 H를 이음 None, 반사실 상대 행동 첫 갈림 99 -> 후보 False, 구분 안 됨 False
- 36de4c66_6 Erebus: w2 닫음 False (None), 반사실이 s+190 안에 같은 H를 이음 None, 반사실 상대 행동 첫 갈림 133 -> 후보 False, 구분 안 됨 False
- 2350c6e1_6 Pantheon: w2 닫음 False (None), 반사실이 s+190 안에 같은 H를 이음 None, 반사실 상대 행동 첫 갈림 189 -> 후보 False, 구분 안 됨 False
- 2350c6e1_7 Pantheon: w2 닫음 False (None), 반사실이 s+190 안에 같은 H를 이음 None, 반사실 상대 행동 첫 갈림 142 -> 후보 False, 구분 안 됨 False
- 91bcf95a_3 Torsko: w2 닫음 True (direct), 반사실이 s+190 안에 같은 H를 이음 282, 반사실 상대 행동 첫 갈림 132 -> 후보 True, 구분 안 됨 True
- 91bcf95a_4 Torsko: w2 닫음 True (claim_only), 반사실이 s+190 안에 같은 H를 이음 None, 반사실 상대 행동 첫 갈림 217 -> 후보 False, 구분 안 됨 False

광석 길 시행 13판 중 위 줄이 있는 판 13. 해로움 후보 1, 구분 안 됨 1.

### 3.5 비용 (시행마다: 받은 일의 Ti 기준값 x 개수 / 일 라운드 x2.5 / 배달 라운드 x2.5)

- d70f4ec0_3 Cookie SE: w2->e1: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 40라운드 x2.5 = 102.5, 끝 open
- d70f4ec0_4 Cookie SE: w1->e2: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 40라운드 x2.5 = 102.5, 끝 open
- d70f4ec0_5 Cookie SE: w2->e1: 지음 3, 기준 Ti 9 (비용 배율 미적용), 일 40라운드 x2.5 = 102.5, 끝 open
- d70f4ec0_6 Cookie SE: 받은 일 없음
- d70f4ec0_7 Cookie SE: w1->e2: 지음 3, 기준 Ti 9 (비용 배율 미적용), 일 40라운드 x2.5 = 102.5, 끝 open
- 23d2a2cf_3 EMPEROR Tung: w1->e2: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 37라운드 x2.5 = 92.5, 끝 plan_far; w2->e1: 지음 1, 기준 Ti 3 (비용 배율 미적용), 일 36라운드 x2.5 = 92.5, 끝 open
- 23d2a2cf_4 EMPEROR Tung: w1->e2: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 2라운드 x2.5 = 5.0, 끝 plan_far; w2->e1: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 8라운드 x2.5 = 20.0, 끝 other:finish_blocked:replan_nopath
- 23d2a2cf_5 EMPEROR Tung: w2->e1: 지음 2, 기준 Ti 6 (비용 배율 미적용), 일 37라운드 x2.5 = 95.0, 끝 open
- 23d2a2cf_7 EMPEROR Tung: w1->e2: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 40라운드 x2.5 = 102.5, 끝 open
- 36de4c66_3 Erebus: w2->e1: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 9라운드 x2.5 = 22.5, 끝 plan_far
- 36de4c66_4 Erebus: w1->e2: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 2라운드 x2.5 = 5.0, 끝 plan_far; w2->e1: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 2라운드 x2.5 = 5.0, 끝 direct
- 36de4c66_5 Erebus: w1->e2: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 2라운드 x2.5 = 5.0, 끝 plan_far; w2->e1: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 2라운드 x2.5 = 5.0, 끝 other:finish_blocked:enemy_bld
- 36de4c66_6 Erebus: w1->e2: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 2라운드 x2.5 = 5.0, 끝 other:finish_blocked:enemy_bld; w2->e1: 지음 4, 기준 Ti 12 (비용 배율 미적용), 일 40라운드 x2.5 = 102.5, 끝 open
- 36de4c66_7 Erebus: w1->e2: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 2라운드 x2.5 = 5.0, 끝 plan_far
- 2350c6e1_3 Pantheon: w1->e2: 지음 3, 기준 Ti 9 (비용 배율 미적용), 일 40라운드 x2.5 = 102.5, 끝 open
- 2350c6e1_4 Pantheon: w1->e2: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 40라운드 x2.5 = 102.5, 끝 open
- 2350c6e1_5 Pantheon: w1->e2: 지음 7, 기준 Ti 21 (비용 배율 미적용), 일 40라운드 x2.5 = 102.5, 끝 open
- 2350c6e1_6 Pantheon: w1->e2: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 9라운드 x2.5 = 25.0, 끝 open; w2->e1: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 40라운드 x2.5 = 102.5, 끝 open
- 2350c6e1_7 Pantheon: w1->e2: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 2라운드 x2.5 = 5.0, 끝 plan_far; w2->e1: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 0라운드 x2.5 = 2.5, 끝 open
- 91bcf95a_3 Torsko: w2->e1: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 2라운드 x2.5 = 5.0, 끝 direct
- 91bcf95a_4 Torsko: w1->e2: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 8라운드 x2.5 = 20.0, 끝 other:finish_blocked:enemy_bld; w2->e1: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 2라운드 x2.5 = 5.0, 끝 claim_only
- 91bcf95a_5 Torsko: w1->e2: 지음 0, 기준 Ti 0 (비용 배율 미적용), 일 26라운드 x2.5 = 65.0, 끝 plan_far

### 3.6 상대의 답 (첫 skip 장면 40라운드, 같은 줄 = 광석 체비쇼프 1 새 가시 / 다른 곳 / 적 빌더 라운드, arm | cf)

- d70f4ec0_3 Cookie SE: e1 arm: 0/2/40 | 0/2/40
- d70f4ec0_4 Cookie SE: e1 arm: 0/0/11 | 0/0/11; e2 arm: 0/0/10 | 0/0/10
- d70f4ec0_5 Cookie SE: e1 arm: 0/0/21 | 0/0/21
- d70f4ec0_6 Cookie SE: e1 arm: 0/2/1 | 0/2/4
- d70f4ec0_7 Cookie SE: e1 arm: 2/0/40 | 2/0/40; e2 arm: 1/1/40 | 1/1/40
- 23d2a2cf_3 EMPEROR Tung: e1 arm: 1/1/5 | 1/1/5; e2 arm: 0/1/40 | 0/1/40
- 23d2a2cf_4 EMPEROR Tung: e1 arm: 0/0/40 | 0/0/40; e2 arm: 0/0/23 | 0/0/23
- 23d2a2cf_5 EMPEROR Tung: e1 arm: 0/0/4 | 0/0/4
- 23d2a2cf_7 EMPEROR Tung: e1 arm: 0/1/33 | 0/1/33; e2 arm: 0/1/30 | 0/1/30
- 36de4c66_3 Erebus: e1 arm: 0/2/40 | 0/2/40
- 36de4c66_4 Erebus: e1 arm: 0/0/16 | 0/0/16; e2 arm: 0/5/37 | 0/5/37
- 36de4c66_5 Erebus: e1 arm: 0/1/21 | 0/1/21; e2 arm: 0/0/0 | 0/0/0
- 36de4c66_6 Erebus: e1 arm: 0/0/38 | 0/0/38; e2 arm: 0/0/40 | 0/0/40
- 36de4c66_7 Erebus: e1 arm: 0/0/17 | 0/0/17; e2 arm: 0/0/16 | 0/0/16
- 2350c6e1_3 Pantheon: e1 arm: 0/3/40 | 0/3/40; e2 arm: 0/3/40 | 0/3/40
- 2350c6e1_4 Pantheon: e1 arm: 0/0/40 | 0/0/40; e2 arm: 0/0/14 | 0/0/14
- 2350c6e1_5 Pantheon: e1 arm: 0/1/26 | 0/1/26; e2 arm: 0/1/12 | 0/1/12
- 2350c6e1_6 Pantheon: e1 arm: 0/0/19 | 0/0/19; e2 arm: 0/1/25 | 0/1/25
- 2350c6e1_7 Pantheon: e1 arm: 0/3/40 | 0/3/40; e2 arm: 0/0/19 | 0/0/19
- 91bcf95a_3 Torsko: e1 arm: 0/1/31 | 0/1/32
- 91bcf95a_4 Torsko: e1 arm: 0/2/14 | 0/2/14; e2 arm: 0/0/40 | 0/0/40
- 91bcf95a_5 Torsko: e1 arm: 0/1/0 | 0/1/0; e2 arm: 0/0/30 | 0/0/30

## 4. 지렛대 (서술만, 결정에 쓰지 않음)

같은 상대·맵·자리의 v20 holdn 창 판과 짝. 이어진 Ti 하베스터(connected_ti), r100 / r150.

| 상대 | 맵 | 자리 v26/v20 | v26 r100 | v20 r100 | v26 r150 | v20 r150 |
|---|---|---|---|---|---|---|
| Cookie SE | senja | A/B (자리 다름) | 0 | 0 | 0 | 2 |
| Cookie SE | oresund | A/B (자리 다름) | 8 | 8 | 8 | 8 |
| Cookie SE | fano | A/B (자리 다름) | 2 | 1 | 2 | 1 |
| Cookie SE | dovre | A/B (자리 다름) | 4 | 3 | 3 | 2 |
| Cookie SE | hallands | A/B (자리 다름) | 4 | 4 | 5 | 4 |
| Cookie SE | tjorn | A/B (자리 다름) | 0 | 2 | 0 | - |
| Cookie SE | heimaey | A/B (자리 다름) | 1 | 1 | 1 | 3 |
| EMPEROR Tung | senja | A/B (자리 다름) | - | 0 | - | - |
| EMPEROR Tung | oresund | A/B (자리 다름) | 8 | 8 | 8 | 8 |
| EMPEROR Tung | fano | A/B (자리 다름) | 0 | 0 | 0 | 0 |
| EMPEROR Tung | dovre | A/B (자리 다름) | 0 | 0 | 0 | 0 |
| EMPEROR Tung | hallands | A/B (자리 다름) | 4 | 0 | 1 | 0 |
| EMPEROR Tung | tjorn | A/B (자리 다름) | 4 | 1 | 4 | 1 |
| EMPEROR Tung | heimaey | A/B (자리 다름) | 1 | 0 | 1 | 0 |
| Erebus | senja | A/B (자리 다름) | 1 | 0 | 0 | 0 |
| Erebus | oresund | A/B (자리 다름) | 8 | 8 | 8 | 8 |
| Erebus | fano | A/B (자리 다름) | 0 | 0 | 0 | 0 |
| Erebus | dovre | A/B (자리 다름) | 0 | 0 | 0 | 0 |
| Erebus | hallands | A/B (자리 다름) | 0 | 0 | 0 | 0 |
| Erebus | tjorn | A/B (자리 다름) | 0 | 1 | 0 | 0 |
| Erebus | heimaey | A/B (자리 다름) | 0 | 0 | 0 | 0 |
| Pantheon | senja | B/B | 0 | 0 | - | 0 |
| Pantheon | oresund | B/B | 8 | 8 | 8 | 8 |
| Pantheon | fano | B/B | 0 | 0 | 0 | 0 |
| Pantheon | dovre | B/B | 2 | 2 | 2 | 2 |
| Pantheon | hallands | B/B | 0 | 0 | 0 | 0 |
| Pantheon | tjorn | B/B | 0 | 0 | 0 | 0 |
| Pantheon | heimaey | B/B | 0 | 0 | 0 | 0 |
| Torsko | senja | B/A (자리 다름) | 7 | 6 | - | - |
| Torsko | oresund | B/A (자리 다름) | 8 | 8 | 8 | 8 |
| Torsko | fano | B/A (자리 다름) | 0 | 0 | 0 | - |
| Torsko | dovre | B/A (자리 다름) | 3 | 2 | 1 | 2 |
| Torsko | hallands | B/A (자리 다름) | 1 | 5 | 0 | 3 |
| Torsko | tjorn | B/A (자리 다름) | 2 | 2 | 3 | 2 |
| Torsko | heimaey | B/A (자리 다름) | 3 | 3 | 3 | 7 |
