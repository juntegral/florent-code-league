# v145 짓기: 사용자 수비 규칙을 일반화 — 보초 자동화, 각본 일꾼 떼기, 주머니 선배치, 죽은 하베스터 다시 짓기 (2026-12-02)

실험 폴더 `experiments/2026-12-02-v145-front-defense/`. **올리지 않음.** 리플레이는 스크래치에서만 읽었고 커밋하지 않았다. `match_info`는 읽지 않았다.
출발점: 사용자 리뷰 2026-12-02(`docs/RULINGS.md`)와 메인 세션의 서버 판 확인(tjorn A·B 대 TF v107, sognefjord A 대 TF, dovre A·B, tjorn B 대 O(1)), 메인 세션 중간 전달(v108 sognefjord A 대 Pantheon: (7,10) 대각 빈칸, r10 Ti 382 유휴, 150라운드 수입 0).

## 0. 요약

- **`bots/v15`에서 실제로 켠 동작 변화: 2개**(`mapcfg.py` 끝 v145 블록).
  1. **`reconnect.on` "dead"** (넷째 값 1) — dovre B(`dovre@27,27`)·samso B(`samso@21,19`). 죽은 코어 쪽 Ti 하베스터의 광석을, 그 광석이 내 과제일 때 적 가시가 닿지 않으면 집 지키기 갈래보다 먼저 다시 짓는다.
  2. **`race.detach` (2, 1)** — lofoten A(`lofoten@1,1`)·hallands B(`hallands@28,28`). 각본 일꾼이 적 일꾼(자기나 코어 쪽 줄의 체비셰프 2 안)이나 적 포탑(자기 체비셰프 1 안)을 만나면 그 일꾼만 각본을 버리고 보통 일꾼이 된다. sognefjord A는 확인 씨앗 2에서 새 패 1(옮긴 착지 TF 인형)이 나와 뺐다(거울은 씨앗 1·2 모두 L→W였음).
- 켠 네 칸(dovre B, samso B, lofoten A, hallands B)의 최종 폴더 F 대 바탕, 씨앗 1·2 26짝: **L→W 3(clk79 dovre B 씨앗 1·2, clk79 samso B 씨앗 2), W→L 0**, 같은 판 11. 다른 칸 표본 7판은 판까지 같다.
- **지었지만 켜지 않은 것 2개**(스위치 있음, 기본 꺼짐): `front.auto`+`front.fill`(보초 일반화), `pocket.spike` "pre"(tjorn 주머니 선배치). 둘 다 켜지면 노린 일을 판 위에서 했지만(3절), 바탕이 이기던 판을 새로 졌다(결정 규칙 불통과).
- 숫자(우리 자리 기준, 바탕 = 3823626, 같은 씨앗, 씨앗 1; 짝 수는 4절):
  - `reconnect` dead(R): 9짝 **L→W 1(clk79 dovre B, 바탕 L r1000 → W r1000), W→L 0**, 같은 판 5.
  - `race.detach`(D): 43짝 L→W 2, W→L 3 — 새 패는 모두 tjorn A(CUTT, TF 인형 tf_tjorn_A)와 gotland A(RUSHT, Ti 경주). 켠 네 자리에서는 W→L 0(L→W 1: sognefjord A 거울).
  - `front.auto`+fill(A2, 각본 자리만): 89짝 L→W 1, **W→L 9**(aland A·B, gotland A·B, hallands B 둘, tjorn A·B, sognefjord B 거울). 첫 꼴(A, 모든 자리): 49짝 W→L 16.
  - `pocket` pre(P): 17짝 L→W 1, **W→L 4**. 노린 숫자는 좋다: TF 인형의 주머니 보초 삶 tjorn A 16–24 → 12라운드, tjorn B 18–19 → 0–6라운드(tfr 인형은 보초를 아예 못 세움).
- 확인 묶음(최종 폴더 F, 씨앗 1·2, 켠 칸 + 다른 칸 표본): 5절.
- 예외(Traceback) 0, 인형 오류 0. 시간 초과: 296판 중 4건(바탕 lofoten B CUTT 포함, D sognefjord A tf84a 1판) — 4코어에 5판 동시(부하 3.8–5)에서 나왔다. 올리기 전 안전 점검은 부하 없는 곳에서.
- **못 한 것**: 각본 중 코어가 감지·낳기를 일반적으로 하게(1번 항목)는 보초 낳기로만 지었고 켜지 못했다; 150라운드 수입 0일 때 다른 곳 확장(메인 전달 3)은 손대지 않았다; tjorn 길목을 `tools/chokes.py`에서 끌어내기는 하지 않고 v129의 칸을 거울로 썼다.

