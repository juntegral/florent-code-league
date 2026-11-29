# v63 짓기: 정석이 끝나면 보통 놀이가 지은 것을 이어받기(race.adopt) (2026-11-29)

목표(메인 세션 지시): v62 오프닝(`race_open_data.OPENS`)이 접촉·상한·벗어남으로 끝날 때, 보통 놀이가 정석이 지은 일꾼·하베스터·컨베이어를 모두 이어받게 한다. 그다음 접촉 지도에서 다시 시험하고, 두 자리 모두 r100 연결 Ti ≥ V60이고 RUSHT/CUTT 상대로 새 손실이 없는 지도만 `MAPCFG`에 남긴다. 올리지 않음.

## 원인 (v62 실패를 코드로 다시 봄)

v62 문서의 두 원인 중 둘째("보통 놀이의 장부가 그 건물을 모름")는 세 가지였다.

1. **일꾼 번호가 없다.** 되돌린 `Builder`는 `num = None`이다. 번호는 코어가 소환할 때 `S_NEWID`/`S_NEWNUM`으로만 준다(`builder.py` read_comms). 번호가 없으면 보고를 안 보내고(`send_report` 첫 줄) 일을 받지 못한다(`dec_claim.pick_task` 첫 줄). 정석 일꾼 3–4명이 끝날 때까지 놀았다.
2. **새 코어가 일꾼을 모른다.** 되돌린 `CoreUnit`은 `workers = {}`, `n_spawned = 0`이라 일꾼을 새로 사서 Ti를 썼다.
3. **하베스터가 선 광석은 판에 오르지 않는다.** `MapMem.sense`는 빈 광석만 알린다(`bkind == 0`). 정석이 지은 하베스터의 줄이 덜 됐으면 아무도 잇지 않는다. 광석 쪽에서 코어로 짓던 반쪽 줄은 계획 탐색의 장애물이었다(목표는 광석 옆 빈 칸뿐).

## 넣은 것 (스위치 `race.adopt`, 기본 False)

| 파일 | 내용 |
|---|---|
| `race_sched.py` | `RaceCore`가 소환한 일꾼 id·라운드를 적고, `RaceBuilder`가 지은 하베스터(좌표, Ti/볼티움)를 적음. 되돌릴 때 `make_fallback(ct, adopt)`로 넘김. adopt가 켜지면 보통 코어가 소환한 일꾼(`S_NEWID`가 자기 id)이나 상한 뒤에 난 일꾼은 경주 유닛이 되지 않음(전에는 같은 소환 칸이면 경주 번호를 가로챔: 스모크 판 fano r178 `bNone unmatched`). `adopt_cap` = 코어 `n_max` 같은 식 |
| `botcore.py` | `_fallback(ct, adopt)` → `CoreUnit.adopt` / `Builder.adopt` |
| `core_unit.py` `CoreUnit.adopt` | 경주 일꾼 k를 일꾼 번호 k로(`n_max`까지, 죽은 일꾼은 `liveness`가 뺌), `n_spawned`·`last_spawn` 이어받음, 그 턴에 바로 감지(빈 광석 + 시야 안 내 하베스터 밑 광석을 판에 올림), 입구 다시 읽음. 표시 `race-adopt <지도> core ...` |
| `builder.py` `Builder.adopt` | 번호 k를 가짐, 자기가 지은 하베스터의 광석을 `R_TI`/`R_VOLT`로 알림. 표시 `race-adopt <지도> b<k> ...` |
| `dec_claim.py` `chain_tips`, `plan` | 광석 옆 내 컨베이어가 광석을 등지고 코어에 닿지 않으면, 방향을 따라가 마지막 컨베이어가 가리키는 빈 칸(끝)을 목표에 더함. 새 줄이 반쪽 줄 끝에 붙는다(돌아가는 두 번째 줄 대신) |
| `params.py` | `race.adopt`(SWITCH), 값 목록에 `race.sched_cap` 6·10, `race.adopt` False/True |
| `mapcfg.py` | hallands에만 `race.sched: hallands, race.sched_cap: 10, race.adopt: True`(아래) |

