# v100 짓기: senja 자리 A 대 TF — 착지 칸 지뢰를 제때, TF의 틈 막기를 보고만 (2026-12-01)

실험 폴더 `experiments/2026-12-01-v100-senja-a-tf/`. **올리지 않음**(메인 세션이 정함).

## 결과 한 줄

**아직 MAPCFG에 넣지 않음(활성 봇 동작 변화 0).** 코드(`post`·`spawn` 자리 선택지)는 커밋, 팔 P4는 `mk100.py`에만. 인형은 크게 이김(tf68 0/12 → 12/12), RUSHT·CUTT·거울 씨앗 1–4 뒤집힘 0, 그러나 SENTRY·SPIKER 꼴 봇에 W→L 7(아래 인계).

## 0. 문제 (v97에서 이어받음)

- 서버 senja 자리 A 대 TF **0–16**, 16판이 같은 판: TF는 r12 (22,13) 가시, r14 (23,13) 방벽, r16 (21,14) 발사대, r17 (25,13) 방벽으로 자기 쪽 틈을 막고 **r17·r20에 일꾼 둘을 (18,10)에 던진다**. 그 둘이 (18,9) r26, (24,3) r46, (19,0) r58 센티넬을 짓고 코어가 r156–164에 죽는다(`docs/build-v97-mine-doctrine-2026-12-01.md` 2절).
- v97 S4: 일꾼 0이 (18,10)에 r15 지뢰 → 첫 던짐 일꾼이 r17에 죽음, 코어 패 r165 → r1000 Ti 패. 그러나 일꾼 0을 열림에서 빼서 RUSHT 3/3·CUTT 2/3 새 패, 일꾼 1(S5)은 9/9 패 → 넣지 않음.

## 1. 해독: 왜 V75의 일꾼 1은 늦나 (로컬 V75 대 tf68 인형 씨앗 1 = 서버 r164 재현 r165, `paths.py`)

| 라운드 | V75 일꾼 1 (u370780532) | TF |
|---|---|---|
| r1 | (17,4)에서 태어남 | |
| r2–8 | (17,3)→(17,2)→(22,2): 코어(18–19,3–4)를 위로 돌아 감. 내 일꾼은 모르는 칸을 빈 칸으로 걷는다(`nav.walk_bfs` "Unknown tiles count as passable") — (22,4) 벽을 몰라 막힌 길 | |
| r8–11 | (22,2)↔(22,3) 제자리 | r12 (22,13) 가시 |
| r12–20 | (21,3)→(21,5)→(22,10): 일꾼 2의 컨베이어 줄(19–22,5)·(22,6–7) 뒤를 따라감 | r16 발사대, r17·r20 던짐 |
| r21–22 | (21,10)에서 발사대를 봄(antilau 모드), (21,9) 센티넬 | |

- (18,10)은 벽 x=16과 y8·y12–13 벽 띠 사이의 주머니(x17–23, y9–11) 안이다. 들어가는 길은 위로 (22,8)/(23,8), 아래로 틈 (22,12)/(23,12)뿐. 코어 곁 (17,4)에서 (18,10) 이웃 (19,10)까지 최단 14걸음(일꾼 2의 길과 겹침) → 막힘이 없어도 r15 도착, 여유 0.
- 링 칸 (20,5)에서는 10걸음((21,5)→(21,6)→(21,7)→(22,7)→(22,8..10)→(21,10)→(20,10)→(19,10)) → r11 도착(P4 tf68 씨앗 1 리플레이 그대로). (19,10)에서는 (22,13) 가시(r² 18)와 (21,14) 발사대(r² 20)가 보인다(일꾼 시야 r² 20, `_types.py`).
- **V75의 일꾼 1은 r1–r21에 아무것도 짓지 않는다**(tf68·RUSHT 판 모두 build_action 0, r20까지 같은 길). 그래서 이 일꾼의 길을 바꾸는 값은 작다 — 대신 비TF 판에서도 바뀌므로(게이트 전에 걸어야 제때 닿음) 모든 상대로 시험한다.