## 1. 사용자 규칙과 스위치

| 스위치 | 사용자 규칙(`docs/RULINGS.md` 2026-12-02) | 켜지는 조건 | DL 표시 | 켬 |
|---|---|---|---|---|
| `front.auto` | 초반 Ti는 일꾼에; 첫 러시 일꾼을 막는다; 가시 먼저 치우고 다시 짓기; 적 벽을 친다; 거리 기반 수비(접근하면 바로 그쪽으로) | 각본 코어(race 순서 진행 중 또는 eco sched)의 r0–30, 각본 낳기가 없는 라운드, Ti ≥ 일꾼 + 100 → 보초 1명. 보초: 맞가시(적 가시가 내 코어 쪽 조각을 칠 때), 멈춘 침입자 곁 가시, 걷는 침입자의 다음 칸 지뢰(그 칸 곁에 서 있을 때) 또는 체비셰프 2 곁에 따라붙기, 잃은 하베스터 다시 짓기, 코어 고리·광석·줄 곁 적 장벽 치기. 침입자 가시·지뢰·채우기는 Ti 60을 경제에 남김 | `DL front.guard spawn "auto at=…"` / see / shadow / spike / mine / counter / heal / attack / rebuild / end | 끔 |
| `front.fill` n | 하베스터 곁 빈칸을 비워 두지 않는다(벽·지뢰) | 보초가 있을 때, 이미 출력하는 코어 쪽 하베스터의 체비셰프 1(대각 포함 — 메인 전달 1의 (7,10)) 빈칸, 코어 고리 아님, 각본이 쓰는 칸 아님, 빈 광석의 출구 아님, 그 칸을 막아도 둘레 통행 칸이 3칸 안에서 이어짐 | `DL front.guard fill` | 끔 |
| `race.detach` (d_bot, d_turret) | 각본 일꾼도 접근하는 적에게 반응한다(감사 공통 수정 2) | 적 일꾼이 나나 코어 쪽 줄(하베스터·컨베이어·분배기, 코어 블록 체비셰프 6 안)의 체비셰프 d_bot 안, 또는 적 가시·보초·포수가 내 체비셰프 d_turret 안 → 그 일꾼만 `drop("contact")`(keeper 아님, 보통 일꾼) | `DL race.detach drop`, stdout `race-drop … contact` | sognefjord A, lofoten A, hallands A·B |
| `pocket.spike` "pre" | 스파이크를 먼저 그 길목에 배치 | v134 "walk"를 적 건물을 기다리지 않고 R에 낳음. A: r4 (5,12) → 가시 (6,11)·(6,9); B(거울 x′ = 21 − x): r1 (16,12) → (15,11)·(15,9) | `DL pocket.spike spawn "walk pre at=…"`, spike "walk at=…" | 끔 |
| `reconnect.on` 넷째 값 dead | 적 가시를 먼저 죽이고 하베스터를 다시 짓는다 | 내 과제 광석이 Ti, 빈 칸, 내 지도가 거기 내 하베스터를 본 적이 있음(5라운드마다 기록), 코어 블록 체비셰프 D 안, 아는 적 가시가 닿지 않음 → reconnect 갈래(집 지키기 갈래보다 먼저) | `DL line.reconnect take "d=<n> dead"` | dovre B, samso B |

- 보초를 낳은 일꾼 식별: 코어가 새 id XOR `fguard.GMAGIC`를 `S_NEWID`에 쓴다(enddump의 MAGIC과 같은 방식). 낳는 칸은 각본의 낳는 칸이 아니고 그 라운드 앞뒤로 각본이 걷거나 짓지 않는 고리 칸 중 지도 가운데에 가장 가까운 칸.
- dovre A (1,5) 매 라운드 다시 놓기(r914–931): **버그가 아니라 `Builder.pulse`(da-7/da-8)의 의도된 펄스** — 하베스터를 매 라운드 부수고 다시 짓는다(`bots/v15/builder.py` `pulse`). 그 줄이 끊긴 상태였는지는 서버 리플레이가 없어 미확인.
- dovre B `reconnect`가 다시 짓지 않은 까닭: v135 `reconnect.want`는 **서 있는데 출력하지 않는** 하베스터만 본다(`mem.bkind[O] == K_HARV`). 죽은 하베스터(빈 칸)는 범위 밖이었다 → "dead".
- `side.spike` (100, 10, 20, 40)의 100은 시작 라운드가 아니라 **코어 모서리로부터의 거리 제곱 r²**(`params.py` side.spike 설명, `sidespike.py` 20행)다. r100 전을 막지 않는다. sognefjord A에서 (6,9)를 고른 까닭은 이번에 보지 못했다(미확인).

