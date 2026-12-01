# v97 짓기: 지뢰 수비 교리 — 생성기 `tools/minelist.py`와 적용(aland·senja, 다른 지도는 목록) (2026-12-01)

실험 폴더 `experiments/2026-12-01-v97-aland-senja/`. **올리지 않음**(메인 세션이 정함). 사용자 판정 2026-12-01(메인 세션 전달): "수비를 정말 지뢰를 이용해서 잘 하던가 아니면 답이 없어" — aland·senja 짓기를 지뢰 수비 교리(생성기 + 적용)로 바꿈.

## 결과 한 줄

**활성 봇 동작 변화 1개(aland 자리 A만): `land.intercept`(v91 `icpt.py`)를 aland 자리 A에 켬** — `MAPCFG["aland"]["land.intercept"] = (64, 10, 3, 6, (3, 3))`. 지뢰 변화는 **0개 들어감**: aland 머무는 칸 지뢰(A1·A3a)와 senja A 착지 지뢰(S2·S4·S5)는 모두 RUSHT·CUTT·거울에서 새로 져서 뺐다.
- aland A(충실한 인형): mer61 씨앗 1 L→W, fab69 씨앗 2 L→W, 새 씨앗 7–12 mer61 3/6 → 6/6, fab69 6/6 = 6/6. W→L 0. RUSHT·CUTT·거울 씨앗 1–3 W/L 판마다 같음, SPIKER·SENTRY 해 없음. 다른 지도(hallands A, tjorn B, senja A, aland B 대 RUSHT)는 Ti·라운드까지 같음. 예외·시간 초과 0, `upload_lint` 0, `params_lint` 0.
- 새 도구: **`tools/minelist.py`**(침입 경로 → 마감 순 지뢰 목록), **`tools/mineaudit.py`**(우리 지뢰의 칸별 킬 근거), `land.mines` 자리 옵션 `order`(기본 꺼짐 — 다른 지도 그대로).
- 감사 결과(서버 v≥55): 지뢰 한 개당 킬 aland 2.6–5.2 %, tjorn 3.9–6.0 %, gotland 1.3–2.4 %(두 자리 2,028개에 38킬), dovre 5.8–10 %, lofoten 9.8–17.7 %, andoya 16.7–26.7 %, senja 23.7–30.7 %(거의 모두 Coreflood). 낭비 칸 목록은 6절.

## 1. 서버 기록 (우리 자리 기준 us W–L, 서버 판 v60–v69, `ops/scoreboard_rows.jsonl`, 판 id 중복 제거)

| 지도 자리 | 상대별 W–L |
|---|---|
| aland A | Clankers 1–9 · Merch 0–5 · Fable 0–4 · TF 10–5 · Coreflood 3–1 · Cookie 0–1 |
| aland B | TF 17–3 · Clankers 9–5 · Pantheon 0–3 · Merch 2–2 · Cookie 0–2 · Coreflood 3–0 · Fable 0–1 · O(1) 1–0 |
| senja A | **TF 0–16** · **Coreflood 0–10** · Clankers 6–6 · Pantheon 0–1 |
| senja B | Clankers 11–11 · TF 7–9 · Coreflood 8–3 · Pantheon 0–1 |

v70·v71 판은 이 두 지도에 아직 없다(`record.txt`).

## 2. 진 판 해독 (`loss.py` → 스크래치 `loss_all.jsonl`, 176판 중 패 98판 전부; `summ.py`)

원인 분류(패 수, 코어 킬 수, 첫 침입 라운드 중앙값, 던져 들어옴, 우리 지뢰가 적 일꾼을 죽인 판, 우리 r200 모은 Ti 중앙값):