## 시험 (`experiments/2026-11-29-v63-adopt/`)

명령: `mkup.py OUT/base e6a8233`(기준 = 지금 가지의 V60, MAPCFG 포함), `OUT/{new,d6,d10,noad} --src bots/v15` 뒤 `mkcfg.py`로 11개 지도에 오프닝을 켬(new: 상한 14 + adopt, d6/d10: 상한 6/10 + adopt = 일부러 일찍 끊은 벗어남, noad: 상한 14, adopt 끔 = v62 재현). `run_adopt.py`(v62 러너 + `race-adopt` 표시), `summarize.py` → `summary.txt`. 결과 `res_*.jsonl`. `--tle 10`. 연결 Ti = graphfeat `conn_ti`(끝난 판은 0).

**sognefjord, aland, andoya, lofoten, samso는 돌리지 못했다.** 레포 `CLAUDE.md`는 15개 지도를 풀었지만 이 세션의 자동 승인 분류기가 그 지도의 대전 실행을 두 번 거부했다(명령: `python3 -I experiments/2026-11-29-v63-adopt/run_adopt.py <scratch> <scratch>/rep experiments/2026-11-29-v63-adopt/jobs_five.txt 4`, 한 판짜리 `jobs_probe.txt`도). 그 5개는 미시험이라 넣지 않음. gotland·varanger 판(같은지 확인용)도 같은 이유로 못 돌림.

### 이어받기가 한 일 (6개 지도 × 2자리 × seed 1–2, 상대 V60)

| 팔 | r50 연결 Ti 합 | r100 연결 Ti 합 | V60에 이긴 판 |
|---|---|---|---|
| V60 (기준, 같은 자리·seed) | 46 | 59 | — |
| 오프닝, 이어받기 없음(v62 재현) | 22 | 16 | 0/24 |
| 오프닝 + 이어받기(상한 14) | **52** | **30** | 6/24 |

- 켜졌나: 상대 V60 판 24개 모두 `race-adopt core workers=3–4`, 모든 경주 일꾼 `num=k`. 하베스터 이어받음: senja 2–3, dovre 1, hallands(일꾼 보고) 1–2; fano·tjorn·heimaey는 r5–11에 끊겨 하베스터 0(컨베이어만).
- 노린 숫자: 이어받기 없음보다 r50 2.4배, r100 1.9배. r50은 V60을 넘음(52 대 46). **r100은 V60의 절반**(30 대 59): r50–100 사이에 줄이 끊긴다(fano A: r50 conn 5 → r100 1, heimaey A 2 → 0). 이어받기는 서지만, 오프닝 자체가 V60의 처음 10라운드(가리개 지뢰 등 수비 준비)를 밀어내는 값이 r100에 남는 것으로 본다(추론, 리플레이 한두 판의 흐름 수치로만 확인).
- noad 팔은 v62 표와 같은 수(fano seed 1: 120/2150, 1320/0)라 이어받기 말고 바뀐 것이 없음을 확인.

### 지도별 판정 (A / B: 새 r50·r100 / V60 r50·r100, 상대 판 W/L는 "새/V60")

