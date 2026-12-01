# v94 짓기: 코어 모서리 가시 고리(land.ring) + 요격 넓히기 (2026-12-01)

실험 폴더 `experiments/2026-12-01-v94-ring/`. 올리지 않음(메인 세션이 정함). 큐 0(요격 넓히기)과 판테온 권고 R1–R8(`docs/pantheon-center-2026-12-01.md`). 대상: heimaey, hallands, samso, sognefjord(fano·andoya 제외).

## 결과 한 줄

**동작 변화 1개(heimaey 자리 A만): `land.ring`(새 모듈 `ring.py`) — 빌더 0이 r2부터 내 코어의 대각 모서리 네 칸 (5,4)(2,7)(5,7)(2,4)에 가시, 그다음 (7,6)에 지뢰, 사라지면 다시 놓는다.** `MAPCFG["heimaey"]["land.ring"] = (1000, ((3, 5), ((5,4),(2,7),(5,7),(2,4),(7,6,"m"))))`. 표시 `DL land.ring spike / mine / rest / gate`.
짝 씨앗, 자리 A: **충실한 판테온 인형 pan67_heimaey_A(v75가 서버 r129 코어 패를 r144–160으로 재현) 0/6 → 6/6**, 새 씨앗 7–12에서 **0/6 → 6/6**. V75 거울 3/3 → 3/3, RUSHT 2/2 → 2/2, CUTT 2/2 → 2/2, clankers_heimaey_A 3/3 → 3/3, o1_heimaey_A 2/2 → 2/2(새 패 0). 다른 지도·자리는 MAPCFG 키가 없어 바뀌지 않는다(스위치 끈 코드 = 옛 코드: fano RUSHT·heimaey 거울 2판 승자·라운드·Ti 같음).
**hallands·samso·sognefjord(·heimaey B)는 바꾸지 않았다**: 충실한 인형에서 이득을 보이지 못했거나(heimaey B), 서버 패를 재현하는 판테온·TF 인형이 없었다(아래 1절). sognefjord 착지 지뢰 복원은 3절.

## 1. 인형과 충실도 (`mkpup94.py`, 서버 패 v67–v71, 지금 코드 v75로 씨앗 1–3(–6))

| 인형 (서버 판) | 서버 | v75 지금 | 충실도 |
|---|---|---|---|
| pan67_heimaey_A (41e8bead g7) | L 코어 r129 | L 코어 r144–160 ×6, 씨앗 7–12도 L ×6 (r144–388) | **close** |
| pan68_heimaey_B (0acd7344 g7) | L 코어 r257 | L ×6 (코어 r375–379 ×3, Ti ×3) | 승자만 |
| pan69_heimaey_B (6f255f50 g3) | L 코어 r357 | W ×3 | 재현 못 함 |
| pan68 / pan69_hallands_B | L 코어 r309 / r377 | W ×3 / W ×3 | 재현 못 함 |
| pan67_hallands_A | L Ti | W ×3 | 재현 못 함 |
| tf67_hallands_B (a5a70b08 g6) | L 코어 r264 | L Ti ×5 | 승자만 |
| tf70_hallands_B (3da65e98 g7) | L 코어 r502 | L Ti ×2, W ×1 | 승자만(2/3) |
| tf68_samso_A (69a51c58 g2, 서버 v66–v68 r130 14판) | L 코어 r130 | **W** 코어 r149–153 ×3 | 재현 못 함 |
| pan69 / tf68 / tf70 / tf70f / tf71 _sognefjord_B | L 코어 r340 / r995 / r158 / r643 / r529 | W ×3 각각 | 재현 못 함 |
| tf69_sognefjord_A (ad1e1519 g1) | L 코어 r517 | W ×3 | 재현 못 함 |
| clk67_sognefjord_A / fab69_sognefjord_A | L Ti | L 2/3 / L 2/3 | 승자만 |
| clk69 / clk71 _sognefjord_B | L Ti | L ×3 / L 1/3 | 승자만 |
| clk68_hallands_A, clk69_hallands_B | L Ti | L ×3, L ×3 | 승자만 |
| clk69_samso_A, clk68_samso_B, clk69_heimaey_B | L Ti | W ×3 각각 | 재현 못 함 |

- samso A 대 TF는 서버에서 14판이 r130 코어 패로 같지만, 인형에서는 우리가 r149–153에 TF 코어를 깬다. 인형은 대본이라 반응하지 않는다. samso에서 이득을 보일 판이 없다 → 바꾸지 않음.
- 실패한 명령 0. 인형 오류 0, Traceback 0.

