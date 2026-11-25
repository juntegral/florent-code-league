# R3 그림자 스위치 `line.relay="shadow"` 짓기의 확인 (2026-11-25)

설계 노트: `docs/build-r3shadow-2026-11-25.md`. 근거: `docs/selection-argument-9.md` §14.5–§14.7(§14.7 8: 행동을 바꾸지 않는 그림자 스위치를 먼저 짓고 69판 재현에서 센다). 스위치는 SHIP3D에서 꺼져 있다(`line.relay` False). 서버에 올리거나 보낸 판은 없다. 리플레이, 그림자 로그(stderr의 `R3S` 줄), 나무는 레포 밖(스크래치 `r3s/`, `r3shadow/`)에 있다. 판정(적중·빗나감, 예측)은 이 폴더가 하지 않는다. 금지 맵과 따로 둔 판은 실행기가 거른다(`rungames15.py` `refused`, `common.load()`의 holdout 검사, `run69.py`의 assert).

## 1. 나무와 입구

- 바탕 `$S/base` = `bots/v15` at 2273e11(이 짓기 전), 입구 `id_mark`(SHIP3D+MARK).
- 후보 `$S/cand` = 이 짓기의 `bots/v15`(tree sha256 앞 16자리 334c7d180c45571b), 입구 `id_mark`(SHIP3D+MARK, `line.relay` False), `id_r3s`(SHIP3D+RELAY_SHADOW+MARK). 두 나무 모두 `cpu.soft_us` 10⁹(mkbots).
- 올림 꼴 폴더 `$U/{r3s, off}` = `mkfolders.py`(r3s = SHIP3D, RELAY_SHADOW, MARK; off = SHIP3D, MARK; `cpu.soft_us`는 올린 판처럼 5000).

## 2. 같음 (`identity_*.txt`, `cpu.txt`)

상대 넷(v4d, spike_raider, early_sentinel, siege_drain) × 맵 여섯 × 두 자리, seed 1, `--tle 0`.

| 짝 | 같음 | 나쁜 실행 | 시간 끊김 |
|---|---|---|---|
| 끔(이 짓기 `id_mark`) 대 바탕(2273e11 `id_mark`) | 48/48 | 0 | 0 |
| 그림자 켬(`id_r3s`) 대 끔(`id_mark`) | 48/48 | 0 | 0 |

- 우리 쪽 유닛 턴 최대 µs(로컬 부하가 섞인 수): 바탕 1,913, 끔 2,757, 그림자 3,309. 판마다 그림자 − 끔은 최소 −1,480, 중앙 +37, 최대 +2,253(v4d tjorn 자리 A).

## 3. 69판 재현 (`run69_log.txt`, `runs_r3s/`)

논증 8의 v15 서버 판 70 가운데 바탕이 재현하는 69판(70번째 `8b59d180…_game_4`는 baserepro처럼 뺌). 상대 기록 인형, 서버 자리, 그 판의 mapSeed, `--tle 10`, 올림 꼴 그림자 폴더(`cpu.soft_us` 5000). **fidelity first_divergence null 69/69**, 트레이스백 0. 곧 그림자를 켜도 로컬 판이 서버 판과 같다. 그래서 모든 그림자 줄은 서버 판에서 봇이 알고 정했을 것과 같다.

## 4. 세기 (`counts.md`, `out_r3s.json.gz`)

참값은 r−1 스냅숏(턴 r에 빌더가 보는 상태)이다. 자세한 표와 줄마다의 fire는 `counts.md`.

| 상대 | 판 | fire 줄 | 장면(판, H) | fire 판 | 참값도 맞음 fire / 판 | 맞고 놓으면 이어짐: fire / 장면 / 판 |
|---|---|---|---|---|---|---|
| Cookie SE | 14 | 16 | 6 | 4 | 14 / 4 | 12 / 4 / 3 |
| EMPEROR Tung | 13 | 15 | 9 | 5 | 15 / 5 | 15 / 9 / 5 |
| Erebus | 14 | 3 | 3 | 2 | 1 / 1 | 0 / 0 / 0 |
| Pantheon | 14 | 7 | 5 | 3 | 6 / 3 | 0 / 0 / 0 |
| Torsko | 14 | 17 | 12 | 7 | 16 / 7 | 11 / 7 / 3 |
| 합 | 69 | 58 | 35 | 21 | 52 / 20 | 38 / 20 / 11 |

