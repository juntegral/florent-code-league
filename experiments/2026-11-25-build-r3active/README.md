# 행동하는 R3 `line.relay = True` 짓기의 확인 (2026-11-25)

설계 노트: `docs/build-r3active-2026-11-25.md`. 근거: `docs/selection-argument-9.md` §14.5–§14.8. 스위치는 SHIP3D에서 꺼져 있다(`line.relay` False). 서버에 올리거나 보낸 판은 없다. 리플레이, R3S 로그(stderr), 나무는 레포 밖(스크래치 `r3a/`, `r3active/`)에 있다. 판정(적중·빗나감, 예측)은 이 폴더가 하지 않는다. 금지 맵과 따로 둔 판은 실행기가 거른다(`rungames15.py` `refused`, `common.load()`의 holdout 검사, `run69.py`의 assert).

## 1. 나무와 입구

- 바탕 `$S/base` = `bots/v15` at 177a62b(이 짓기 전 HEAD, 나무 334c7d180c45571b = 그림자 짓기 뒤 나무), 입구 `id_mark`(SHIP3D+MARK).
- 후보 `$S/cand` = 이 짓기의 `bots/v15`(나무 a1f1a946310a6d54, `mkbots_cand.txt`), 입구 `id_mark`(끔), `id_r3s`(SHIP3D+RELAY_SHADOW+MARK), `id_r3a`(SHIP3D+RELAY+MARK+REPORT: 같음 짝이 아님, 잡힌 예외를 보려고 REPORT를 더함). 모두 `cpu.soft_us` 10⁹.
- 올림 꼴 폴더 `$U/{r3a, off, r3arep}` = `mkfolders.py`(r3a = SHIP3D, RELAY, MARK; off = SHIP3D, MARK; r3arep = r3a + REPORT, 진단만). `cpu.soft_us`는 올린 판처럼 5000.

## 2. 같음과 CPU (`identity_*.txt`, `cpu.txt`, `cpu_rerun_*.txt`)

상대 넷(v4d, spike_raider, early_sentinel, siege_drain) × 맵 여섯 × 두 자리, seed 1, `--tle 0`.

| 짝 | 같음 | 나쁜 실행 | 시간 끊김 |
|---|---|---|---|
| 끔(이 짓기 `id_mark`) 대 바탕(177a62b `id_mark`) | 48/48 | 0 | 0 |
| 그림자 켬(`id_r3s`) 대 끔(`id_mark`) | 48/48 | 0 | 0 |

- 켬(`id_r3a`, REPORT) 판 48: 실행 실패 0, 잡힌 예외(caught_errors) 0.
- 우리 쪽 유닛 턴 최대 µs(로컬 부하가 섞인 수): 바탕 2,210, 끔 3,500, 그림자 3,428, 켬 9,080.
- 켬의 9,080은 heimaey v4d 자리 A 한 판이다. 그 판을 두 번 다시 돌리면 켬 1,317·1,214, 끔 1,013·1,342이고, 그 판에 R3 act는 없다(`cpu_rerun_heimaey.txt`). 같은 판의 상대 쪽도 4,037이었다. 부하 잡음으로 읽는다(추론). 앞선 돌림의 fano 5,654도 같은 꼴이었다(`cpu_rerun_fano.txt`: 828·849).

## 3. 69판 (`run69_log.txt`, `runs_r3a/`, `run69_rep_log.txt`, `runs_r3arep/`)

논증 8의 v15 서버 판 70 가운데 바탕이 재현하는 69판(그림자 짓기와 같은 표본). 상대 기록 인형, 서버 자리, mapSeed, `--tle 10`, 올림 꼴 R3 폴더.

- R3가 아무것도 바꾸지 않은 판 37: fidelity null 37/37. R3가 바꾼 판 32: 서버 판과 갈린 라운드가 R3의 첫 변화(첫 `act` 또는 `reopen-held`)보다 앞선 판 0.
- 첫 변화 뒤에는 판이 서버 기록을 떠나고 인형은 기록을 그대로 둔다. 그래서 아래는 켜짐·장면 확인이고 반사실이 아니다.
- 같은 69판을 REPORT를 더한 `r3arep`로 다시 돌렸다: 실행 실패 0, V3ERR(잡힌 예외) 0.

## 4. 세기 (`counts.md`, `out_r3a.json.gz`)