| 칸 | 패 | 코어 킬 | 첫 침입 | 던짐 | 지뢰 킬 판 | 우리 Ti r200 |
|---|---|---|---|---|---|---|
| senja A TF | 16 | 16 (r156–164, 16판 같은 판) | r17 | 16 | 0 | - |
| senja A Coreflood | 10 | 0 (Ti) | r11 | 0 | 10 (r100부터, 늦음) | 70 |
| senja A Clankers | 6 | 0 (Ti) | r20 | 0 | 0 | 60 |
| senja B TF | 9 | 9 (r138–541) | r17 | 7 | 0 | 1,440 |
| senja B Clankers | 11 | 0 | r46 | 0 | 2 | 1,760 |
| aland A Clankers | 9 | 0 | r70 | 0 | 0 | 520 |
| aland A Merch | 5 | 0 | r37 | 0 | 0 | 380 |
| aland A Fable | 4 | 2 | r29 | 0 | 1 | 500 |
| aland A TF | 5 | 1 | r198 | 0 | 4 | 1,370 |
| aland B TF | 3 | 2 (r500–532) | r46 | 0 | 0 | 390 |
| aland B Pantheon | 3 | 2 | r96 | 0 | 0 | 860 |
| aland B Clankers | 5 | 0 | r109 | 0 | 0 | 870 |

읽은 것(판 이벤트로 확인):
- **senja A 대 TF(0–16):** TF는 r12 (22,13)에 가시, r14·r17 (23,13)·(25,13)에 방벽으로 틈을 막고, r16 (21,14)에 발사대를 지어 **r17·r20에 일꾼 둘을 (18,10)에 던진다**. 그 둘이 (18,9) r26, (24,3) r46, (19,0) r58 센티넬을 짓고 코어가 r27부터 맞아 r156–164에 죽는다. 우리 지뢰는 0개(v79 `antilau.mode`가 발사대를 본 r16에 `land.mines`를 끄고, 그 전에 땅 일꾼(일꾼 1)은 틈까지 가는 중).
- **aland(두 자리):** 길목 지뢰(v61 `choke.mines`)는 r15–32에 깔리지만 **우리 일꾼이 r39–49에 그 칸에 컨베이어를 지으며 지뢰를 지운다**(6acca215_g1: (9,4) r39, (10,4) r41, (4,9) r47, (4,10) r49 지뢰 제거 → 컨베이어). 적 일꾼은 컨베이어 위를 걸어(문서: 컨베이어는 양 팀 통행) r29–70에 들어와 가시로 줄·하베스터를 끊는다. 길목 지뢰가 적을 죽인 판은 aland 패 41판 중 6판.
- **senja A 대 Coreflood:** r11에 (22,13)을 지나 r21부터 우리 코어 곁 (19,6)·(18,6)·(16,4)에 가시. 우리 틈 지뢰는 r68부터(일꾼 1이 방어 분기에 묶임).

## 3. 교리와 생성기 `tools/minelist.py`

근거: 지뢰 6 Ti(비용 배율 ×), 도착하는 적 일꾼에게 40 = 일꾼 HP(`_types.py` MINE_DAMAGE, 문서 Mine: 걸어 들어옴·던져짐·태어남 모두). 침입 일꾼 한 명이 우리 쪽에 짓는 값 57–173 Ti(`experiments/2026-12-01-v91-claim/intruders_summary.txt`). 그래서 **침입자가 짓기 전에 밟는 칸에, 그가 오기 전에** 깔린 지뢰만 값을 한다. 아무도 안 밟는 칸에 다시 까는 지뢰는 낭비다.

생성기(스크립트, 짐작 없음): 서버 판(v≥55) 리플레이를 해독해(캐시) 우리 쪽(우리 코어 중심에 더 가까운 칸)에서 짓기 행동을 한 적 일꾼 = 침입자, 그 첫 짓기까지 밟은 칸 = 접근로. 벽·광석 칸과 **우리 건물이 r400까지 그 지도·자리 판의 15% 이상에 선 칸(우리 줄·짓기 칸)은 뺀다**. 서로 다른 패배 판을 가장 많이 덮는 칸부터 탐욕 선택(같으면 첫 방문 중앙값이 이른 칸), 칸마다 마감 = 덮은 첫 방문 라운드의 20% 분위 − 1, 닿음 = 코어 스폰 고리에서 이웃 칸까지 걸음 수(정적 지도). 목록은 마감 순.

