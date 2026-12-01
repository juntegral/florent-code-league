# v103 짓기: 상대 코어 포위(`throw.siege`)를 다른 지도로 넓히기 + sognefjord 합친 판 점검 (2026-12-01, 진행 중)

실험 폴더 `experiments/2026-12-01-v103-siege-rollout/`. 올리지 않음. 리플레이는 스크래치에만 있다. `match info`는 스크립트 안에서 우리 자리·판 번호만 읽었다(출력하지 않음).

## 인계(handoff) — 세션이 사용량 한도로 끊김

### 0. sognefjord 합친 판 go/no-go (먼저)

**판정: 조건부 GO — 합친 판 C(= 지금 `bots/v15`의 sognefjord MAPCFG: `mines.raid` + `mines.react (8,10,3,1)` + `unspike.radius 8` + `throw.siege`)를 올린다.** 근거(우리 자리 us-W/L, `res_sog.jsonl`, `res_sogtf.jsonl`):

| 칸 (씨앗) | C 합친 판 | S 포위만(서버 v77) | F V99F만(포위 없음) |
|---|---|---|---|
| Clankers 인형 clk62a A (1–3) | 3/3 | 3/3 (s3 시간 초과 1턴) | 2/2 |
| Clankers 인형 clk69b B (1–2) | 2/2 (우리 Ti 13,9xx / 410) | 2/2 | **0/2** (Clankers 14,140) |
| RUSHT A·B (1–2) | 4/4 | 4/4 (판까지 같음) | – |
| CUTT A·B (1–2) | 4/4 | 4/4 (판까지 같음) | – |
| 거울(상대 = S) A·B (1–2) | 3/4 (A s1 L) | S 대 S는 자리별 1승 1패 | – |
| TF 인형 tf_sognefjord_A (1) | W (Ti 17,780 / 3,250) | W (r350 코어) | W |
| **TF 인형 tf_sognefjord_B (1)** | **L (9,870 / 12,690)** | W (12,820 / 6,340) | W (14,310 / 3,550) |

- C 대 S 맞대결 3승 1패, 시험 상대(RUSHT·CUTT·거울) 새 패 0, Clankers 인형 패 0. F(포위 없음)는 clk69b B를 진다 → 포위는 빼면 안 된다.
- **주의: TF 인형 tf_sognefjord_B 1판에서 C만 졌다(S·F는 이김) — C의 유일한 새 패.** 이 인형의 충실도는 재지 않았다(미확인), 씨앗 1판뿐. 서버 sognefjord B 대 TF는 0-8이라 잃을 것이 적다. 판정은 GO를 유지하되 조건부: 올리기 전에 C·S 대 tf_sognefjord_B 씨앗 2–3과 V75(서버 패 판) 충실도를 먼저 돌려, C가 다시 지면 sognefjord B만 S(포위만)로 두는 것을 고려(MAPCFG는 지도 단위라 `mines.react`·`unspike.radius`를 자리별로 나누는 코드가 필요).
- 예외 0, Traceback 0. 시간 초과 1턴 1판(S, clk62a s3; 부하 평균 20–33).
- 덜 된 것: 씨앗 3–9 인형·씨앗 3 시험 상대, tf_sognefjord_B (배경 실행 중이던 것). 인형은 씨앗이 달라도 거의 같은 판이 나온다(clk62a·clk69b·clk69_hallands_B에서 씨앗 1–4 결과가 같음) — 씨앗 수는 독립 표본이 아니다.

### 1. 사용자 검토(b2425190 g1 sognefjord, 우리 A, v76 = v77 이전, TF B 승) — `review_tf_b2425190_g1.out`(`review103.py`)