## 2. 넣은 것 (`land.mines` 자리 선택지 둘, senja 자리 A만)

| 파일 | 내용 |
|---|---|
| `bots/v15/landmine.py` | 자리 선택지 **`post`** `(waypoints, r_by, seal, land, r_hold, r_end[, first])` (`_post`): 땅 일꾼이 r_by까지 정해진 길목점을 따라 마지막 점(착지 칸 곁)으로 간다. 그동안 `seal` 칸에 적 방벽·포탑(가시·발사대 등)을 보면 켜짐(표시 `DL land.mines post seal=x,y`). 켜지면 `land` 칸에 지뢰, 없어질 때마다 다시(r_end까지), r_hold까지는 그 곁에서 기다림. 움직인 턴에도 곁이면 바로 깐다. 안 켜지면 r_by 뒤에 원래 목록 그대로. `first`가 참이면 r_hold까지 비어 있는 착지 칸이 antilau 센티넬보다 먼저(`post_first`). 자리 선택지 **`spawn`** `((번호, (x, y)), ...)` (`spawn_tile`): 코어가 그 번호의 일꾼을 그 링 칸에 낳음(비어 있을 때). |
| `bots/v15/builder.py` | 분기 "land"가 `lm_post_on`이면 `land.mines`가 꺼져도 돈다(antilau 모드가 r21에 끄기 때문). antilau 앞에 `post_first` 분기. |
| `bots/v15/core_unit.py` | `spawn`: `landmine.spawn_tile`이 칸을 주면 그 칸(링 고르기 뒤, 가시 사정거리 밖일 때). |
| `bots/v15/params.py` | `DL_COLOURS[("land.mines", "post")]`. |
| `bots/v15/mapcfg.py` | senja `land.mines` 자리 A 항목에 `{"post": (((21,7),(22,7),(22,10),(19,10)), 16, 틈 7칸, ((18,10),), 40, 1000, True), "spawn": ((1,(20,5)),(2,(18,5)))}`. 자리 B 항목 그대로. |

- 선택지가 없는 지도·자리는 코드 길이 닿지 않는다(`lm_post` None, `spawn_tile` None).
- 갈래(인형 tf68 씨앗 1): P1(일꾼 1 (20,5), 다시 깔기는 antilau 뒤) W 19,310/18,240 — 둘째 일꾼(r20) 살아 r157까지; P2(P1 + `first`) W 20,650/16,320, 두 일꾼 모두 r17·r20에 지뢰로 죽음; P3(일꾼 1 (20,4)) W 20,160/16,310; **P4(P2 + 일꾼 2를 V75의 (18,5)에)** W 22,020/16,320. P1–P3에서는 (17,4)가 비어 일꾼 2가 거기서 태어나 위로 돌아 (20,5)에 r13에야 닿음(V75 r6) — P4가 그것을 되돌린다.

## 3. 시험 (us W/L, 전 = 고치기 전 bots/v15 `v75`, 후 = P4)

| 상대 (senja 자리 A) | 전 | 후 | 짝 뒤집힘 |
|---|---|---|---|
| tf68 인형(충실: 전 r165 = 서버 r164), 씨앗 1–6 / 7–12 | 0/6 · 0/6 | **6/6 · 6/6** (Ti 차 −905 → +5,680) | L→W 12, W→L 0 |
| tfv54 인형(v54 TF), 1–6 / 7–8 | 2/6 · 1/2 | 6/6 · 2/2 | L→W 5 |
| 옛 TF 인형(v48), 1–2 | 0/2 (17,150/17,780) | 2/2 (17,990/11,780) | L→W 2 |
| clk68 인형, 1–6 / 7–12 | 4/6 · 1/6 | 6/6 · 6/6 | L→W 7 |
| cfd61 인형(충실 아님), 1–12 | 12/12 | 12/12 | 0 |
| RUSHT·CUTT·거울, 씨앗 1–4 | 4/4 · 4/4 · 0/4 | 4/4 · 4/4 · 0/4 | 0 |
| SPIKER 1–4 / 7–10 | 4/4 · 4/4 | 4/4 · 2/4 | W→L 2 |
| SENTRY 1–4 / 7–10 | 4/4 · 4/4 | 2/4 · 1/4 | **W→L 5** |

