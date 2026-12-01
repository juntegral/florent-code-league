# v92 짓기: 막힌 지도 oresund (+ v93: inari·varanger 재고 패 고침) (2026-12-01)

올리지 않음. 커밋 둘로 나눴다(따로 올릴 수 있음).

- **v92 (oresund)** `5c4fbcc`: `bots/v15/race_sched_v92.py`(v83의 TF 순서 그대로, src 표시와 `mark_done`)와 `race_sched.py`의 읽기 두 줄·표시 네 줄. **oresund 동작 변화 0** — 표시(`race-done oresund b<k> r<round>`)만 더함. `mkup.py --src bots/v15`의 v75 hash `df757a8dbcf1b618`.
- **v93 (inari·varanger)** `26b603d`: `bots/v15/race_sched_v93.py`(TF의 서버 v70–v71 순서, 두 자리)와 읽기 두 줄. **동작 변화 1개**(두 지도 두 자리 경주 순서 교체). v75 hash `d6ea6c31d97f7d75`(v92+v93). `race_sched.py`에서 v92 줄 다음에 붙어 있어 글자로는 v92 위에 쌓였지만, 동작은 서로 다른 지도라 독립이다.

## 결과 한 줄

- **oresund: 서버 TF 순서는 바뀌지 않았고(v63–v69 16판 모두 같은 ops, 같은 끝 숫자), 25,340 / 8 / 214가 어느 팀도 넘지 못한 천장이다. 넘는 순서를 찾지 못했다** → TF와는 계속 동전. 다른 팀은 모두 우리보다 낮다.
- **inari·varanger: TF가 v70 무렵 또 바꿨다**(모은 Ti·하베스터 같고 재고 +4 / +5). 새 순서를 두 자리에 넣어 **로컬에서 TF 서버 숫자와 세 기준 모두 같아짐**(재고 패 → 동전). 재고를 TF보다 늘리는 길은 찾지 못했다.

## 1. oresund 서버 판 (`ops/scoreboard_rows.jsonl`, 지도 oresund, 리플레이 322판 해독)

| | 모은 Ti | 하베스터 | 재고 Ti | 출처 |
|---|---|---|---|---|
| 우리 (v63–v69 서버, 그리고 v92 로컬 두 자리) | 25,340 | 8 | 214 | 서버 16판 + 로컬 |
| TF (서버 v63–v69, 16판 모두) | 25,340 | 8 | 214 | 8승 8패 모두 `coinflip` |
| Coreflood · Cookie SE · Merch Trader (최고 판) | 25,330 | 8 | 231 | 서버 |
| Fable Maximus | 25,320 | 8 | 45 | 서버 |
| Erebus · EMPEROR Tung | 25,100 | 10 | 111 | 서버 |
| Pantheon | 25,070 | 10 | 133 | 서버 |
| Clankers | 24,790 | 8 | 160 | 서버 |

- TF의 가장 새 oresund 판(e9ee51c9 g7, 우리 v69)에서 `extract_sched.py` + `make_data.py`로 뽑은 순서는 `race_sched_v83`의 자리 A 순서와 **ops·소환·죽음이 모두 같다**. 12-01 02:35–02:50Z의 TF 변화는 inari·varanger에만 걸렸다(oresund 끝 숫자도 v63 전후 같음).
- 판정이 하베스터(둘째 기준)로 가는 팀(Erebus 10개)은 모은 Ti에서 240 진다.

## 2. oresund를 넘으려던 시도 (모두 빈 봇 상대, `experiments/2026-12-01-v92-oresund/`)

경제의 꼴(재현으로 확인): 펄스(일꾼 1이 (1,15) 하베스터를 r230–993 매 라운드 부수고 다시 지음, 값 36 = floor(20×1.84), 지을 때마다 첫 묶음 10이 곧바로 나옴)가 재고를 거의 다 쓴다. 재고는 r993 펄스 뒤 24가 바닥이고, 끝 재고 214는 **r994–999에 들어오는 Ti**(그때 지은 펄스는 코어에 못 닿음)다.