1. **초반 수비에 적 유닛 반응이 없음: 맞음.** TF 발사대 사슬 r1 (30,11) → r3 (24,11) → r5 (19,12) → **r7 (13,12) 우리 쪽**. TF 빌더 r6 우리 쪽 도착. TF 가시 (7,12) r9(코어 Chebyshev 5) → 우리 하베스터 (6,11) r18, (6,12) r26·r73 죽음, r73 뒤 우리 하베스터 0(끝까지). TF 가시 (7,11) r20은 r273까지 삶(우리 맞가시 r260 = 240라운드 지연). r1·r3 태생 TF 빌더 둘은 우리 쪽에 584·676라운드 머물렀고 한 번도 죽지 않음; 우리 빌더 공격은 판 전체 3번(r186–188, 상대 쪽). TF 센티넬이 우리 쪽에 r64 (7,10)부터 30개 넘게.
2. **우리도 견제 유닛을: 이 판은 v76(포위 전).** 우리 습격자 1명(r40 태생)이 r55에 건너가 가운데 줄 (21,11) r59·(22,11) r61·(26,9) r180에 가시 — 코어 둘레 아님. v77·C는 첫 습격자 r12(착지 A r27). TF 인형 앞에서 C·S 모두 승.
3. **확장 순서로 가시·방벽 칸 고르기: 근거는 있음, 짓지는 않음.** TF 하베스터 순서 (29,11) r9, (29,12) r36, **(20,11) r44**, (27,6) r80, (26,6) r98, **(19,13) r152**, (27,17) r160, **(19,10) r248**, (19,21) r271, (19,2) r359. 코어 곁 광석 (29,11)(29,12)은 `throw.siege`의 광석 방벽 규칙이 이미 노리는 칸. 구덩이 가 (20,11)(19,13)(19,10)은 우리 착지 칸 (19,13)·(20,14) 바로 옆 — 다음 짓기 후보: 착지한 습격자가 r44 전에 (20,11)·(19,13)에 방벽(미시험).
4. **가시가 소극적이고 컨베이어가 없음: 맞음(원인은 경제 붕괴).** r200까지 지은 것 우리 컨베이어 7·가시 7·하베스터 3 / TF 컨베이어 57·가시 11·하베스터 7. 살아 있는 우리 컨베이어 r50–r300 내내 5개, 하베스터 r100부터 0. r73 뒤 하베스터를 다시 짓지 않음. 빠른 맞가시(C의 `unspike.radius 8`)가 (7,11)·(7,12) 가시를 노리는 바로 그 거리(코어 Chebyshev 5)다.

### 2. 다른 지도로 넓히기 — 지은 것

- `bots/v15/throwraid.py`: 자리 항목에 다섯째 원소(자리별 옵션 dict) — `"sched"`(그 자리 습격 일정), `"siege"`(그 자리 포위 값), `"E"`(상대 코어), `"keep"`(습격자 낳을 때 남길 재고). `L None` = **걷는 습격자**(발사대·던지기 없이 상대 코어 Chebyshev 3 고리로 곧장, 표시 `DL throw.raid walk`). 옵션이 없는 항목(andoya·sognefjord의 지금 설정)은 전과 같은 동작(구성상).
- `bots/v15/params.py`: DL 색 `("throw.raid","walk")`.
- **MAPCFG에는 아직 아무것도 넣지 않았다.** 팔은 `mk103.py`(HA·HB·HB2–HB5·FA·FB·AA·GA·GB).

서버(v62+) 대 Clankers: andoya A 1-4, fano A 0-7 / B 0-15, gotland A 0-4 / B 0-4, hallands A 1-7 / **B 0-18**.

hallands B 결과(us-W/L, `res_hallands.jsonl`; 기준 v75 = 지금 bots/v15):

| 칸 (씨앗) | 기준 | HB (r8, 30마다, 4명) | HB2 (r40, 40마다, 3명) | HB3 (r8, 2명) | HB4 (HB2 + keep 150) | **HB5 (HB + keep 150)** |
|---|---|---|---|---|---|---|
| 충실 인형 clk69_hallands_B (1–4) | 0/4 (Ti 680 / 3,560) | 3/3 (r382 코어) | 4/4 | 1/1 | 0/1 (습격자 안 나옴) | **1/1 (r902 코어)** |
| RUSHT B (1) | W | W | **L** | – | W | **W (r279)** |
| 거울 B (1) | W | **L** (Ti 870 / 10,590) | W | **L** | W | **W** |
| CUTT B (1) | W | W | W | – | – | 안 돌림 |

- HB 거울 패 원인(리플레이): 걷는 습격자 둘이 r45·r75에 거울 코어에 닿아 r61·r76에 죽고 가시 0 — 재고 47 아래라 가시를 못 사고, 집은 빌더 둘을 잃음. `keep 150`(재고가 넉넉할 때만 낳음)으로 고침(HB5).
- 포위 표시: HB 판 `throw.siege spike` 첫 r60(O(1) hallands r59), 방벽 r249.

### 3. 다음 할 일(정확한 명령)