- 켜졌나(`postchk.py`, `res/marks.txt`): TF 인형 판 모두 `post` r13, (18,10) 지뢰 r13·r19·r22, TF 일꾼 r17·r20에 지뢰로 죽음; 우리 쪽 TF 건물 0개(전 11개), 우리 코어 HP 500 끝까지. RUSHT·CUTT·거울·SPIKER·SENTRY 씨앗 1: 켜짐 0(잘못 켜짐 0).
- SENTRY·SPIKER 패는 스위치가 켜지지 않은 판이다 → 원인은 게이트 전의 변화(일꾼 1을 (20,5)에 낳아 (19,10)까지 걸림, 일꾼 0·3의 첫 걸음이 몇 라운드 바뀜). SENTRY 씨앗 3: 전 r139 우리 분대가 코어 파괴, 후 SENTRY 던진 일꾼이 우리 쪽에 센티넬 (19,6) r75 → r1000 Ti 패. 혼돈성 갈라짐(같은 열림 차이로 SPIKER 씨앗 2는 오히려 Ti 13,070 대 640 승).
- 예외·Traceback·시간 초과 0(인형 96판 + 관문 판). `upload_lint` 0, `params_lint` 0. 병합 뒤 빌드로 tf68 씨앗 1 같은 판(22,020/16,320).

## 인계(handoff) — 2026-12-01 12:2x UTC, 사용량 한계로 중단