## 2. 팔과 판 (짝 씨앗, us W/L, `summ94.py`)

팔(`mk94.py`): R = 고리(두 자리 목록; 자리마다 따로 읽음), I = `land.intercept` (50, 10, 3, 6) 두 자리, RI = R + I. 고리 목록: heimaey A (5,4)(2,7)(5,7)(2,4)+지뢰(7,6), B (20,12)(23,12)(20,15)(23,15)+지뢰(18,13)(20,11), hallands A (3,3)(3,0)(0,3), B (27,27)(30,27)(27,30)+지뢰(24,25), samso·sognefjord 모서리 넷. 모든 칸이 바닥 칸이고 코어에 맞닿지 않는다(`showcore.py`). 기존 MAPCFG(heimaey A v77 TF 길 지뢰 빌더 1, hallands B v88 지뢰 등)는 그대로 둔 위에 더했다.

| 칸 / 상대 (씨앗) | v75 | R | I | RI |
|---|---|---|---|---|
| **pan67_heimaey_A** (1–6) — close | 0/6 (L r144–195) | **6/6** (L→W 6) | 5/6 | 0/6 (Ti 패 r1000 ×6) |
| pan67_heimaey_A 새 씨앗 7–12 | 0/6 | **6/6** (r371–621 코어 승) | – | – |
| V75 거울 heimaey A (1–3) | 3/3 | 3/3 | | |
| RUSHT / CUTT heimaey A (1–2) | 2/2 · 2/2 | 2/2 · 2/2 | | |
| clankers_heimaey_A (gauntlet, 1–3) | 3/3 (r157) | 3/3 (r260–281) | | |
| o1_heimaey_A (1–2) | 2/2 | 2/2 | | |
| pan68_heimaey_B (1–6) — 승자만 | 0/6 | 0/6 | 1/6 | 1/6 |
| tf67_hallands_B (1) | L | W (r853) | – | – |

- **RI가 0/6인 이유(추론)**: 두 스위치가 함께 켜지면 r8–9부터 요격 가시 5개 + 고리 5개로 초반 재고가 바닥나고, 판테온 인형을 깨지 못한 채 Ti로 진다(r1000 Ti 3.7–5.6k 대 R의 코어 승). 그래서 heimaey A는 R만.
- heimaey B는 어느 팔도 1/6을 넘지 못했다 → 넣지 않음.
- hallands B 고리 R: tf67_hallands_B 0/6 → 6/6(r853 코어 승), tf70_hallands_B 1/3 → 3/3, clk69_hallands_B 0/3 → 3/3, clankers·CUTT 같음, 그러나 **RUSHT 2/2 → 0/2, V75 거울 2/2 → 0/2(r263–277 코어 패)** → 넣지 않음. 돌진하는 상대에게 빌더 0이 고리에 묶이는 비용으로 읽는다(추론). 다음 후보: 고리에 gate(적 빌더가 코어 곁에 보일 때만)를 달거나 첫 두 칸만.

### 스위치가 켜졌나 → 노린 일을 했나

- heimaey A R: 켜진 판 = 고리 목록이 있는 모든 판(인형 12/12, 거울·RUSHT·CUTT·clankers·o1 12/12). 첫 가시 (5,4) r2(재고 500 → 360).
- 다만 **"r2–6에 네 모서리"는 아니다**: 판 하나(pup pan67 씨앗 1)의 표시를 보면 (5,4) r2, (2,4) r24 rest, 지뢰 (7,6) r39, (2,7) r170, (2,4) r261, (5,7) r273. 빌더 0이 다른 일(코어 치유 등이 앞 갈래)과 재고에 묶여 나머지 셋은 늦게 선다. 이득은 첫 가시 (5,4)와 지뢰 (7,6)에서 나온 것으로 읽는다(추론, 칸별 판별 시험은 안 함). 판테온 빌더가 서는 (5,7)·(2,4) 쪽은 (5,4)의 사거리 밖이다.
- 비용: 재고 표시로 첫 가시 140 Ti(500 → 360, 같은 라운드의 다른 지출 포함 — 가시 하나의 값은 미분리). 이 판들은 모두 우리가 상대 코어를 깨서 이긴 판이라 r1000 Ti가 없다. 이길 때까지 모은 Ti는 거울 1,860–1,880 → 2,310–2,450(r257 → r259–267), RUSHT 2,510 → 4,560 / 1,730, CUTT 1,630 → 2,280 / 1,770: 고리가 모으는 양을 눈에 띄게 줄이지 않았다.

## 3. sognefjord (메인 세션 지시: 착지 지뢰 복원 팔)