S = 스크래치(`$S/r3/up`에 기준 v75·HB4·HB5, `$S/r3/arch`에 시험 상대). 새로 만들려면:
```
S=<scratch>/v103; E=experiments/2026-12-01-v103-siege-rollout
python3 -I experiments/2026-11-29-v37/mkup.py $S/r3/up --src bots/v15 ; python3 -I bots/arch/mk.py $S/r3/arch
python3 -I $E/mk103.py $S/r3/up/v75 $S/r3/up HB5      # (FA FB AA ... 같은 방법)
sed 's/^HB /HB5 /' $E/jobs_hb.txt > $E/jobs_hb5.txt
python3 -I $E/run103.py $S/r3 $E/jobs_hb5.txt $S/r3/res_hb.jsonl --par 3 [--max N]
```
1. HB5: hallands B 남은 칸 — clk69_hallands_B 씨앗 2–6·7–12, RUSHT·CUTT·거울 씨앗 1–3, tf_hallands_B 1–2(TF 센티넬이 습격자를 죽이는지), SPIKER·SENTRY 1, clk61/62 hallands B 1. 새 패 0이면 `python3 -I $E/mk103.py --write HB5`(mk103 ARMS의 HB5를 bots/v15/mapcfg.py 끝에 붙임).
2. 같은 꼴(keep 150)로 HA(clk68_hallands_A 승자 충실), FB(clk69_fano_B 충실 4/6), AA(clankers_andoya_A, 충실도 먼저), FA(clk69_fano_A 불충실 → "해 없음, 이득 미증명"만). ARMS에 keep=150 판을 더할 것.
3. gotland: 다른 팀도 포위하지 않고 경제 경주로 이김(v98 2절 6) — 넣지 않는 쪽이 기본. GA·GB는 대조용.
4. sognefjord: 남은 씨앗(`jobs_sog2.txt`의 씨앗 3–9)과 tf_sognefjord_B. `run103.py $S $E/jobs_sog2.txt $S/res_sog.jsonl --par 3`(이어 돌림).
5. 과제 2(가시 치우기)는 sognefjord에서 v99F가 맡음. 다른 지도 radius는 v99에서 hallands B 전역 8이 RUSHT·거울을 졌으므로(W→L 2) 지도별로만 — 미시험.

## 4. 이어 하기(2026-12-01 15:xx UTC, 짓기 에이전트) — 받아들인 칸

기준 = 지금 `bots/v15`(서버 v78: v75 + inari·varanger TF B 순서 + hallands B 조건부 직교 고리 `land.ring`). 스크래치 폴더 이름은 그대로 `v75`(mkup의 `v75` 입구 + MAPCFG = v78). 거울 상대도 이것. 결과 `res_hb5.jsonl`(`jobs_hb5.txt`). 습격자가 이기는 판은 바탕 짝을 돌리지 않았다(이기면 새 패가 될 수 없음); 바탕은 인형·SPIKER·SENTRY에서만 돌림.

### 4.1 hallands B HB5 — 받아들임(MAPCFG에 넣음)

| 칸 (씨앗) | 바탕 v78 | HB5 |
|---|---|---|
| 충실 인형 clk69_hallands_B (1–12) | 0/1 (Ti 370 / 4,080) | **12/12** (r683–688 코어, 판이 씨앗마다 거의 같음 — 독립 표본 아님) |
| RUSHT B (1–12) | (v101: 12/12) | 12/12 |
| CUTT B (1–12) | (v101: 12/12) | 12/12 |
| 거울 B (1–12) | (v101: 12/12) | 12/12 |
| SPIKER B (1–3, 7–12) | 1/3 | **9/9** (L→W 2) |
| SENTRY B (1–3, 7–12) | 3/3 | 9/9 |
| 인형 clm71b·tf67 (1) | 0/1·0/1 | **W·W** |
| 인형 pan69·tf70·tf_hallands_B (1) | W·W·W | W·W·W |
| 인형 clk62_hallands_B (1) | L | L (그대로) |
| 자리 A RUSHT·거울, fano A RUSHT, andoya B CUTT (1) | – | 바탕과 판까지 같음(턴·Ti·지뢰 수 같음) |

- 시험 상대(RUSHT·CUTT·거울) 새 패 0, 인형 새 패 0, 예외 0, 시간 초과 0(부하 평균 13–16, 다른 에이전트와 같은 기계). 켜짐: 모든 HB5 판에서 `DL throw.raid walk` r9, `throw.siege spike` 첫 r55–59.
- 넣은 줄: `bots/v15/mapcfg.py` 끝 "v103 arm HB5". `upload_lint` 0, `params_lint` 위반 0. **올리지 않음**(메인이 mkup·안전 점검 뒤 올림).
- K5: hallands B 대 Clankers 0-18 → p(서버 6판 안에 우리 승 ≥ 1) = 0.35(충실 인형 0→12, clm71b 인형도 뒤집힘; 단 인형 판은 씨앗마다 같은 판이라 사실상 1–2개 표본).