- **펄스 꼬리**(`probe92.py`): 끝 994 → 25,340 / 8 / 178, 995 → … / 142(늦은 펄스는 닿지 않고 돈만 씀). 시작 229 → 25,270 / 8 / 108, 228 → 25,230(중간에 돈이 모자라 펄스가 빠짐). 즉 Ti가 묶인 경주다.
- **여러 변이를 한꺼번에**(`opt92.py`, 240개, 2–4개 변이 동시: 수 하나 −2..+1, 꼬리 ±2, 소환 −2..+3, 죽음 ±2, 펄스 시작 ±2; 목적 세 기준 사전식): 25,340 / 8 / 214를 넘는 것 **0**. 같은 것 32개, 다음은 25,330 / 8 / 240(모은 Ti −10과 재고 +26을 바꿈 — 첫 기준에서 짐).
- **끝판 Voltium 하베스터(둘째 기준)**(`late.py` 꼴, 늦은 일꾼을 r984–987에 (5,8)에서 내어 (11,8)에서 (12,8)·(11,9)·(11,10)에 짓기): 25,240–25,270으로 **모은 Ti −70 … −100**. 일꾼 값 56에 축척 +20%(펄스마다 +4)가 붙어 마지막 펄스들이 굶는다. 펄스꾼은 (2,15)라 가장 가까운 빈 Voltium까지 11걸음, 코어 소환 칸에서 6걸음이다(v74 문서와 같음).
- **펄스 자리를 Voltium 옆으로 옮기기**(추론, 시험 안 함): (9,9)·(9,10)의 줄은 (5,10)에서 하베스터 넷(라운드당 1묶음, 컨베이어 한 칸 1묶음 상한)으로 이미 꽉 차 있고, 따로 줄을 깔면 컨베이어 +3%로 펄스 값이 37이 되어 763 Ti를 잃는다. 컨베이어 29개는 하베스터 8개를 코어에 잇는 최소 수(맨해튼 거리로 셈)라 축척을 내릴 여유도 없다.
- **막판 컨베이어 부수기**(v93에서 TF가 inari에 쓴 수, 아래 4절): oresund에서는 끝에 살아 있는 일꾼이 펄스꾼 하나이고, 그 옆 건물은 펄스 줄 (2,14)뿐이라 해당 없음.
- **구덩이 너머 사격**(다른 에이전트, `docs/mapclass-2026-12-01.md` "막힌 지도"): 보초는 x=12/17 가장자리 Voltium 칸의 같은 열만 닿고, TF도 우리도 거기 짓지 않으므로 지렛대 없음. 짓지 않았다.
- 상대가 우리 경주를 건드릴 수 없음: 걸음 불가, 던지기 불가(구덩이 4 > 2), 우리 건물은 x ≤ 9라 상대 쪽(x ≥ 17) 보초 r² 32 밖. 경주 순서의 `enemy` 떨굼(일꾼 r² 20, 코어 r² 36)도 닿지 않는다. 그래서 두 자리 경주 순서 = 1000라운드 전체 하드코딩이다.

## 3. v92 시험 (전 `up0/v75` = 지금 `bots/v15` 직전, 후 `up1/v75`)

- `safety92.py`: oresund 거울(전판)·RUSHT·CUTT 두 자리 시드 1–6(36판) + fano·senja·dovre 대 RUSHT 두 자리 시드 1(6판), 전·후 같은 판 42쌍: **승자·라운드·세 숫자 모두 같음 42/42**. 거울은 25,340 / 8 / 214 대 같음(동전 6:6), RUSHT·CUTT 24전승. 예외·Traceback·시간 초과 0.
- 관문 인형(`gauntlet/run.py`, v83 인형 `tf`·`tfo`·`clankers`·`coreflood`, 두 자리 시드 1–6): **48/48 승**(진 칸 0). 인형은 TF 24,960·옛 TF 24,980으로 서버보다 낮다(관문 README의 알려진 결함) — 그래서 TF 판정은 1절의 서버 숫자로 한다.
- 표시: 리플레이에 `race-done oresund b0 r13`, `b3 r20`, `b2 r23`, `b1 r993`(마지막 펄스) — `decode.overlays`로 확인(`decode()`의 stdout 200건 상한에서는 앞의 것만 보임).
- `tools/upload_lint.py` 0건, `tools/params_lint.py` 0 위반.

