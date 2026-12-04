# 손으로 고른 수 점검: econ / raid / builder / hop / nav (2026-12-04)

요청(메인 세션, 사용자 2026-12-04 걱정): 실패한 장면 한두 개에서 귀납으로 고른 수가 많아 과적합일 수 있다. 다른 에이전트가
defense / core / turret을 본다. 이 문서는 `bots/v16/econ.py`, `raid.py`, `builder.py`, `hop.py`, `nav.py`만 본다.
기준 커밋 `68dddde`, 고친 커밋 `872bff6`. 엔진 상수 자체(THROW 26, VIS 20, 사거리 4/5 등)는 뺐다.

분류
- **(a) 엔진 계산으로 나온다** — 식을 적는다(문서 줄은 `docs/florent-docs.md`).
- **(b) 순서만 정한다** — 값이 바뀌어도 고르는 순서만 바뀌거나, CPU·검색 한도다.
- **(c) 귀납** — 주석의 장면에서 골랐다. 식이 있으면 적었다.

## 0. 증거를 어디서 얻었나

- **서버 리플레이에는 표시(DL 줄)가 없다.** `r130top`–`r142top` 315판 전부에서 우리 stdout이 0줄이었다
  (`scratchpad/agT2/marks.py`, `marks.log`: 판마다 `n=0`). `bots/v16/log.py:1`도 "Server replays keep neither (R-REP-01/02)"라고
  적는다. 요청의 "r150 무렵에 끊긴다"는 로컬 리플레이(`decode.py` `STDOUT_CAP=200`)의 일이고, `decode.overlays()`는 끊지 않는다.
  그래서 "서버에서 켜지나"는 이 문서에서 **미확인**이다. 서버 근거는 주석이 인용한 앞선 분석(scratchpad 스크립트)뿐이다.
- 대신 로컬 12판(우리 A, seed 1, dev 지도 6개 × 상대 `opp/v75`·`opp_topraid`)의 표시를 셌다. 명령: `scratchpad/agT2/run.sh`,
  셈 `count.py`, 줄 `lines.py`. 결과 `scratchpad/agT2/base_counts.txt`. 12판 모두 예외 0, 시간 초과 0.
  - 기준 12판 표시 합(우리 쪽): ECON.pick 148, ECON.harv 70, ECON.linked 78, ECON.block 16(replan), ECON.wall 4,
    ECON.full 1(refull), ECON.relink 2(verify), ECON.drop: slow 10 / taken 12 / unreachable 11 / blocked 0 / wall 0,
    ECON.reroute 25(orphan), ECON.relinked 20, ECON.orphan_far 52, ECON.relieve 3, ECON.hint 21, FIX 70, PULSE.take 128,
    RAID.spike 36, RAID.guard 14, RAID.guard_end 0, RAID.lost 5, RAID.leave 19, RAID.clear 20, RAID.down 8, RAID.mine 27,
    RAID.far.gone 2, RECALL 7, THROWN 7, RETIRE 1, TRAPPED 0, HOP.build 2.

## 1. 표

행 106개(한 행에 같은 까닭의 수 여럿을 묶은 곳이 있다): (a) 20(그중 고친 것 1), (b) 23, (b/c 섞임) 4, (c) 59.
(a) 19개는 이미 식과 같은 값이었다. (c) 59개 가운데 근거 장면·자료가 주석에 있는 것 약 30개, 없는 것("미확인") 약 30개.
로컬 12판에서 상한·제동이 한 번도 걸리지 않은 것: replan > 5, wall > 8, refull < 6, verify < 3, RAID_GUARD_TI, PULSE_TRAPPED.
이들은 값을 바꿔도 이 표본에서는 행동이 바뀌지 않는다.