## 2. 시험

- 판: `run145.py`(= v143 `run143.py` + 표시 셈 race.detach·pocket.spike), `--tle 10`, 동시 5판(4코어).
- 팔(`mk145.py`, 업로드 꼴 폴더의 `mapcfg.py` 끝에 줄을 덧붙임): A(첫 꼴: 모든 전투 지도 front.auto + fill 4, sognefjord A는 v143 보초 + fill 4), A2(A + 각본 자리만·경제 몫 60), D(전투 지도 race.detach (2,1)), P(tjorn 두 자리 pre), R(dovre B·samso B dead), F(최종 = 켠 줄).
- 상대(`jobs145.py`): 서버 팀 인형(tjorn A 6·B 5, sognefjord A 7·B 3, dovre A 3·B 3, samso A 2·B 1, fano A 3·B 2), 12개 전투 지도 두 자리 RUSHT·CUTT, tjorn·sognefjord·dovre 거울(바탕). 씨앗 1(인형은 씨앗이 바뀌어도 거의 같은 판).
- 결과 파일: `res_round1.jsonl`(바탕·A·D·P 일부), `res_round2.jsonl`(나머지 바탕·A2·D·P·R), `res_confirm.jsonl`(F 씨앗 1·2, 바탕 씨앗 2). 요약 `python3 -I sum145.py res_round1.jsonl res_round2.jsonl [--cells]`.
- 판 위 확인: `tools/replay/render.py`로 그린 그림(이 폴더 `*.png`, 각 < 1 MB).

## 3. 판 위에서 본 것

- `pocket` pre, tjorn A 대 TF 인형 tf90a(`png_tjA_pocket_pre.png`, r9·16·30·60): r7에 우리 가시 (6,11)이 이미 서 있고 r9 TF 보초 (7,10)이 서자마자 맞는다(−12); r14 (6,9) 가시; r30 보초가 없다(r17 죽음, 바탕 r21). TF 일꾼은 (8,10)에 남는다(우리가 닿지 못하는 쪽 — 30걸음). 숫자(`pocket145.py`): 보초 삶 tf90a 16 → 12, tf78 16 → 12, tf 24 → 12, tjorn B tfr 18 → 0(보초 없음), tf90b 19 → 6; 우리 첫 곁 가시 r12/r19 → r7/r14(A), r16 → r3/r10(B).
- `race.detach`, sognefjord A 대 Fable 인형 fabs1(`png_sogA_detach.png`, 바탕 `png_sogA_detach_base.png`, r18·22·30·45): r19 Fable 일꾼이 (9,12)에 오자 각본 일꾼 b0·b1이 동시에 떨어져(`race-drop … contact`) 침입자 쪽으로 간다; r45 우리 가시 (9,9)와 Fable 가시·일꾼의 싸움이 (6–9, 8–9)에서 벌어진다. 이 판의 승패·Ti는 바탕과 비슷(W, 16,290 → 15,580).
- `front.auto`, hallands A 대 RUSHT(`png_hallA_guard.png`, r48·55·60): r1 보초 낳음(Ti 470), r47 침입자 봄, r48 적 가시 (9,5)에 맞가시 (8,5), r55 걷는 침입자 (6,4)의 다음 칸 (6,5)에 지뢰. 이 판은 W 유지(r218 → r312).
- `front.auto` 첫 꼴의 실패(aland B 대 CUTT, 스크래치 그림): 보초 r4 + 채우기 r9–13이 r15까지 Ti 140–160을 묶었고, 판이 갈라져 r303에 코어를 잃었다(바탕 W r1000). fano·heimaey 등 보통 코어 자리에서도 같은 꼴(r0 보초가 첫 일꾼 자리를 먹고 가시·장벽에 Ti 12–30까지 씀) → A2에서 각본 자리로 좁히고 경제 몫 60을 넣었다.

## 4. 결과 (us W/L, 씨앗 1, 바탕과 짝)

| 팔 | 짝 | L→W | W→L | 같은 판 | 새 패 칸 |
|---|---|---|---|---|---|
| A(첫 꼴) | 49 | 1 | 16 | 0 | aland A·B, fano A·B(4), gotland A·B, hallands A·B, heimaey A·B, lofoten B … |
| A2 | 89 | 1 (o1_88a tjorn A) | 9 | 48 | aland A CUTT, aland B CUTT, gotland A RUSHT, gotland B CUTT, hallands B RUSHT·CUTT, tjorn A CUTT, tjorn B RUSHT, sognefjord B 거울 |
| D | 43 | 2 (sognefjord A 거울, o1_88a tjorn A) | 3 | 20 | tjorn A CUTT, tjorn A tf_tjorn_A, gotland A RUSHT |
| P | 17 | 1 (tjorn B 거울) | 4 | 0 | tjorn A CUTT·fab88a, tjorn B tfr·RUSHT |
| R | 9 | 1 (clk79 dovre B) | 0 | 5 | — |