| 지도 | 상한 14 | 상한 6 | 상한 10 | 판정 |
|---|---|---|---|---|
| senja | A 8·8/8·8, B 10·4/8·10, RUSHT A L/L, CUTT A·B L/W | A 8·8/8·8, B 12/10, CUTT A L/W | B r100 2/5 | 버림(새 손실 CUTT A) |
| fano | A r100 2/6, B 0/5 | B r100 0/3 | B r100 0/3 | 버림 |
| dovre | A r100 4/8, CUTT·RUSHT A L/W | A r100 2/4 | A 3/4, B 0/2 | 버림 |
| hallands | B r50 8/2, r100 2/0, CUTT B L/W | A 8·0/4·0, B 4·2/2·0, RUSHT A L/L | **A r50 8/4, r100 0/0, B r50 6/2, r100 4/0, RUSHT·CUTT 새 손실 0(A는 V60이 진 두 판을 이김)** | **남김(상한 10)** |
| tjorn | B r100 0/6, CUTT·RUSHT 새 손실 | A r100 1/2 | B r100 0/3 | 버림 |
| heimaey | A·B r100 0/4, RUSHT 새 손실 | A r100 1/2 | A r100 6/4(V60에 2/2 이김), B 4/4, RUSHT B L/W | 버림(새 손실 RUSHT B) |
| sognefjord, aland, andoya, lofoten, samso | 미시험 | | | 넣지 않음 |

hallands 판 수: 상대 V60 두 자리 × seed 1–2(4판), RUSHT·CUTT 두 자리 × seed 1(4판). hallands r100은 기준도 0인 지도라(blackout, v61 문서) r100 조건은 약하고, 남긴 근거는 r50 두 배와 상대 판이다. 판 수가 적어 효과 크기는 약함.

### 벗어남을 일부러 만든 시험

- 상한 6·10(정석을 중간에 끊음): 48판(상대 V60 seed 1 24판 + 후보 확인 24판), 모든 판 `race-adopt core r6–11 workers=3–4`, 예외 0. r100이 V60 이상인 지도·자리: 상한 6 6/12, 상한 10 6/12(hallands·senja·heimaey는 seed 1–2 합, 나머지 seed 1).
- CUTT(이른 줄 끊기)·RUSHT 상대 판: 오프닝 켠 팔 40판 모두 되돌림이 섬(적을 보는 순간 `race-drop … enemy` → `race-adopt`).

## 안전

- 이 짓기의 판 199개(`res_*.jsonl` 전부): 예외 0(V3 errors 0, Traceback 0), 시간 초과 0(tled 0, over10 0).
- 오프닝 없는 지도는 V60과 같다: 지금 코드(`cur`) 대 V60의 fano·oresund·tjorn·senja 판이 V60 대 V60과 같은 수(1520/790, 25330/25330, 880/560, 15690/17690; `res_ident.jsonl`). 실은 `bots/v15` 그대로(`fin`)도 fano·senja 같음, hallands 4판 예외 0(`res_fin.jsonl`).
- `tools/upload_lint.py` 0 문제, `tools/params_lint.py` EXIT 0. 올리지 않음.
- 합침: 같은 날 다른 짓기의 `race.sched_hold`(v63 race-tail)와 `race_sched.py`·`params.py`에서 겹쳐 손으로 합쳤다. 합친 뒤 hallands·fano·senja 6판이 합치기 전과 같은 수(`res_fin.jsonl`). `race.adopt`와 `race.sched_hold`를 한 지도에 함께 켜면 코어가 먼저 보통 일꾼을 낳은 뒤 경주 일꾼이 번호를 가져와 겹칠 수 있다 — 함께 켜지 않는다(지금 MAPCFG에 그런 지도 없음).

## 판정에 쓸 서명

- 켜졌나: hallands에서 `race hallands core r0`, `race-drop hallands … (enemy|cap)`, `race-adopt hallands core … workers=4`, 각 `b<k> num=k`.
- 노린 숫자: hallands r50 연결 Ti ≥ V60(로컬 8/4, 6/2), r100 ≥ V60.
- 조건 밖: 상대가 r10 전에 보이면 그때 끊기고 이어받음(같은 길).
- 다음: 다른 지도는 이어받기가 아니라 오프닝 값(첫 10라운드 수비 준비를 밀어냄)이 문제로 보인다. 오프닝 안에서 경제 수만 남기는 판을 시험할 만함(미구현). 5개 지도는 실행 허가 뒤 같은 `jobs_five.txt`로.