| file:line | 값 | 분류 | 까닭 / 식 | 켜지나·제 몫을 하나 (로컬 12판) | 권고 |
|---|---|---|---|---|---|
| econ.py:15 `RACE_IDLE` | 6 | c | 경주 지도(구덩이)에서 빌더 +20% 규모(1334)가 매 펄스에 4 Ti(20×0.2)씩 더 든다. 6은 b48/b160 장면 | 경주 지도 없음: 0 | 유지(미확인) |
| econ.py:16 `RACE_KEEP` | 1 | a | 빌더는 한 라운드에 build 하나(행동 대기 1, 958), destroy는 대기 없음(1040) → 한 명이 라운드마다 한 번 펄스. 버스트는 라운드마다 한 번이라 한 명이면 된다 | 0 | 유지 |
| econ.py:25 `PULSE_SHARED` | 3 | c | 일부 식: 컨베이어는 라운드에 한 묶음(1159), 매 라운드 펄스 하나가 들목을 혼자 채운다 → 같은 줄의 다른 하베스터는 줄을 선다. 3은 dev 세트 54-42→57-39 | PULSE.take 128 | 유지 |
| econ.py:26 `PULSE_TRAPPED` | 20 | c | b126 seed 1 한 장면 | TRAPPED 0 | 유지(경주 지도에서만, 미확인) |
| econ.py:27 `PULSE_BURST` | 200 | c | 버스트 시작 재고의 상한(하베스터 값 200개). 근거 장면 없음 | 경주 지도 없음 | 미확인 |
| econ.py:72 `burst_start` d | hc−10−2.5·nh | a | 라운드당 재고 변화 = −hc + 10(펄스 묶음, 1223) + 2.5(수동, 1326) + 2.5·(nh−1)(다른 Ti 하베스터). 식과 코드가 같다(확인함) | – | 유지 |
| econ.py:74 | ×0.85 | c | b48 A(522 남음) 한 장면 | – | 유지(미확인) |
| econ.py:52 | heal ≥ 3 | a | `core.py:161` heal = int(rate/4)+2 ≥ 3 ⇔ 코어가 라운드당 4 HP 이상 잃음 = 빌더 하나의 치료량(1028), 또는 코어 줄의 센티널 1개(2·1+1) | – | 유지 |
| econ.py:52 | alive < 8, ti ≥ cost+150 | c | v121 TF dovre, v133 TF tjorn 장면 | SPAWN 표시는 core.py 몫 | 유지 |
| econ.py:54 | r ≥ 80, ti ≥ cost+200+20·alive | c | 근거 장면 없음 | – | 미확인 |
| econ.py:81 | 청구 신선도 ≤ 2 | a | store는 다음 라운드에 보인다(R-STORE-03) + 1 여유 | – | 유지 |
| econ.py:105 | r−5 | a | 위협 보고 수명 4라운드(`builder.py:473` threats(r,4))보다 하나 더 옛날로 적어 report()가 다시 보내지 않게 | – | 유지 |
| econ.py:140 | bd > 16 | c | 수리 반경. 근거 장면 없음 | FIX 70 | 미확인 |
| econ.py:142 | busy_chain 중 bd > 6 | c | – | – | 미확인 |
| **econ.py:169** | **Ti < 40** | **a (고침)** | 짓기가 실패했을 때 기다릴지 금지할지. 기다릴 이유는 둘: Ti < 그 조각 값(컨베이어 3·규모, 하베스터 20·규모; 1219, 1259, 1334), 또는 그 칸에 빌더(976). 고정 40은 규모를 따르지 않는다. 출처는 뼈대 커밋 `65343da`, 장면 인용 없음 | 진단 사본(`scratchpad/agT2/v16diag`)으로 두 규칙이 갈리는 곳을 셌다: 아래 2절 | **식으로 바꿈** |
| econ.py:171 | 금지 15 | c | – | (새 표시 FIX.ban) | 미확인 |
| econ.py:177, 240 | detour_cap 10 | c | 로컬 tjorn v75 seed 1 한 장면(`builder.py:103`) | – | 유지 |
| econ.py:182 | 금지 30 / 10 | c | – | – | 미확인 |
| econ.py:205 | 가시 사거리 안 줄 칸 > 2 | c | 빌더 하나가 가시 두 방(12×2 > 20 HP, 8라운드) 사이에 살릴 수 있는 칸 수. Clankers 퍼펫 fano/dovre | – | 유지 |
| econ.py:230, 245 | s_look 12칸, 금지 20 | c | – | – | 미확인 |
| econ.py:307 | −6·rec | b | 코어 옆 > 줄 옆 순서 | – | 유지 |
| econ.py:386 | slow 60 | c | t0는 out 모드에서 컨베이어마다 다시 잰다. inari B CUTT 장면(두 빌더가 서로의 광석 위). 그 장면은 이제 427–429의 비켜서기가 따로 막는다. 식 후보: 걷기 + (hc+reserve−ti)/수입 | drop:slow 10/12판(v75 gen_mx_30x20에서 r165–199에 3번, gen_my_30x30 r780·r965) | 유지(식 후보 있음, 혼돈 때문에 안 바꿈) |
| econ.py:444 | fail > 4 | c | – | drop:unreachable 11 | 유지 |
| econ.py:473 | wall > 8 | c | 서버 v133 벽 컨베이어 31개 | ECON.wall 4, drop:wall 0 | 유지(상한에 닿은 적 없음) |
| econ.py:499 | replan > 5 | c | – | ECON.block 16, drop:blocked 0 | 유지(상한에 닿은 적 없음) |
| econ.py:502 | refull < 6 | c | inari v75 | ECON.full 1 | 유지(상한에 닿은 적 없음) |
| econ.py:514 | load ≥ 4 | a | 컨베이어 라운드당 한 묶음(1159) ÷ 하베스터 4라운드에 한 묶음(1223) = 들목 하나에 4개. `nav.py:282`(ld < 4)와 같은 수 | ECON.full 1 | 유지 |
| econ.py:522, 746 | 금지 30 | b | chain_field가 비싸서 다시 부르지 않을 기간(CPU) | orphan_far 52 | 유지 |
| econ.py:527 | verify < 3 | c | – | ECON.relink 2(상한 안 닿음) | 유지 |
| econ.py:579 | fail > 8 | c | – | – | 미확인 |
| econ.py:651 | drop 금지 80 | c | – | drop 33 | 미확인 |
| econ.py:689 | orphan 대기 10 | c | track_orphans는 5라운드마다(`builder.py:264`) → 두 번 연속 끊김. 손익 식 후보: 대기 w라운드 손실 2.5·w(1223) vs 수리로 곧 돌아올 줄에 새 사슬 3·규모·L(1259). L=5, 규모 1.5면 w ≈ 9 | reroute 25 → relinked 20 / drop 2. relinked까지 2–88라운드(중앙 ~20). 새 사슬이 끝나서인지 수리로 돌아와서인지 표시로 가릴 수 없다 | 유지(혼돈) |
| econ.py:700 | ×0.6 | c | 적 쪽 광석 거르기 | – | 미확인 |
| econ.py:724 | min(lds) > 4 | a | 4개면 정확히 참(위 식), 5개부터 넘친다. 주석 "5+"와 같다 | ECON.relieve 3 | 유지 |
| econ.py:741 | relieve 20 | b | CPU | – | 유지 |
| econ.py:771 | Ti 하베스터 0 & r < 40이면 Volt 제외 | c | heimaey A v75 한 장면 + 서버 첫 하베스터 통계(knife) | – | 유지 |
| econ.py:777 | nvolt ≥ 2 & ammo ≥ 200 | c | 로컬 186, b226 A | – | 유지 |
| econ.py:779 | vpen 40/12/−6/12/30 | b/c | 순서(Ti 먼저)지만 크기는 귀납 | – | 미확인 |
| econ.py:780 | 3·L + man | b | 컨베이어 하나 = 걷기+짓기 2라운드 + 값. 순서 | – | 유지 |
| econ.py:782 | +8 | c | – | – | 미확인 |
| econ.py:809–813 | idle 30, r ≥ 800, keep 2 | c | – | RETIRE 1 | 미확인 |
| econ.py:839 | r % 4 | b | CPU | – | 유지 |
| econ.py:867 | r < 60 | c | scratchpad agG, 로컬 12판 Ti 하베스터 54 → 44 | ECON.hint 21 | 유지 |
| econ.py:867, 890–913 | r ≥ 800, 60, 30, 60, 40 | c | dovre A v75 장면 | – | 미확인 |
| econ.py:657, 728 | chain_field cap 40 | b | 검색 한도 | – | 유지 |
| raid.py:21 `RAID_IDX` | 1 | b | 첫 빌더 | – | 유지 |
| raid.py:26 `RAID_IDX2` | 3 | b | 홀수(포위 아님) | – | 유지 |
| raid.py:27 `RAID_LATE` | 400 | c | TF 줄 가시 64개 중 30개가 r400 뒤(서버 r130c5) | – | 유지(상위 팀의 버릇) |
| raid.py:28 `RAID_HOLD` | 8 | a | ceil(20/12)=2방 × 가시 재장전 4(1119) = 8. 단 새 가시가 지어진 다음 라운드에 바로 쏘면 5라운드로 충분하다(첫 발 시각 미확인) | RAID.leave 19 | 유지 |
| raid.py:29 `RAID_WALK` | 40 | c | 로컬 n2 dovre 한 장면 | RAID.far.gone 2 | 유지 |
| raid.py:30 `RAID_LOOK` | 100 | c | – | RAID.far 387 | 미확인 |
| raid.py:31 `RAID_LIVE` | 4 | c | 가시 하나 +10% 규모(1334). TF 늦은 판 5–7개 | – | 유지(상위 팀) |
| raid.py:32 `RAID_KEEP` | 80 | c | TF 줄 가시 중앙 수명 86 | RAID.down 8 | 유지(상위 팀) |
| raid.py:33 `RAID_FORGET` | 150 | c | 같은 자료 | – | 미확인 |
| raid.py:41 `RAID_GUARD_TI` | 2 | c | 일부 식: 적 맞가시 12/4라운드 = 3 HP/라운드 → 치료로 0.75 Ti/라운드(1028). 이 식만으로는 상한이 나오지 않는다(치료가 늘 새 가시보다 싸다). 상한 2는 "그 너머면 새 자리가 더 싸다"는 판단. 서버 v139/v140 Clankers 14판 | RAID.guard 14, guard_end 0(상한에 닿지 않음). 한 가시에 치료 114 Ti(gen_mx_30x20), 106 Ti(gen_rot_12x12)까지: 상한이 가시 값×2라 규모를 따라 커진다(규모 ~3이면 ~120) | 유지(로컬에서 묶지 않음) |
| raid.py:42 `RAID_BACK` | 8 | c | – | guard 14번은 모두 이 반경 안 | 미확인 |
| raid.py:45 `SIEGE_KEEP` | 60 | c | 서버 40판: 포위 센티널 사이 간격 132/149가 ≤ 60 | – | 유지(분포에서 고름) |
| raid.py:46 `SIEGE_LOOK` | 100 | c | 로컬 dovre TOPR | – | 미확인 |
| raid.py:47 `FIRE_NEED` | 3 | a | econ.py:52와 같은 식: 코어 손실 ≥ 빌더 하나 치료량 4 HP/라운드, 또는 코어 줄 센티널 | (SIEGE.fire 표시, 12판엔 없음) | 유지 |
| raid.py:71 | 6/3/1 | b | Volt > Ti > 줄 | – | 유지 |
| raid.py:117 | 2–3 | b | 적 코어 고리(가시 금지 ≤1, 1119) | – | 유지 |
| raid.py:216 | n < 3 | b | Ti 하베스터 하나 또는 줄 조각 셋 | – | 유지 |
| raid.py:226 | 4n − d + min(c,12) − 4eb + 3 | b/c | 순서지만 계수는 귀납 | RAID.pick 361 | 미확인 |
| raid.py:248, 255 | 금지 30 / 10 | c | – | – | 미확인 |
| raid.py:264 | 코어 6 안 광석 | c | R6 사용자 착상 | RAID.r6 150 | 유지 |
| raid.py:299, 307 | 고리 3–4 / 3–5 | b | 시야로 둘러보기 | – | 유지 |
| raid.py:411 | r < 150 | c | 서버 70판 minecat | RAID.mine 27 | 유지 |
| raid.py:432 | ≤ 2 | a | 코어에 닿는 칸(≤1)이 내 4방 이웃이려면 내가 ≤2 | – | 유지 |
| raid.py:531 | ammo < 30 | a | 센티널 3발 × 10(1090, 1430) | – | 유지 |
| raid.py:531 | 센티널 ≥ 6 | c | – | – | 미확인 |
| raid.py:599, 609 | ≤ 7 | c | – | – | 미확인 |
| raid.py:646, 679 | sfail / lfail 4 | c | 로컬 aland v75 | – | 유지 |
| raid.py:664 | n ≥ 4 | b | 먼 칸 먼저 | – | 유지 |
| builder.py:34 `GOLDEN` | 2.4 | b | 빌더별 다른 방향(황금각) | – | 유지 |
| builder.py:35 `THROW_BAN` | 50 | c | Merch aland A 282번 던짐 | THROWN 7 | 유지 |
| builder.py:36 `IDLE_HOME` | 8 | c | – | – | 미확인 |
| builder.py:37 `HOME_POCKET` | 6 | c | Merch dovre A | – | 미확인 |
| builder.py:38 `STILL_MAX` / 293 | 40, > 16 | c | 서버 v130/v133 47패 놀림 14,311 빌더-라운드 | RECALL 7 | 유지 |
| builder.py:134 | stuck ≥ 2 | c | – | – | 미확인 |
| builder.py:139 | limit 80 | b | CPU | – | 유지 |
| builder.py:296, 299 | recall 40, 금지 80 | c | – | – | 미확인 |
| builder.py:409 | ≤ 3 | c | – | – | 미확인 |
| builder.py:429, 462 | 2, rad+2 | a | 가시 사거리 1(1119) + 한 걸음 | – | 유지 |
| builder.py:433 | n ≥ 2 | b | store 칸 | – | 유지 |
| builder.py:473 | 4 | b | 보고 수명(comms) | – | 유지 |
| builder.py:497, 501 | r < 600, 20 | c / b | inari B CUTT | – | 미확인 |
| builder.py:508 | 25 | c | 탐색 목표 수명 | – | 미확인 |
| builder.py:533, 544 | 2, 4.0 | b / c | 방향 가중 | – | 미확인 |
| builder.py:564–567 | 2–4 고리 | b | 수리·방어·치료가 닿는 곳 | – | 유지 |
| builder.py:604 | 2–3 | a | 소환 고리는 코어 옆(r² 2, 897) 밖 | – | 유지 |
| hop.py:34 `GAIN` | 3 | c | 호출자 누구도 `hop_lam`을 넘기지 않아(`defense.py:663-666`만 hop_ti) Ti 값이 라운드로 바뀌지 않는다. GAIN이 유일한 제동 | HOP.build 2 | 미확인 |
| hop.py:35 `WAIT_MAX` | 3 | a | 발사대는 지어진 라운드에 돌지 않고(R-LAU-06) 다음 라운드에 던진다 → 1이면 되고 2가 여유 | HOP.land 8 = throw 8 | 유지 |
| hop.py:130 `STEP_SEEN` | 9 | a | r² 20 원판의 줄 수 = 9(|dy| ≤ 4), 한 걸음마다 줄마다 한 칸 | – | 유지 |
| hop.py:320 | sight − 2.0 | a | 홉 2라운드 동안 걸으면 두 걸음 시야 | – | 유지 |
| hop.py:336 `SIGHT_SLACK` | 2 | c | – | – | 미확인 |
| hop.py:244, 313 | > 3, 2 | b | 검색 한도 | – | 유지 |
| hop.py:311, 325 | 5000 / 6500 µs | b | CPU 10 ms(874)의 절반 남짓 | – | 유지 |
| hop.py:498 | dd > 8 | b | 대체 착지 반경 | – | 유지 |
| hop.py:515 | 4턴 | c | – | – | 미확인 |
| hop.py:563 | 8라운드 | b | 캐시 | – | 유지 |
| nav.py:137 | Manhattan 2 | a | 빌더는 라운드에 한 칸 | – | 유지 |
| nav.py:232 | Chebyshev 2 | a | 가시 사거리 1(1119) + 한 걸음 | – | 유지 |
| nav.py:240 `CLEAR_COST` | 3 | c | – | – | 미확인 |
| nav.py:282 | ld < 4 | a | econ.py:514와 같은 식 | – | 유지 |
| nav.py:284 | 2·ld | c | 줄에 하베스터 하나마다 값 2 | – | 미확인 |
| nav.py:290, 356 | cap+8+9, 60 | b | 검색 한도 | – | 유지 |