`land.mines` 자리 옵션 **`order`**(v97, `bots/v15/landmine.py`): 목록 순서대로(첫 번째 아직 내 건물이 없는 칸) 깐다. 기본(없으면) 가까운 셋 중 하나 — 다른 지도는 그대로.

생성 결과(`minelist_*.txt`, `.json`; LATE = 마감 < 닿음):

```
== aland A core (3, 3): 47 games, 29 lost, 29 lost with an intruder (70 intruders); list covers 28 lost games
   (16, 12)  games 15 intr  21 first r15   deadline r14   med r26   reach 19   LATE own 0  {'Fable Ma': 8, 'Corefloo': 1, 'Clankers': 12}
   (6, 22)   games  2 intr  14 first r19   deadline r18   med r81   reach 19   LATE own 3  {'O(1)': 1, 'Merch Tr': 6, 'Clankers': 5, 'Cookie S': 2}
   (12, 15)  games 11 intr  11 first r66   deadline r210  med r211  reach 18        own 7  {'Merch Tr': 6, 'TF': 5}
   land.mines seat entry: ((3, 3), ((16, 12), (6, 22), (12, 15)))
== aland B core (27, 27): 58 games, 18 lost, 18 lost with an intruder (41 intruders); list covers 17 lost games
   (15, 17)  games  4 intr   6 first r26   deadline r28   med r86   reach 21        own 1  {'Clankers': 1, 'Pantheon': 1, 'TF': 2, 'Cookie S': 2}
   (25, 9)   games 11 intr  15 first r19   deadline r33   med r63   reach 19        own 0  {'Merch Tr': 3, 'Clankers': 10, 'Fable Ma': 1, 'TF': 1}
   (10, 25)  games  2 intr   5 first r34   deadline r75   med r95   reach 18        own 1  {'Clankers': 1, 'Fable Ma': 1, 'TF': 1, 'Cookie S': 1, 'Pantheon': 1}
   land.mines seat entry: ((27, 27), ((15, 17), (25, 9), (10, 25)))
== senja A core (18, 3): 52 games, 45 lost, 43 lost with an intruder (120 intruders); list covers 43 lost games
   (11, 10)  games  2 intr   2 first r4    deadline r3    med r4    reach 11   LATE own 0  {'Pantheon': 2}
   (22, 10)  games 39 intr  54 first r14   deadline r13   med r32   reach 7         own 6  {'Corefloo': 20, 'TF': 20, 'Clankers': 14}
   (25, 12)  games  2 intr  31 first r28   deadline r46   med r56   reach 12        own 0  {'Corefloo': 21, 'Clankers': 10}
   land.mines seat entry: ((18, 3), ((11, 10), (22, 10), (25, 12)))
== senja B core (18, 21): 55 games, 29 lost, 21 lost with an intruder (58 intruders); list covers 17 lost games
   (22, 13)  games  3 intr   8 first r12   deadline r11   med r12   reach 9         own 4  {'Corefloo': 6, 'TF': 2}
   (21, 15)  games 14 intr  25 first r30   deadline r34   med r152  reach 8         own 1  {'TF': 15, 'Corefloo': 10}
   land.mines seat entry: ((18, 21), ((22, 13), (21, 15)))
== tjorn A core (3, 13): 46 games, 38 lost, 38 lost with an intruder (117 intruders); list covers 35 lost games
   (10, 10)  games  8 intr   9 first r6    deadline r5    med r6    reach 30   LATE own 1  {'TF': 6, 'Cookie S': 1, 'Fable Ma': 2}
   (10, 16)  games  3 intr  23 first r9    deadline r9    med r70   reach 6         own 1  {'Clankers': 10, 'Merch Tr': 8, 'Corefloo': 2, 'Pantheon': 3}
   (10, 17)  games 24 intr  41 first r11   deadline r10   med r21   reach 7         own 4  {'Clankers': 17, 'O(1)': 4, 'Corefloo': 1, 'Pantheon': 6, 'Merch Tr': 10, 'Cookie S': 2, 'TF': 1}
   land.mines seat entry: ((3, 13), ((10, 10), (10, 16), (10, 17)))
== tjorn B core (17, 13): 71 games, 59 lost, 59 lost with an intruder (143 intruders); list covers 59 lost games
   (11, 12)  games 10 intr  22 first r4    deadline r3    med r4    reach 32   LATE own 0  {'TF': 22}
   (11, 17)  games  4 intr  12 first r12   deadline r11   med r98   reach 7         own 1  {'O(1)': 4, 'Fable Ma': 2, 'TF': 1, 'Cookie S': 4, 'Pantheon': 1}
   (15, 2)   games 45 intr  81 first r40   deadline r44   med r85   reach 18        own 0  {'TF': 12, 'O(1)': 2, 'Corefloo': 1, 'Clankers': 58, 'Pantheon': 5, 'Cookie S': 3}
   land.mines seat entry: ((17, 13), ((11, 12), (11, 17), (15, 2)))
== dovre A core (2, 2): 50 games, 26 lost, 26 lost with an intruder (67 intruders); list covers 25 lost games
   (13, 15)  games  5 intr  13 first r13   deadline r12   med r49   reach 20   LATE own 2  {'Clankers': 3, 'O(1)': 2, 'Merch Tr': 8}
   (17, 9)   games 20 intr  29 first r43   deadline r44   med r124  reach 21        own 0  {'Clankers': 25, 'Fable Ma': 4}
   land.mines seat entry: ((2, 2), ((13, 15), (17, 9)))
== dovre B core (27, 27): 67 games, 46 lost, 46 lost with an intruder (144 intruders); list covers 45 lost games
   (17, 14)  games  6 intr  36 first r12   deadline r24   med r37   reach 21        own 3  {'TF': 15, 'Fable Ma': 1, 'Clankers': 13, 'Corefloo': 6, 'Pantheon': 1}
   (13, 19)  games 39 intr  54 first r13   deadline r35   med r39   reach 20        own 1  {'TF': 17, 'Clankers': 15, 'Merch Tr': 18, 'Corefloo': 1, 'Pantheon': 3}
   land.mines seat entry: ((27, 27), ((17, 14), (13, 19)))
== andoya A core (2, 5): 47 games, 35 lost, 35 lost with an intruder (70 intruders); list covers 25 lost games
   (10, 5)   games 14 intr  14 first r6    deadline r5    med r6    reach 7    LATE own 2  {'Corefloo': 10, 'Merch Tr': 4}
   (8, 2)    games  6 intr   8 first r57   deadline r57   med r78   reach 6         own 0  {'Clankers': 8}
   (9, 7)    games  2 intr   2 first r248  deadline r247  med r248  reach 5         own 1  {'TF': 2}
   (10, 9)   games  3 intr   3 first r254  deadline r253  med r261  reach 8         own 0  {'Fable Ma': 3}
   land.mines seat entry: ((2, 5), ((10, 5), (8, 2), (9, 7), (10, 9)))
== andoya B core (20, 5): 59 games, 48 lost, 48 lost with an intruder (94 intruders); list covers 46 lost games
   (14, 5)   games 30 intr  36 first r5    deadline r5    med r6    reach 6    LATE own 7  {'TF': 23, 'Merch Tr': 12, 'Cookie S': 1}
   (13, 4)   games  9 intr   9 first r6    deadline r5    med r6    reach 6    LATE own 1  {'Corefloo': 9}
   (14, 7)   games  2 intr   2 first r7    deadline r6    med r258  reach 5         own 0  {'Fable Ma': 1, 'Pantheon': 1}
   (16, 2)   games  5 intr   5 first r18   deadline r17   med r72   reach 5         own 0  {'O(1)': 1, 'Clankers': 2, 'Pantheon': 1, 'Cookie S': 1}
   land.mines seat entry: ((20, 5), ((14, 5), (13, 4), (14, 7), (16, 2)))
== gotland A core (2, 2): 48 games, 23 lost, 6 lost with an intruder (10 intruders); list covers 5 lost games
   (5, 14)   games  5 intr   5 first r62   deadline r72   med r73   reach 13        own 0  {'O(1)': 1, 'Clankers': 4}
   land.mines seat entry: ((2, 2), ((5, 14),))
== gotland B core (32, 32): 58 games, 27 lost, 9 lost with an intruder (19 intruders); list covers 9 lost games
   (31, 21)  games  7 intr   7 first r36   deadline r39   med r104  reach 12        own 5  {'O(1)': 2, 'Clankers': 3, 'Pantheon': 2}
   (22, 15)  games  2 intr   4 first r193  deadline r230  med r261  reach 27        own 0  {'Clankers': 3, 'Pantheon': 1}
   land.mines seat entry: ((32, 32), ((31, 21), (22, 15)))
== lofoten A core (1, 1): 54 games, 23 lost, 23 lost with an intruder (82 intruders); list covers 23 lost games
   (5, 13)   games 19 intr  25 first r35   deadline r34   med r48   reach 12        own 5  {'Clankers': 22, 'TF': 3}
   (8, 5)    games  4 intr  13 first r40   deadline r40   med r75   reach 7         own 3  {'Clankers': 11, 'TF': 2}
   land.mines seat entry: ((1, 1), ((5, 13), (8, 5)))
== lofoten B core (25, 25): 52 games, 27 lost, 27 lost with an intruder (67 intruders); list covers 27 lost games
   (21, 13)  games 27 intr  31 first r46   deadline r45   med r81   reach 14        own 2  {'Corefloo': 14, 'Clankers': 13, 'TF': 4}
   land.mines seat entry: ((25, 25), ((21, 13),))
```

