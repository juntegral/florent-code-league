# C1n `line.hold="chain"`·E3 (가′) `strike.depart=fold` 짓기의 확인 (2026-11-25)

설계 노트: `docs/build-c1n-e3-2026-11-25.md`. 근거: `docs/selection-argument-9.md` §6.1, §6.4, §8(W1–W6, W9), §9. 두 스위치는 그대로 꺼져 있다(SHIP3D). 서버에 올리거나 보낸 판은 없다. 리플레이와 나무는 레포 밖(스크래치 `c1ne3/`, 다시 두기는 `arg8work/<판>/c1n|c1h|c1ncpu.*`)에 있다. 봉인 맵과 판정 맵은 실행기가 거절한다(`rungames15.py` `refused`, `e3_misfire.py`의 assert). 따로 둔 판은 `common.load()`가 거른다. 판정(적중·빗나감)은 이 폴더가 하지 않는다.

## 1. 나무와 입구

- 바탕 `$S/base` = `bots/v15` at 89ad6c7(이 짓기 전). 입구 `id_mark`(SHIP3D+MARK), `id_bmark`(+REPORT), `id_oldfold`(SHIP3D+FOLD+MARK+REPORT, 고치기 전 fold).
- 후보 `$S/cand` = 이 짓기의 `bots/v15`(마지막 판, tree sha256 23b46ea9ce07dccb). 입구 `id_mark`, `id_fold`, `id_holdn`.
- 올림 꼴 폴더 `$S/up/{hold_log, holdn_log, holdn, fold}` = `mkfolders.py`.
- 진단 사본 `$S/diag` = 후보 + `mkdiag.py`(fold 상태가 바뀔 때 봇이 본 셈을 stderr에 찍음, 찍기만 함).
- 첫 판(v1)과 마지막 판의 차이: v1은 `R_REOPEN`이 오면 내 셈에서 그 광석을 뺐다. 진단(`folddiag_v1.txt`)에서 그 `R_REOPEN`은 line.rebuild의 것이고 하베스터는 서 있었다. 그래서 마지막 판은 빼지 않는다. v1 판은 `rows_fold_new_v1.jsonl`, `e3_misfire_v1.txt`에 남겼다. C1n과 끔 시험, hold 다시 두기는 마지막 판으로 다시 돌렸다(결과는 v1 때와 같았다).

## 2. 끔 = 바탕 (`identity.txt`)

상대 넷(v4d, spike_raider, early_sentinel, siege_drain) × 맵 여섯 × 두 자리, seed 1, `--tle 0`, 입구 `id_mark`: **48짝 중 48 같음**, 나쁜 실행 0, 시간 끊김 0.

## 3. C1n 켬: hold 켜짐 판 14개 다시 두기 (`hold_counts.txt`)

같은 방법(arg8 재료: 상대 기록 인형, 서버 자리·mapSeed, `--tle 10`, `experiments/2026-11-25-build-c1b1/rungames.py`)으로 두 팔을 돌렸다. c1h = 이 나무의 `line.hold=True`(c1b1 짓기와 같은 길, 기록 줄만 더함: take 33으로 c1b1 fix7과 같음), c1n = `"chain"`.

| 셈 | C1 (c1h) | C1n (c1n) |
|---|---|---|
| take | 33 | 6 |
| take 때 (a) 줄 이어짐 / (b) 깨끗한 줄 | (a)×: 17, (a)○(b)×: 9, (a)○(b)○: 7 | (a)○(b)○: 6 |
| 놓음: spike gone | 14 | 1 |
| 놓음: covered | 6 | 2 |
| 놓음: squad | 4 | 1 |
| 놓음: nostand | 3 | 0 |
| 놓음: harvester gone | 2 | 0 |
| 놓음: line spiked (C1n (b)) | — | 2 |
| 놓음: line cut (C1n (a)) | — | 0 |
| 판 끝까지 지킴 | 4 | 0 |
| 치유에 쓴 Ti(`ld hold heal`, 1 Ti씩) | 353 | 24 |
| 지키기가 끝날 때 H가 살아 있음 | 30/33 | 6/6 |
| 지키는 동안 우리 거너·가시가 그 가시를 겨눠 섬(W4) | 15/33 | 2/6 |
| 지키는 동안 그 가시가 죽음 | 15/33 | 1/6 |

- 켜짐·장면 확인이다. 다시 두기는 첫 갈림 뒤 서버 판과 다르고 상대는 기록 인형이라 효과가 아니다.
- 마지막 두 줄은 W4의 판 쪽 확인이다(지키는 빌더의 턴은 지키기로 가므로, 지키는 동안 선 거너·가시는 다른 유닛의 것이다: 추론).

## 4. E3 켬 (`e3_misfire.txt`, 미리 적은 문턱: selection-argument-9 §9 2)

잘못 켜짐 = 접기가 시작된 라운드에 리플레이의 참값(전체 정보)으로 내 설치 티타늄 하베스터 ≥ 적의 것. 문턱: 약한 상대 16판 가운데 잘못 켜진 판 ≤ 1.