v82가 경제 여는 수(r0–r70)를 위해 `land.mines`를 껐다. 복원 팔: v67 착지 칸 목록(빈도 순, 14칸)을 빌더 2가 **r40부터**(던져진 침입자가 우리 쪽에 드는 라운드 중앙값 A r53, B r78 — `experiments/2026-12-01-v91-claim/intruders_summary.txt`) 깐다. 팔: S_M = 지뢰, S_MI = 지뢰 + 요격, S_MIG = 지뢰 + 요격 + 고리(gate: 적 빌더가 내 코어 r² 50 안에 보일 때만 시작, 빌더 3).

| 칸 / 상대 (우리 자리 A, 씨앗) | v75 | S_M | S_MI | S_MIG |
|---|---|---|---|---|
| fab69_sognefjord_A (1–6) — 승자만 | 2/6 | 3/6 (L→W 1) | **6/6 (L→W 4, W→L 0)** | 0/2 (W→L 1) |
| clk67_sognefjord_A (1–6) — 승자만 | 4/6 | 5/6 (L→W 2, **W→L 1**) | 4/6 (L→W 2, **W→L 2**) | 2/2 |
| clk64a_sognefjord_A (v87 인형, 1–2) | 1/2 | 0/1 (**W→L 1**) | 1/1 | – |
| tf69_sognefjord_A (1–3) — 재현 못 함 | 3/3 | 2/2 | 2/2 | 2/2 |
| RUSHT / CUTT A (1–2) | 2/2 · 2/2 | 2/2 · 2/2 | 1/1 · 1/1 | – |
| V75 거울 A (1–2) | 0/2 | 0/2 | 0/1 | – |
| 자리 B: clk71 (1–3) / clk69 (1–3, I만 6) | 2/3 / 0/3 | 1/2 (같음) | 1/2 (±1) | 0/2 (W→L 1) |

- **받아들이지 않았다.** S_MI는 Fable 인형에서 2/6 → 6/6이지만 Clankers 인형 clk67_A에서 새 패 2(씨앗 3·5: r736 코어 승 → Ti 패), S_M도 Clankers 새 패 1–2. 받는 조건("Clankers 인형에 새 패 0")을 넘지 못한다. 고리(S_MIG)는 Fable 인형에서 W→L.
- 켜졌나: S_MI의 요격 가시는 Fable 판 6/6, Clankers 판 1/6에서 켜졌다(첫 r80 안팎). 착지 지뢰는 표시(`DL land.mines mine`)를 세지 않았다(이 runner는 ring·icpt만 셈) — 미확인.
- Ti: 지뢰 목록(14칸)은 r1000 모은 Ti를 판마다 0–340 깎았다(위 TF 판). v82가 아끼려던 값이 이 정도이고, Clankers 판의 승패는 이 차이로 갈린다(r1000 Ti 판정).

- 404NameNotFound의 sognefjord 판은 `ops/scoreboard_rows.jsonl`·리플레이에 아직 없어 인형을 만들지 못했다.
- TF 인형 다섯은 모두 v75가 이긴다(재현 못 함). 그 판에서 S_M은 승을 지키고 끝 Ti가 0–250 줄었다(tf69_A 1,501 → 1,165–1,180, tf71_B 1,809 → 1,554–1,797, tf70f_B 1,805 → 1,797). S_MI는 500 안팎 줄었다(요격 가시). v82가 아끼려던 비용은 이 크기다.

## 3b. 사용자 관찰 확인 (출처: 사용자 2026-12-01, `wer94.py`로 해독)

| 관찰 | 해독 결과 |
|---|---|
| (1) 708fcbb3 g4 fano: WER이 코어 모서리 4칸 중 3칸에 **지뢰**(지도 중앙에 가장 가까운 모서리 뺌) | 이 판은 A = Pantheon (3,3), B = WER (11,11), WER 승(Ti). WER의 모서리 칸은 **가시 넷**: (10,10) r2, (10,13) r3, (13,10) r4, (13,13) r6(디코더 kind = spike; WER 전체 spike 59·mine 70). 지뢰는 길목 (7,9) r5, (8,9) r7. **관찰과 다름.** |
| (1) 기본으로 깔리는 컨베이어 8개(각 변에서 바깥으로) | 이 판에서 그것은 **Pantheon** 쪽이다: (4,1)(4,2)(5,1)… 남·(1,4)(2,4) 동·(4,5)(3,5) 북, r2–12, 하베스터 (8,1)(1,8) r13–14로 이어짐. WER은 코어 옆 컨베이어 4개. |
| (2) 59235f4e g5 hallands: 적 돌진에 코어 옆 지뢰 2개 먼저 | A = Pantheon (1,1), B = WER (28,28), WER 승(코어 r433). WER은 r1 발사대 (28,26), r2–4 **가시 셋** (27,27)(30,27)(27,30)(빠진 모서리 (30,30)은 지도 모서리 쪽 — 중앙 쪽이 아님), 지뢰는 r37·r40에 (25,24)(24,24)(코어에서 Chebyshev 4). "코어 옆 지뢰 2개 먼저"는 이 판에서 보이지 않음. 컨베이어 8개(각 변 둘)는 역시 Pantheon (1,1) 쪽, r2–8. |
| (2) 늦은 판 코어 근처 포탑으로 마무리, 천천히 넓힘 | 시간 안에 해독하지 못함(미확인). |