- 잘못 켜짐 후보(fire 58): 기억엔 있는데 죽은 H 4, 묶음 칸 곁에 산 적 가시 2, H 곁에 산 적 가시 1(Erebus hallands r59, 둘 다), 묶음 칸 점유 0.
- 참값도 맞는데 놓아도 이어지지 않는 fire 14: 옛 길의 빠진 칸 가운데 이 빌더의 묶음 밖 칸이 있다(적 장벽 24칸, 빈 칸 29, 적 가시 4). Pantheon의 fire 7은 모두 이 꼴이다.
- k 중앙 3(사분위 2–3, 최대 9), 걸음 중앙 3(2–4, 최대 18), W = 걸음 + k + 8 중앙 15(12–15, 최대 28). fire 때 묶음 칸이 시야 안 52/58.
- 동시 fire(같은 판·H, 4라운드 안 빌더 둘 이상): 장면 9/35.
- 가까운 장면(실패 조건이 하나뿐인 near 줄 / 에피소드): busy 228/26, other 1/1, occ 56/31, nof1 147/92, tspike 101/88, hspike 0/0, end 0/0.
- 판 끝 막음(end)이 든 near 줄 33(판 8). 혼자 막은 적은 없다.
- 묶음 칸: 내 컨베이어가 옛 방향("끝남") 106칸, 다른 방향 23칸. 기본 `reopen_check`가 묶음 있는 H에 R_REOPEN을 보낸 줄 169((판, H) 101).
- F1 확인: 묶음에 든 잃은 칸 2,583 가운데 F1=1이 1,543(참값 가시 죽음 1,510), F1=0이 1,040(참값 가시 죽음 877, 본 지연 중앙 35라운드).
- r3-counts(로그 어림 57장면, 참값도 맞음 38)와 견줌: (판, H)가 둘 다 30, r3-counts에만 26(그림자는 대개 nof1·occ·busy로 막힘), 그림자에만 5. 둘 다 있는 30에서 첫 fire 라운드 차이 중앙 0.

## 5. 기계 점검

- `params_lint.txt`: `--owners world_threat,dec_line,dec_claim,world_home,defend,dec_strike,builder,core_unit` 위반 0.
- `upload_lint_r3s.txt`(그림자 입구의 올림 꼴), `upload_lint_off.txt`: 0, 0.
- `tests.txt`: `loop/tests` 95 OK, `tools/replay/test_*.py` 여섯 파일 OK(decode 1 skip).
- 보호 파일(`loop/protect.py`의 목록)은 고치지 않았다.
- 실패 명령(`EXIT`): 0.

## 6. 재현 명령 (레포 뿌리에서)

```
S=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/r3s; E=experiments/2026-11-25-build-r3shadow
U=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/r3shadow/up
M=experiments/2026-11-25-hyp-build/mkbots.py
python3 -I $M $S/base --rev 2273e11 mark=SHIP3D+MARK
python3 -I $M $S/cand mark=SHIP3D+MARK r3s=SHIP3D+RELAY_SHADOW+MARK
S=$S $E/run.sh idbase idoff idr3s                                     # rows_*.jsonl, run_*.log
python3 -I experiments/2026-11-25-hyp-build/identity.py $E/rows_idbase.jsonl $E/rows_idoff.jsonl --base id_mark.py --cand id_mark.py  # identity_idbase_idoff.txt
python3 -I experiments/2026-11-25-hyp-build/identity.py $E/rows_idoff.jsonl $E/rows_idr3s.jsonl --base id_mark.py --cand id_r3s.py    # identity_idoff_idr3s.txt
python3 -I $E/cpu.py                                                  # cpu.txt
python3 -I $E/mkfolders.py bots/v15 $U; python3 -I tools/upload_lint.py $U/r3s; python3 -I tools/upload_lint.py $U/off
python3 -I $E/run69.py --bot $U/r3s --tag r3s --jobs 3                # run69_log.txt, runs_r3s/
python3 -I $E/count.py --tag r3s > $E/counts.md                       # counts.md, out_r3s.json.gz
```