## 4. v93: inari·varanger 재고 패 (서버 v70–v71, 우리 자리 B, 4판 + 같은 꼴 3판)

| 지도 | 판 | 우리 B (서버) | TF A (서버) | 판정 |
|---|---|---|---|---|
| inari | 3da65e98 g5, fe309192 g7, 2de7f478 g1, c632af82 g3 | 75,310 / 50 / 73,236 | 75,310 / 50 / **73,240** | `titanium_stored` 패 |
| varanger | 3da65e98 g6, 2de7f478 g2, c632af82 g4 | 64,440 / 27 / 231 | 64,440 / 27 / **236** | `titanium_stored` 패 |

- 원인: **TF가 또 바꿨다**(우리 숫자는 v90 로컬 값 그대로, 자리 차이 아님 — 우리 두 자리 로컬 숫자가 같음). TF 자리 A 순서를 뽑아 v90 순서와 견줌:
  - inari: 일꾼 4가 r272에 죽지 않고 살아 (16,9)–(16,11) 하베스터를 r129–133에 지으며 다른 길로 가고, 끝에 r983–992 걸어 돌아오며 쓸모없어진 컨베이어 11개를 부수고(119 → 109) r997·r999에 하베스터 둘을 짓는다(48 → 50). 컨베이어 −11%라 마지막 하베스터가 싸다.
  - varanger: 일꾼 1·2·3의 r27–45, r69–73 짓기 순서가 몇 라운드씩 바뀜(스플리터를 먼저). 재고 +5가 r988부터 끝까지 그대로.
- **`extract_sched.py`의 빠뜨림**: inari에서 TF의 컨베이어 제거 11개 중 6개(r984 (6,22), r989 (9,18)·(8,19), r990 (10,18), r991 (11,18), r992 (12,18))가 뽑힌 순서에 없었다(그대로 두면 컨베이어 115, 재고 73,238). `mk93.py`가 서버 리플레이의 `remove` 사건 중 "d" 수가 없는 것을 그 라운드 시작에 옆에 선 일꾼에게 붙인다(inari 6개, varanger 0개).
- 고침: `race_sched_v93.py` = TF 자리 A 순서 + 점대칭 거울(자리 B; `mk90.py`의 `mirror_seat`과 같은 식). varanger `race.die_now`는 v90 그대로.

| 지도·자리 | 전 (v90 순서) | 후 (v93) | 서버 TF |
|---|---|---|---|
| inari A | 75,310 / 50 / 73,236 | 75,310 / 50 / 73,240 | 75,310 / 50 / 73,240 |
| inari B | 75,310 / 50 / 73,236 | 75,310 / 50 / 73,240 | (자리 A의 거울) |
| varanger A | 64,440 / 27 / 231 | 64,440 / 27 / 236 | 64,440 / 27 / 236 |
| varanger B | 64,440 / 27 / 231 | 64,440 / 27 / 236 | (자리 A의 거울) |

(빈 봇 상대 로컬, `ev93.py` 꼴; 경주는 상대와 닿지 않으므로 서버 숫자를 그대로 낸다.)

- **TF를 넘으려던 시도**(`srch93.py`): r960–999에 살아 있는 경주 일꾼 옆의 컨베이어·스플리터를 하나씩 더 부숨. inari 후보 1개(이미 TF가 r983에 부수는 (7,22)를 r960에) → 75,260(−50). varanger 후보 6개 → 모두 모은 Ti −20 … −70(펄스·하베스터 줄). 넘는 것 0. 더 멀리 돌아가 부수는 길은 시험하지 않았다(미확인).
- 시험: 아래 5절.

## 5. v93 시험 (전 `up1/v75`, 후 `up2/v75`)

- `safety93.py`(`res_safety.jsonl`, `summ93.py`): inari·varanger × 거울(전판 V75)·RUSHT·CUTT × 두 자리 × 시드 1–3(36쌍) + fano·senja·dovre 대 RUSHT 두 자리 시드 1(6쌍).
  - **W→L 0.** 거울은 동전(전) → 12/12 재고 승(73,240 대 73,236, 236 대 231). RUSHT·CUTT 24/24 승 그대로(우리 재고 숫자만 바뀜).
  - 다른 지도 6쌍: 승자·라운드·세 숫자 모두 같음.
  - 예외·Traceback·시간 초과 0.