사용자가 말한 꼴 그대로 팔 M3(지도 중앙에 가장 가까운 모서리를 뺀 세 모서리에 지뢰)도 돌렸다: pan67_heimaey_A 0/3 → **3/3**, V75 거울 heimaey A 3/3 → 3/3, tf67_hallands_B 0/3 → 0/3(R은 3/3). 컨베이어 토막 8개·방벽 팔과 "코어 옆 지뢰 2개" 팔은 시간 안에 짓지 못했다.

## 4. K5 예측 (서버 6판 뒤 채점)

| 노린 칸 | 서버 지금 | 뒤집힐 확률 p | 근거 |
|---|---|---|---|
| heimaey A 대 Pantheon (코어 r129) | v67 1판 L(전체 7판 1승) | **0.45** | close 인형 12판 L→W 12. 깎는 것: 인형은 반응하지 않음(진짜 판테온은 다른 칸에 설 수 있음), 서버 판이 1판뿐, 네 모서리가 늦게 섬 |
| heimaey A 대 Clankers·TF·기타 | Clankers 7판 중 1승, TF 0/1 | 0.05 | 무해만 확인(인형·RUSHT·CUTT·거울 새 패 0); 이득 미증명 |
| heimaey B, hallands, samso | – | 0 (바꾸지 않음) | |
| sognefjord | 바꾸지 않음 | 0 | 다음 후보: 자리 A S_MI(Fable 인형 L→W 4) — Clankers 새 패 2의 원인(요격 가시·지뢰 값으로 Ti 판정에서 짐, 추론)을 풀면 |
| (후보) hallands B 고리 R | – | 넣지 않음 | TF 인형 tf67 0/6 → 6/6, tf70 1/3 → 3/3, Clankers clk69 0/3 → 3/3이지만 **RUSHT 2/2 → 0/2, V75 거울 2/2 → 0/2**(r263–277 코어 패) |

## 5. 남은 위험

- 시험 중 이 컨테이너에서 다른 에이전트의 판이 동시에 16–20개 돌았다. 시간 초과 턴 2번(heimaey A 거울 R 씨앗 1의 우리 1턴, sognefjord clk71 S_MI 씨앗 2의 1턴). 부하 때문으로 읽지만(추론) 메인의 올리기 전 안전 점검(`--tle 10`, 두 자리)에서 다시 봐야 한다.
- 무해 점검 씨앗 수가 적다(거울 3, RUSHT·CUTT·o1 2). 거울 판은 씨앗이 바뀌어도 같은 판이 되풀이된다.
- heimaey A의 다른 서버 상대(Merch, Coreflood, Fable 등) 인형은 돌리지 못했다.

## 6. 명령 (레포 뿌리, W = 스크래치 `v94`, E = experiments/2026-12-01-v94-ring)

```
python3 -I $E/mkpup94.py REPLAYDIR [SLUG ...]                    # puppets from server losses -> $E/puppets
python3 -I experiments/2026-11-29-v37/mkup.py $W/up --src bots/v15  # base v75, rusht, cutt
python3 -I $E/mk94.py $W/up/v75 $W/up R I RI S_M S_MI S_MIG      # arms
python3 -I $E/run94.py $W/up $W/rN $W/jN.txt 4 > $W/rN.jsonl     # jobs "pup SLUG SEED ARM" / "vs MAP SEAT SEED OPP ARM"
python3 -I $E/summ94.py $W/r*.jsonl                              # us W/L per cell and arm, flips, fires, errors
python3 -I $E/showcore.py                                        # ring tiles on each core's map patch
```
작업 순서: r1(충실도) → r2(heimaey·hallands 팔) → r4·r5(sognefjord, heimaey A 무해·새 씨앗) → r6(sognefjord A).