생성기 목록은 **침입자가 밟은 칸**이지 **지뢰가 죽인 칸**이 아니다. v95 근거(`docs/build-v95-clankers-mines-2026-12-01.md`: 미리 깐 지뢰 2.0 %만 킬, Clankers는 반응형)에 따라 교리는 "경로가 판마다 고정된 칸(TF·Pantheon 대본 일꾼, 되풀이 칸)에만 미리 깐다"로 좁힌다. 생성기 칸 중 판마다 고정인 것: senja A (18,10)(TF 16/16 같은 판, r17·r20 착지), tjorn B (11,12)(TF 22명, r4 — 닿음 32라 못 맞춤), andoya B (14,5)(TF; 이미 목록에 있고 킬 93). 반응형 지뢰는 다른 에이전트 몫.

## 4. 적용과 스위치 작동 확인

| 팔 | 내용 | 결과 |
|---|---|---|
| S1 | senja 두 자리 목록 앞에 착지 칸 (18,10)/(18,15), 발사대 본 뒤 그 칸만 | 지뢰 안 깔림(자리 A 땅 일꾼 1이 r17에야 근처, 그때 antilau 센티넬을 지음). 무효 |
| S2/S3 | 땅 일꾼을 0으로 | 지뢰 안 깔림: 일꾼 0이 r7에 (15,10)까지 서쪽으로 갔다 되돌아옴(x=16 벽이 시야 밖), r24에 (22,10). 무효(이긴 판은 다른 경로의 결과 — 스위치 잘못 켜짐, 세지 않음) |
| S4 | 일꾼 0, `order` (22,10)→(18,10) | **작동**: (22,10) r10, (18,10) r15, TF 던진 일꾼이 r17 그 지뢰에 죽음(`s4chk`). 둘째(r20)는 살아 (18,9) 센티넬 r36. tf68 senja A 인형: 코어 패 r165 → r1000 Ti 패 14,300/17,750 |
| S5 | 땅 일꾼 1 그대로, `order` (22,10)→(18,10) | senja A 대 RUSHT·CUTT·거울 9/9 패 |
| A1 | aland 두 자리 머무는 칸 지뢰 (7,5)(8,5)(5,7)+대칭 + 요격 | 인형은 모두 이김, 그러나 CUTT 3/3·거울 새 패 |
| A3a / A2a | 지뢰만 / 요격만 (자리 A) | 지뢰만: CUTT 2/2·거울 2/2 패(기준 W W / W L). **요격만: 기준과 같음** |