| 팔 | early_sentinel(16) | siege_drain(16) | spike_raider(16) |
|---|---|---|---|
| 새 fold(마지막 판) | 시작 0, **잘못 켜진 판 0/16** | 4판 시작 5, 잘못 0 | 3판 시작 6, 잘못 2(1판, 1:1과 2:2 동률) |
| 새 fold v1(R_REOPEN에 뺌) | 시작 0, 0/16 | 5판 시작 6, 잘못 1(1판) | 6판 시작 12, 잘못 9(5판) |
| 옛 fold(같은 조건 다시) | 6판 시작 6, **잘못 6/16** | 10판 시작 10, 잘못 9 | 10판 시작 18, 잘못 15(9판) |
| 바탕 쌍둥이 | 0 | 0 | 0 |

- 문턱은 넘는다(0 ≤ 1). 그러나 약한 상대 앞에서 켜짐 자체가 0이라, 이 시험은 "잘못 켜지지 않음"만 말하고 맞게 켜지는지는 말하지 않는다.
- 새 fold의 시작 11번 가운데 7번은 r10–r53의 0:1(참값도 0:1, 적의 하베스터가 먼저 섬)이다. 나머지는 r33 1:2, r293 0:2(참값), 그리고 잘못 켜짐 둘(r23 1:1, r260 2:2: 참값은 동률이고 봇은 뒤짐으로 봄, 내 `R_DONE`이 늦게 닿는 것으로 추론).
- 동률을 잘못 켜짐에서 빼는 엄격한 읽기(내 것 > 적의 것)로는 새 fold의 잘못 켜짐이 셋 모두 0이다.

## 5. 안전·CPU·기계 점검

- 켬 판(fold 48, 옛 fold 48, 바탕 48): 실패 0, 잡힌 예외 0, 시간 끊김 0. 우리 쪽 유닛 턴 최대 새 fold 4,581 µs, 옛 fold 3,501, 바탕 쌍둥이 5,686(셋 다 early_sentinel heimaey 자리 B, 새 fold는 그 판에서 한 번도 접지 않음: 기계 부하로 읽음, 추론).
- hold(`cpu_hold.txt`): 바탕(c1b1 basecpu) 1,661, C1 2,094, C1n 1,786 µs, 시간 끊김 0. 이 짓기의 이른 나무로 한 첫 다시 두기에서 C1n Cookie tjorn 10,491 µs(코어, r521), heimaey 8,496 µs(r36, 같은 라운드의 다른 유닛도 1.6 ms)가 나왔다. 그 둘은 C1n이 손대지 않은 코어·같은 라운드 전체의 느림이고, 마지막 나무로 다시 두니 1,367·1,592(두 판씩), 혼자 1,080·988이었다.
- `params_lint.txt`: `--owners world_threat,dec_line,dec_claim,world_home,defend,dec_strike,builder,core_unit` 위반 0.
- `upload_lint_holdn.txt`, `upload_lint_fold.txt`: 0, 0.
- `tests.txt`: `loop/tests` 95 OK, `tools/replay/test_*.py` 여섯 파일 OK(decode 1 skip).
- 보호 파일(`loop/protect.py`의 목록)은 고치지 않았다. 그래서 `protect.py init`은 돌리지 않았다.
- 실패 명령(`EXIT`): 0.

## 6. 재현 명령

```
S=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/c1ne3; E=experiments/2026-11-25-build-c1n-e3
M=experiments/2026-11-25-hyp-build/mkbots.py
python3 -I $M $S/base --rev 89ad6c7 mark=SHIP3D+MARK bmark=SHIP3D+MARK+REPORT oldfold=SHIP3D+FOLD+MARK+REPORT
python3 -I $M $S/cand mark=SHIP3D+MARK fold=SHIP3D+FOLD+MARK+REPORT holdn=SHIP3D+HOLDN+MARK+REPORT
python3 -I $E/mkfolders.py bots/v15 $S/up
S=$S $E/run_hold.sh                                   # run_hold_*.log, arg8work/<gid>/c1n|c1h|c1ncpu.*
S=$S $E/run.sh idbase idcand fold_new fold_old fold_bmark   # rows_*.jsonl, run_*.log
python3 -I experiments/2026-11-25-hyp-build/identity.py $E/rows_idbase.jsonl $E/rows_idcand.jsonl --base id_mark.py --cand id_mark.py   # identity.txt
python3 -I $E/hold_counts.py c1h c1n                  # hold_counts.txt
python3 -I $E/cpu_hold.py                             # cpu_hold.txt
python3 -I $E/e3_misfire.py $E/rows_fold_new.jsonl --me id_fold.py $E/rows_fold_old.jsonl --me id_oldfold.py $E/rows_fold_bmark.jsonl --me id_bmark.py   # e3_misfire.txt
cp -r $S/cand $S/diag && python3 -I $E/mkdiag.py $S/diag/v15   # folddiag (v1 trace in folddiag_v1.txt)
```