## 2. 고친 것: econ.py:169 (Ti < 40 → 그 조각 값 또는 칸 위 빌더)

- 진단: 행동을 바꾸지 않는 사본(`scratchpad/agT2/v16diag`)에 두 규칙의 판정을 함께 적는 표시를 넣고 같은 12판을 돌렸다.
  짓기 실패 104번 가운데 91번은 두 규칙이 같았고(둘 다 기다림), 13번이 갈렸다. 13번 모두 **하베스터 재건, Ti 40–59, 값 48–74**에서
  옛 규칙이 15라운드 금지, 새 규칙이 기다림이었다(topraid gen_mx_30x20 10번, v75 gen_rot_12x12 2번, v75 gen_my_30x30 1번).
  반대쪽(옛 규칙은 기다리고 새 규칙은 금지)은 0번이다. 진단 사본의 12판 승패·라운드·수집량은 기준과 같았다(행동 같음 확인).
- 고친 뒤 12판(`scratchpad/agT2/fix`, `fix_counts.txt`): 예외 0, 시간 초과 0(리플레이 `tled` 0). 승자는 12판 모두 기준과 같다.
  바뀐 판은 갈린 두 판뿐이다: v75 gen_rot_12x12 코어 승리 r340 → r324(우리 수집 1,470 → 1,390), topraid gen_mx_30x20
  코어 승리 r294 → r310(우리 1,410 → 1,300, 상대 670 → 1,240). FIX 70 → 73, ECON.harv 70 → 65. 새 금지 표시 FIX.ban은 0번:
  값이 있고 칸이 비었는데 짓기가 실패한 일은 없었다. 표본이 작아 이득·손해는 말할 수 없고, 바뀐 것은 식이 예측한 곳(값 > 40인
  하베스터 재건)에서만 바뀌었다는 것까지가 확인이다.

## 3. 열린 질문

1. 서버 판에 표시가 남지 않으니, "서버에서 켜지나"는 이 표의 어떤 수에도 직접 답하지 못했다. 서버 사건(place/remove/heal)으로
   간접 지표를 만들 수 있는 것은 RAID_GUARD_TI(적 반쪽 우리 가시의 치료 Ti), slow 60(하베스터 없이 끝난 사슬) 정도다.
2. orphan 대기 10: reroute 25번 중 20번이 relinked로 끝났다. 새 사슬이 끝나서인지 수리로 줄이 돌아와서인지 가리려면
   relinked에 "사슬 몇 개를 지었나"를 적어야 한다.
3. RAID_GUARD_TI는 가시 값의 배수라 규모를 따라 커진다(로컬 한 가시에 114 Ti). 의도가 "새 가시보다 싸면"이라면 맞고,
   절대 Ti 상한을 의도했다면 아니다.
4. RAID_HOLD 8은 새 가시의 첫 발이 재장전 4를 기다린다는 가정에서 맞다. 엔진 탐침으로 확인하지 않았다.
5. hop GAIN 3: 어느 호출자도 `hop_lam`을 주지 않아 홉의 Ti 값이 시간 단위로 비교되지 않는다.