스위치 작동(리플레이 표시 `DL land.intercept spike`): 인형 판 clk61 r73·88, clk67 r97·106, fab69 r30·32(Fable 첫 침입 r29), mer61 r41(Merch r37), tf69 0번(TF가 r198에야 들어옴 — 조건 밖).

## 5. 시험

aland A, 우리 자리 기준(us W/L). 인형 충실도(고치기 전 V75가 서버 승자를 재현): mer61 씨앗 1(L 2,140/8,310, 서버 L 2,250/14,820), fab69 씨앗 2(L 5,830/6,360), clk61은 경제만 재현(720/13,100)하고 우리 분대가 r736에 코어를 침 → 승자 재현 못 함.

| 상대 | V75 | A2a |
|---|---|---|
| 인형 clk61·clk67·fab69·mer61·tf69 aland A, 씨앗 1–2 | 8/10 | 10/10 (L→W 2: mer61 s1, fab69 s2) |
| 새 씨앗 7–12 mer61 | 3/6 (L 3판 r1000 Ti, 서버 재현) | 6/6 (13,970–14,110 / 4,750–6,420) |
| 새 씨앗 7–12 fab69 | 6/6 | 6/6 |
| RUSHT 씨앗 1–3 | 3/3 | 3/3 |
| CUTT 씨앗 1–3 | 3/3 | 3/3 |
| 거울(V75) 씨앗 1–3 | 2/3 (s2 L) | 2/3 (s2 L) |
| SPIKER·SENTRY 씨앗 1 | 2/2 | 2/2 |