- 관문 인형(시드 1–3, 두 지도 두 자리): v83 인형 `tf`·`tfo`·`clankers`·`coreflood` **48/48 승**, v90 인형 `tfn` **12/12 승**. 인형 TF들은 서버보다 낮아(예: `tf` inari 75,280) 새 TF 판정의 근거가 아니다 — 근거는 4절의 정확한 숫자다.
- `tools/upload_lint.py` 0건, `tools/params_lint.py` 0 위반(`up2/v75`).

## 6. 올려도 되나, K5 예측

- v92(oresund): 동작이 같으므로 올리는 이득은 표시뿐이다. v93과 함께 올리면 된다.
- v93: 새 TF 상대 inari·varanger 자리 B의 확정 패 → 동전(서버 숫자가 같아짐). 자리 A는 서버 판이 아직 없지만 로컬 숫자가 같다.
- **K5 예측(판당 이길 확률)**:
  - oresund 대 TF: **0.48**(동전 0.5, TF가 다시 한 수를 올리면 진다 — TF는 11-30부터 이틀에 세 번 바꿨지만 oresund는 그동안 그대로).
  - oresund 대 다른 팀: **0.95**(Coreflood·Cookie·Merch 25,330 < 25,340으로 확정 승, 그들이 TF 순서를 베끼면 동전).
  - inari·varanger 대 TF(v71 순서): **0.45**(동전에서, TF의 잦은 변경을 뺌). 고치기 전은 0.
  - inari·varanger 대 다른 팀: v90과 같음(Clankers·Coreflood 인형 전승).

## 다시 돌리기

```
S=<스크래치>; R=<리플레이 폴더>; E2=experiments/2026-12-01-v92-oresund; E3=experiments/2026-12-01-v93-tf-stored
python3 -I experiments/2026-11-29-v61-race/extract_sched.py $R/e9ee51c9.._game_7.replay26 A $S/tf69_B.json      # oresund, TF 순서 견주기
python3 -I $E2/mk92.py
python3 -I experiments/2026-11-29-v37/mkup.py $S/up1 --src bots/v15
python3 -I $E2/probe92.py $S/up0/v75 $S/ev                         # 꼬리 변이
python3 -I $E2/opt92.py $S/up0/v75 $S/opt $S/opt1.jsonl 240 92     # 여러 변이 동시
python3 -I $E2/safety92.py $S/safe.jsonl $S/rep $S/up0/v75 $S/up0 $S/up0/v75 $S/up1/v75 --par 4
python3 -I experiments/2026-11-30-gauntlet/run.py $S/up1 v75 $S/g --base v75 --maps oresund --seeds 1 2 3 4 5 6 --pupdir experiments/2026-12-01-v83-tf-races/puppets
python3 -I experiments/2026-11-29-v61-race/extract_sched.py $R/3da65e98.._game_5.replay26 A $S/ex/inari_A_tf71.json   # g6: varanger
python3 -I experiments/2026-11-29-v61-race/make_data.py $S/ex/inari_A_tf71_data.py inari:$S/ex/inari_A_tf71.json
python3 -I $E3/mk93.py inari:$S/ex/inari_A_tf71_data.py:$R/3da65e98.._game_5.replay26:A varanger:$S/ex/varanger_A_tf71_data.py:$R/3da65e98.._game_6.replay26:A
python3 -I $E3/srch93.py $S/up2/v75 $S/s93i inari $S/srch_inari.jsonl 960
python3 -I $E3/safety93.py $S/safe93.jsonl $S/rep93 $S/up1/v75 $S/up1 $S/up1/v75 $S/up2/v75 --par 4
python3 -I experiments/2026-11-30-gauntlet/run.py $S/up2 v75 $S/g93 --base v75 --maps inari varanger --seeds 1 2 3 --pupdir experiments/2026-12-01-v83-tf-races/puppets
```