**된 것**
- v100 코드(커밋, MAPCFG 없으면 동작 같음): `landmine.py` `post`/`post_first`/`spawn_tile`, `builder.py` 분기 둘, `core_unit.py` spawn 고리, `params.py` 색. 팔 P4 = `experiments/2026-12-01-v100-senja-a-tf/mk100.py` ARMS["P4"].
- 결과는 위 3절 표(`res/pup_pair.txt`, `res/gate_a.jsonl`, `res/gate_arch712.txt`).
- **v100t (따로 커밋 `413c76f`, 혼자 올릴 수 있음)**: inari·varanger 재고 패(매치 b2425190, 우리 v76 자리 A). TF 자리 B 순서를 서버 리플레이에서 뽑고(`extract_sched.py` B, `make_data.py`), 붙지 않은 컨베이어 제거를 더하고(inari 6개), **한 라운드의 걸음을 제거보다 앞에 두는 고침**(varanger 일꾼 4 r986–988: 뽑힌 순서대로면 (19,33)에서 멈춰 하베스터 24/재고 452). 후보 둘씩 빈 봇 상대 로컬 튜플(`res/ev.txt`): inari A·B 75,310/50/**73,253**(v93 73,240), varanger A·B 64,440/27/**248**(v93 236) = 서버 TF 숫자. `bots/v15/race_sched_v100t.py` + `race_sched.py` 읽기 두 줄. `upload_lint` 0·`params_lint` 0(ar4 빌드).

**반쯤 된 것**
- v100t 안전 관문(inari·varanger 두 자리 × RUSHT·CUTT·거울, 씨앗 1)이 돌던 중 끊김: 결과 파일 `experiments/2026-12-01-v100t-tf-seatb/res/safety.jsonl`(일부일 수 있음). 다른 지도 같음 확인은 아직.
- v100 batch.sh의 남은 단계(gate senja A 5–6, 7–12, senja B, 다른 지도 같음)는 끝나지 않았을 수 있다: `res/gate_a*.jsonl`, `gate_b.jsonl`, `gate_other.jsonl`.

**다음 할 일(명령, 레포 뿌리, S = 스크래치)**
1. v100t 안전: `python3 -I bots/arch/mk.py $S/b0 --src <v100t 직전 커밋의 bots/v15>`(또는 `git stash` 없이 `git worktree`로 `413c76f^`), `python3 -I bots/arch/mk.py $S/b1`; `python3 -I tools/gate.py --us base=$S/b0/v75 --us var=$S/b1/v75 --opp rusht=$S/b1/rusht --opp cutt=$S/b1/cutt --opp mirror=base --cells inari:A,inari:B,varanger:A,varanger:B --seeds 1-2 --par 4 --out experiments/2026-12-01-v100t-tf-seatb/res/safety.jsonl --scratch $S/g7` 그리고 `--cells fano:A,senja:B,dovre:A --opp rusht=... --seeds 1-1`로 다른 지도 같음. 기대: 거울 판 재고 승으로 바뀜, RUSHT·CUTT W→L 0.
2. v100 senja: SENTRY·SPIKER W→L 7 때문에 지금은 넣지 않음. 길 두 가지: (a) 받아들임 — 꼴 봇은 senja A에서 충실도 미확인이고, 서버 0–16의 TF 칸과 Clankers 6–6 칸이 인형에서 크게 이김(메인 세션 판단); (b) 게이트 전 변화를 줄임 — 일꾼 1을 V75 칸 (17,4)에 두고 (16,4)→(16,6)→y6 길로 r17 도착(둘째 던짐 r20만 잡음, P1n 꼴) 또는 SENTRY 판에서 무엇이 바뀌는지 `paths.py`로 먼저 보기. 넣을 때: `python3 -I experiments/2026-12-01-v100-senja-a-tf/mk100.py --write P4`.
3. K5(넣을 경우): senja A 대 TF 서버 6판 안 1승 이상 **0.6**(충실 인형 12/12, 서버 TF는 v60–v68 16판 같은 판 = 대본; 위험: TF가 일꾼 죽음에 반응해 다르게 던지면 r40 뒤에는 지뢰만 다시 깔고 기다리지 않음). senja A 대 Clankers(6–6): 0.3(clk68 인형 +7, 충실도 미확인).


## 명령 (레포 뿌리, S = 스크래치, E = experiments/2026-12-01-v100-senja-a-tf)

```
python3 -I bots/arch/mk.py $S/ar                                  # 고치기 전 bots/v15 → $S/ar/v75 (base), rusht, cutt, spiker, sentry
python3 -I bots/arch/mk.py $S/ar2; python3 -I $E/mk100.py $S/ar2/v75 $S/ar P4     # 고친 코드 + 팔
bash $E/batch.sh $S 4                                             # 인형 씨앗 1–12, gate senja A 1–6 / 7–12, senja B, 다른 지도
python3 -I $E/postchk.py REPLAY ...                               # 스위치 표시·(18,10) 지뢰·터진 라운드
```

## 인계 뒤 끝난 판 (batch.sh 마지막 단계, 12-01)

- senja A 관문 씨앗 1–6(`res/gate_a.txt`): RUSHT·CUTT·거울 뒤집힘 0, SPIKER W→L 1, SENTRY W→L 4. 새 씨앗 7–12(`res/gate_a712.txt`): RUSHT·CUTT·거울 뒤집힘 0.
- senja 자리 B(RUSHT·CUTT·거울 씨앗 1–2) 6/6, 다른 지도(hallands A, tjorn B, aland A, andoya B, fano A, samso B 대 RUSHT 씨앗 1) 6/6: 승자·라운드·Ti까지 같음.
- 오류: 우리 Traceback 0·시간 초과 0(상대 SENTRY 시간 초과 2턴, 기계 부하).
- v100t 안전(`experiments/2026-12-01-v100t-tf-seatb/res/safety.txt`, 씨앗 1): inari·varanger 두 자리 RUSHT 4/4·CUTT 4/4 그대로, 거울 2/4 → 4/4(재고 승), 오류 0.
- 결론 그대로: v100은 RUSHT·CUTT·거울·인형 새 패 0이나 SENTRY·SPIKER 꼴 봇 W→L(합 씨앗 1–10에서 SENTRY 7, SPIKER 3) — 넣을지는 메인 세션 판단.