### 4.2 hallands A HA5–HA11 — 받아들이지 않음

바탕 = 지금 `bots/v15`(v78 + HB5). HA 팔은 throw.raid 열쇠 하나에 두 자리를 담으므로 B 자리 항목은 HB5 그대로(`mk103.py`). 결과 `res_ha5.jsonl`.

| 칸 (씨앗) | 바탕 | HA5 (r8, 30마다, 4명, keep 150) |
|---|---|---|
| 충실 인형 clk68_hallands_A (1–12) | 0/1 (Ti 1,950 / 2,020) | 12/12 (r894 코어; 씨앗 6·10에 시간 초과 1턴씩, 부하 14–16) |
| 인형 clm70a (1) | L | W |
| 인형 clankers·merch·pan67 (1) | W·W·W | W·W·W |
| SPIKER·SENTRY (1–3, 7–12) | 3/3·3/3 | 9/9·9/9 |
| 거울 (1–12) | – | 12/12 |
| **RUSHT A (1–12)** | W (r833) | **0/12** (우리 코어 r204, Ti 250 / 1,030, 하베스터 4·컨베이어 21 잃음) |
| **CUTT A (1–12)** | W (씨앗 2·4) | **9/12** (씨앗 2·4·9 L, Ti 1,380 / 2,850) |

- r8 습격자 하나가 A 자리의 러시 수비를 무너뜨림(새 패 15). 늦춘 팔: HA6 (r60)·HA7 (r120)·HA8 (r200, keep 300)·HA9 (r60, keep 기본)·HA11 (r100, keep 기본)은 습격자를 **하나도 낳지 못함**(재고가 빌더 + keep을 넘지 않음) → 바탕과 판까지 같음(clk68 L, RUSHT W). HA10 (r30, keep 150)은 r31에 하나 낳고 RUSHT L(r275), clk68 L. 즉 A 자리에서 clk68을 이기는 것은 r8–9의 이른 습격자뿐이고, 그것은 RUSHT를 진다.
- 판정: 넣지 않음. 다음 후보(미시험): 러시 감지(적 빌더가 우리 쪽에 r8 전에 보이면 습격 끔) 조건부 r8 습격자 — 새 코드가 필요.

### 4.3 fano B FB5 — 받아들이지 않음

FB5 = 걷는 포위 습격자(r8, 30마다, 4명, keep 150), 자리 B (코어 (11,11) → 적 (3,3)). 결과 `res_fb5.jsonl`.

| 칸 (씨앗) | 바탕 | FB5 |
|---|---|---|
| 충실 인형 clk69_fano_B (1–12) | **W** (씨앗 1·2: r981·r965 코어, Ti 1,060 / 1,980) | **1/12** (씨앗 9만 W; Ti 160 / 3,290) |
| **RUSHT B (1–12)** | W (씨앗 1·2, r233) | **0/12** (Ti 1,770 / 2,310) |
| CUTT·거울 (1–12) | – | 12/12·12/12 |
| SPIKER (1–3, 7–12) | 0/3 | 9/9 |
| SENTRY (1–3, 7–12) | 0/3 | 0/9 |
| 인형 clankers·clkb69·clm70b·mer61·tf68·tf70 (1) | 모두 W | 모두 W |

- 판정: 넣지 않음(RUSHT 새 패 12, 충실 인형 W→L). 바탕 v78이 이미 로컬에서 clk69_fano_B를 이긴다(서버 fano B 대 Clankers 0-15와 어긋남 — 이 인형이 지금 판 앞에서 서버를 재현하지 못함: "해 없음, 이득 미증명"의 칸, docs/self-check-2026-12-01.md).
- hallands A와 같은 꼴: 작은 지도의 이른 습격자는 러시 수비를 깬다. hallands B에서만 통한 이유는 미확인(추론: B 자리 재고·러시 경로).

## K5 (지금까지)

| 칸 | 지금(서버) | p(서버 6판 안에 우리 승 ≥ 1) | 근거 |
|---|---|---|---|
| sognefjord 대 Clankers (C 올림) | A 0-9, B 0-15 | A 0.45, B 0.4 | 인형 둘 모두 C 승, F는 B 인형을 짐; v98·v99 근거에 맞가시 속도가 더해짐 |
| sognefjord 대 TF A | 0-? (b2425190 g1 패) | 0.25 | TF 인형 C 승 1판뿐 |
| hallands B 대 Clankers (HB5, 미확정) | 0-18 | 0.3 (짓기 끝나면) | 충실 인형 L→W, 판 수 적음 |