| 상대 | 판 | act / 장면(판, H) / 판 | 그림자 fire / 장면 / 판 | W 안에 이어져 4라운드 유지: act / 판 |
|---|---|---|---|---|
| Cookie SE | 14 | 14 / 7 / 4 | 16 / 6 / 4 | 10 / 3 |
| EMPEROR Tung | 13 | 11 / 7 / 5 | 15 / 9 / 5 | 4 / 2 |
| Erebus | 14 | 3 / 3 / 2 | 3 / 3 / 2 | 0 / 0 |
| Pantheon | 14 | 3 / 3 / 3 | 7 / 5 / 3 | 0 / 0 |
| Torsko | 14 | 10 / 9 / 7 | 17 / 12 / 7 | 5 / 4 |
| 합 | 69 | 41 / 29 / 21 | 58 / 35 / 21 | 19 / 9 |

- 끝난 까닭(41): done 17, interrupted 20(defend 12, ld 8), occupied 2, ti 1, nopath 1. spike·other-dir·h-dead·late·end 0.
- 짓기 46번의 참값(r−1): H 죽음 0, 칸 곁 산 적 가시 0, H 곁 산 적 가시 0, 칸 점유 0.
- act 때 H가 이미 죽어 있던 것 1(Erebus fano r278, 기억엔 H가 남음; 4걸음 뒤 defend에 끊김, 짓기 없음).
- Ti 337(짓기 46). act에서 stop까지 중앙 4라운드(사분위 2–6, 최대 15). Ti 기다림 중앙 0, 최대 5.
- 붙든 reopen 103번((판, H) 60, 판 28). 보냄 59(붙든 라운드 중앙 4), 버림 34(그 가운데 H가 다시 배달 18), 판 끝까지 붙든 채 10. act 없이 붙듦만 있는 판 11.
- CPU(올림 꼴, soft_us 5000, `--tle 10`): 판마다 최대 µs 중앙 1,223, 최대 3,133, 시간 끊김 0.

## 5. 기계 점검

- `params_lint.txt`: `--owners world_threat,dec_line,dec_claim,world_home,defend,dec_strike,builder,core_unit` 위반 0.
- `upload_lint_r3a.txt`(R3 입구의 올림 꼴, `main_ship3d_relay.py` 포함), `upload_lint_off.txt`: 0, 0.
- `tests.txt`: `loop/tests` 95 OK, `tools/replay/test_*.py` 여섯 파일 OK(decode 1 skip).
- `dl_check.txt`: 두 판의 `DL line relay` 줄과 점이 짝지어 읽힘(bad_lines 0).
- 보호 파일(`loop/protect.py`의 목록)은 고치지 않았다. 실패 명령(`EXIT`): 0.

## 6. 짓는 중에 고친 결함

`reopen_check`의 지역 변수 `dl`(= `b.ld_deliv`)이 결정 기록 함수 `run_dlog.dl`을 가렸다. reopen을 붙들 때 `dl(...)`이 TypeError를 내고, 바깥 예외 가드가 그 턴의 나머지를 삼켰다. `dl_check.txt`에서 `relay_hold` 줄이 없는 것을 보고 찾았다. 지역 변수를 `dv`로 바꿨다(동작 같음). 여기의 모든 수는 고친 나무(a1f1a946310a6d54)로 다시 돌린 것이다. 그 결함을 놓친 까닭은 MARK 입구가 예외를 조용히 삼키는 것이다. 그래서 REPORT를 더한 돌림(`id_r3a`, `r3arep`)으로 잡힌 예외 0을 따로 확인했다.

## 7. 재현 명령 (레포 뿌리에서)

```
S=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/r3a; E=experiments/2026-11-25-build-r3active
U=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/r3active/up
M=experiments/2026-11-25-hyp-build/mkbots.py
python3 -I $M $S/base --rev 177a62b mark=SHIP3D+MARK
python3 -I $M $S/cand mark=SHIP3D+MARK r3s=SHIP3D+RELAY_SHADOW+MARK r3a=SHIP3D+RELAY+MARK+REPORT      # mkbots_cand.txt
S=$S $E/run.sh idbase idoff idr3s idr3a                                    # rows_*.jsonl, run_*.log
python3 -I experiments/2026-11-25-hyp-build/identity.py $E/rows_idbase.jsonl $E/rows_idoff.jsonl --base id_mark.py --cand id_mark.py
python3 -I experiments/2026-11-25-hyp-build/identity.py $E/rows_idoff.jsonl $E/rows_idr3s.jsonl --base id_mark.py --cand id_r3s.py
python3 -I $E/cpu.py                                                       # cpu.txt
python3 -I $E/mkfolders.py bots/v15 $U; python3 -I tools/upload_lint.py $U/r3a; python3 -I tools/upload_lint.py $U/off
python3 -I $E/run69.py --bot $U/r3a --tag r3a --jobs 2                     # run69_log.txt, runs_r3a/
python3 -I $E/run69.py --bot $U/r3arep --tag r3arep --jobs 2               # run69_rep_log.txt, runs_r3arep/
python3 -I $E/count.py --tag r3a > $E/counts.md                            # counts.md, out_r3a.json.gz
```