- A2의 보통 코어 자리 48짝은 판까지 같다(보초를 낳지 않음 — 설계대로).
- gotland(Ti 경주)는 보초가 아무것도 하지 않고 끝나도(spawn → end) 일꾼 하나의 비용(+20 % 배율 80라운드 + 일꾼 값)만으로 Ti 동점 판이 뒤집힌다 — 경제 경주 지도에는 넣으면 안 된다.
- D를 켠 네 자리(sognefjord A, lofoten A, hallands A·B)의 짝: W→L 0. 켜짐: sognefjord A 인형 판마다 2번(b0·b1), lofoten A 4–5번, hallands B CUTT 3번, aland·hallands A는 안 켜짐(같은 판).
- R 켜짐(`line.reconnect take` 수, R 대 바탕): dovre B CUTT 2 vs 1, 거울 3 vs 1, samso B RUSHT 2 vs 0, clk79 samso B 4 vs 3.

## 5. 확인 묶음 (최종 폴더 F)

`res_confirm.jsonl`: F(그때는 D가 sognefjord A·hallands A에도 켜져 있었음) 씨앗 1·2와 바탕 씨앗 2, 82판. 예외 0, 시간 초과 0.

| 칸 | 짝 | L→W | W→L | 켜짐 |
|---|---|---|---|---|
| dovre B (R) | 10 | 2 (clk79 씨앗 1·2: 바탕 L r1000 Ti 660/630 → W r1000 Ti 1,200) | 0 | dead 승격 `take … dead` CUTT·거울 판마다 1 (DL 일꾼별 상한 100줄 때문에 더 있을 수 있음) |
| samso B (R) | 6 | 1 (clk79 씨앗 2: L r1000 → W r917) | 0 | RUSHT 씨앗 2에서 dead 2 |
| lofoten A (D) | 4 | 0 | 0 | 판마다 4–5번 떨어짐; CUTT r167 코어 승 → r1000/r256 승(Ti 1,090 → 4,060/1,710), RUSHT r163 → r131 |
| hallands B (D) | 4 | 0 | 0 | CUTT 판마다 3번; r428/r363 → r321/r274 승. RUSHT는 안 켜짐(같은 판) |
| hallands A (D) | 4 | 0 | 0 | 안 켜짐(같은 판) → 끔 |
| sognefjord A (D) | 22 | 2 (거울 씨앗 1·2) | **1** (tf84al813+av 씨앗 2: W r1000 → L r216) | 인형 판마다 2번(b0·b1, r19 근처) → 끔 |
| 다른 칸 표본(tjorn A tf90a, tjorn B tfr, dovre A clk78, fano A tf90a, sognefjord B tf85b, aland A CUTT, gotland A RUSHT) | 7 | 0 | 0 | 판까지 같음 |

- dovre B clk79 판(`diverge145.py`): 바탕과 처음 갈리는 곳은 r828 — F가 (29,27)·(29,26)·(28,26)·(28,25) 컨베이어를 놓고 **r834에 하베스터 (29,25)를 다시 짓는다**(서버에서 r101에 죽고 r860에 다시 지어진 그 칸). 즉 "dead"는 켜지지만 늦다: 그 광석이 내 과제로 오는 때(코어의 다시 열기·배정)가 병목이고, 이번에는 그것을 고치지 않았다.
- 켠 줄을 줄인 뒤(sognefjord A·hallands A에서 D를 뺌) 그 두 자리는 바탕과 같은 코드 길이다(`race.detach` False). 최종 폴더(hash `ba7823404bb4286c`) 확인 3판(`res_final.jsonl`): sognefjord A tf84al813+av 씨앗 2 W r1000 Ti 14,860(바탕과 같음), hallands B CUTT 씨앗 2 W r274, dovre B clk79 씨앗 2 W r1000 Ti 1,200. `upload_lint` 0, `params_lint` 위반 0.

## 6. 넣은 줄

`bots/v15/mapcfg.py` 끝(v145 블록):

```python
for _k in ("dovre@27,27", "samso@21,19"):
    MAPCFG[_k] = dict(MAPCFG[_k], **{"reconnect.on": (99, 60, 1, 1)})
for _k in ("lofoten@1,1", "hallands@28,28"):
    MAPCFG[_k] = dict(MAPCFG.get(_k, {}), **{"race.detach": (2, 1)})
```