다른 지도: hallands A, tjorn B, senja A, aland B 대 RUSHT 씨앗 1 — 승자·끝 라운드·Ti 같음(`gate_ident.txt`). 마지막 폴더는 브랜치 병합 뒤(파일 57개) 빌드, hash `9becfdfd1f5cf503`.
senja 팔의 관문(`gate_rcm.txt`, `gate_xs3.txt`): S4 자리 A 대 RUSHT 0/3(기준 3/3), CUTT 1/3(3/3), 거울 3/3(0/3); S5 0/9. 그래서 senja는 바꾸지 않았다.

## 6. 칸별 전/후와 K5 뒤집힐 확률

| 칸 | 서버 전 | 변화 | K5 뒤집힐 확률(서버 6판 안에 그 상대에게 1승 이상) |
|---|---|---|---|
| aland A 대 Merch | 0–5 | 요격 | 0.45 (인형 2 칸 중 충실 seed 재현 + 새 씨앗 3/3 L→W; 인형은 반응하지 않음) |
| aland A 대 Fable | 0–4 | 요격 | 0.35 (충실 seed 1개 L→W) |
| aland A 대 Clankers | 1–9 | 요격 | 0.15 (인형 승자 재현 못 함 — 해 없음만 확인) |
| aland A 대 TF | 10–5 | 요격(TF는 r198에야 들어와 거의 안 켜짐) | 0.05 |
| senja A 대 TF | 0–16 | 없음 | 0 (착지 지뢰는 작동했지만 RUSHT·CUTT 패로 뺌) |
| senja A 대 Coreflood | 0–10 | 없음 | 0 |
| aland B·senja B 전부 | 표 1 | 없음 | 0 |