- 코드: `fguard.py`(front.auto: Hook.auto_ring / auto_spawn, `S_NEWID` XOR GMAGIC 식별, Guard.walk_block / fill / fill_ok / enemy_walls, 경제 몫 keep), `race_sched.py`(`_contact`, RaceBuilder의 detach 갈래, contact 떨어짐은 Keeper 아님), `pocket.py`("pre"), `reconnect.py`("dead": 잃은 하베스터 기록과 승격, take 표시 "dead"), `params.py`(front.auto, front.fill, race.detach, reconnect.on 넷째 값 설명, DL 색).
- 켜지 않은 스위치를 쓰려면 `mk145.py`의 줄(A2 = "A", P)을 `mapcfg.py`에 넣는다.
- `upload_lint` 0(F 폴더), `params_lint` 위반 0.

## 7. 위험과 판단

1. **보초 일반화(A2)는 결정 규칙을 못 넘었다.** 이유(판 위): 각본 자리의 초반 Ti는 "유휴"가 아니라 각본이 나중에 쓸 몫이고(aland·hallands·gotland), 보초 하나의 값과 +20 % 배율이 판을 갈라 놓는다. 사용자가 짚은 "r10 Ti 382 유휴"는 sognefjord A·tjorn 같은 각본 자리에서 실제지만, 그 Ti를 일꾼에 쓰는 이득을 지금 인형·원형 봇으로는 보이지 못했다(바탕이 이미 이기는 판이 대부분).
2. **주머니 선배치(P)는 노린 숫자를 크게 바꿨지만** tjorn에서 4판을 새로 졌다(초반 가시 두 개 + 일꾼 ≈ 150 Ti가 각본 경제를 늦춤: P 대 tfr tjorn B r154 패). 서버의 tjorn 칸이 지금 지는 칸이라면 메인이 이 교환을 따로 판단할 수 있다 — 가시 하나((6,11)/(15,11))만 두는 가벼운 꼴은 시험하지 않았다.
3. D를 sognefjord A에서 뺀 까닭: v143 보초와 함께 돌 때 각본 일꾼 b0·b1이 r19 근처에 떨어지고, 옮긴 착지 TF 인형 씨앗 2에서 r216에 졌다. 거울 L→W 2는 잃는다.
4. R의 L→W는 Clankers clk79 인형 둘(dovre B, samso B)에 기댄다. "dead"는 r828에야 켜졌다 — 서버 dovre B의 r90/r101 죽음에 대한 답으로는 부족하다(배정 병목, 5절).
5. 메인 전달 1((7,10) 대각 빈칸): `front.fill`은 대각을 포함해 짓지만, 로컬 sognefjord A 판에서는 (7,10)이 우리 컨베이어라 채울 칸이 없었다(채움이 켜진 판은 거울 1판, 그 판 hl 0 → 2). 서버 Pantheon 판에서 (7,10)이 비어 있던 까닭(우리 줄이 달랐음)은 이번에 보지 못했다.
6. 메인 전달 2(r10 Ti 382 유휴): `front.auto`가 그 Ti로 보초를 낳지만 켜지 못했다(1번). 각본 자리의 낳기 수(`n`)를 늘리는 팔 N2는 지었으나 돌리지 않았다.
7. 스크래치 사고: 첫 묶음을 멈추며 `pkill -f "fcode run"`을 썼다 — 같은 기계에서 다른 에이전트가 돌리던 판이 있었다면 함께 멈췄을 수 있다.

## 8. 다시 돌리는 법

```
S=<스크래치>; E=experiments/2026-12-02-v145-front-defense
python3 -I experiments/2026-11-29-v37/mkup.py $S/b0 3823626 && cp -r $S/b0/v75 $S/up/base && cp -r $S/b0/v75 $S/up/v75
python3 -I experiments/2026-11-29-v37/mkup.py $S/b1 --src bots/v15 && cp -r $S/b1/v75 $S/up/F
python3 -I $E/mk145.py $S/b1/v75 $S/up A D P R       # 팔(A = A2의 줄)
python3 -I $E/jobs145.py base,F 1 1 > jobs.txt        # 판 줄: US OPP MAP SEAT SEED
python3 -I $E/run145.py $S jobs.txt out.jsonl --par 4 --keep
python3 -I $E/sum145.py out.jsonl --cells
python3 -I $E/marks145.py <replay> <seat>             # v145 표시
python3 -I $E/pocket145.py <replay> <seat>            # 주머니 보초 삶, 곁 가시
```