## 7. 한계(숨기지 않음)

- 인형은 반응하지 않는다. A2a의 aland A 이득은 충실 seed 2개와 mer61 새 씨앗에 기댄다. Clankers 인형은 우리 분대가 코어를 쳐서 승자를 재현하지 못한다.
- 시험 팔은 병합 전 bots/v15로 지었고, 올릴 폴더는 병합 뒤(다른 에이전트의 fano·sognefjord 등 변화 포함)다. 다른 지도 같음 4판으로만 확인.
- 기계 부하(load 18–25)로 판 수를 줄였다: 관문 씨앗 1–3, SPIKER·SENTRY 씨앗 1.
- senja A 대 TF(0–16)는 그대로다. 근거 있는 다음 수: 착지 지뢰(S4)는 TF 첫 일꾼을 r17에 죽였다 — 문제는 일꾼 0을 여는 판에서 빼는 값(RUSHT·CUTT 패). TF를 r12–14에 알아보는 표시(틈 (22,13) 가시·(23,13) 방벽)로 거는 `trig`를 지으면 RUSHT·CUTT 판은 그대로일 것(추론, 미시험).
- 낭비 칸(`mineaudit.txt`, 5번 이상 깔고 킬 0): aland 길목 (4,10)(4,9)(9,4)·(22,27)(21,27)(27,22) 각 44–58개 0킬(우리 컨베이어가 덮음), gotland A·B 776·721개(경주 순서에 든 TF 봉쇄 지뢰), lofoten A (4,4)(5,4) 등 409개, senja B (22,24)(22,25) 등 356개. **자르지 않았다**(시간; 자를 때도 관문을 거친다). 반대로 킬이 많은 칸: senja 틈 (25,13) 93킬·(25,12) 99킬(Coreflood), andoya A (9,5) 190·(9,8) 172(TF), andoya B (14,5) 93(TF), lofoten B (22,19)(22,17) 40씩, dovre B (28,25) 23·(30,26) 20(TF 13·15).
- 팔 Y(tjorn·dovre·lofoten 생성기 목록)는 지었으나 시험하지 않았다(`batch2.sh`). v95 근거 뒤로 생성기 목록은 고정 경로가 아니면 미리 깔지 않는다.
- 중간에 배치 하나가 배경 시간 한계로 멈췄다(`batch.sh`: 인형·관문 RUSHT·CUTT·거울 51/72판까지). 나머지는 앞 표의 따로 돌린 판으로 채웠다.

## 8. 명령 (레포 뿌리, S = 스크래치 `.../scratchpad/v97`)

```
python3 -I experiments/2026-12-01-v97-aland-senja/loss.py all          # 해독 → S/loss_all.jsonl
python3 -I experiments/2026-12-01-v97-aland-senja/summ.py senja          # 진 판 요약
python3 -I experiments/2026-12-01-v97-aland-senja/tiles97.py aland A 4 200
python3 -I tools/minelist.py aland senja --json OUT.json                 # 교리 목록(지도 여럿 가능)
python3 -I experiments/2026-12-01-v97-aland-senja/mkpup97.py REPLAYDIR   # 인형 16개
python3 -I bots/arch/mk.py S/ar && python3 -I experiments/2026-12-01-v97-aland-senja/mk97.py S/ar/v75 S/ar X Y
bash experiments/2026-12-01-v97-aland-senja/batch.sh S 6                 # 인형·관문·새 씨앗·다른 지도
bash experiments/2026-12-01-v97-aland-senja/batch2.sh S 6                # 팔 Y(tjorn·dovre·lofoten)
python3 -I experiments/2026-12-01-v97-aland-senja/minekills.py S/p_X/rep # 지뢰 킬 세기
```
