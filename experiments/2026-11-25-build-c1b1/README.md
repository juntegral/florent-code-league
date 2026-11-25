# C1 `line.hold`·B1 `chain.ring` 짓기 고침의 확인 (2026-11-25)

설계 노트: `docs/build-c1b1-2026-11-25.md`(결함마다 까닭 `파일:줄`, 고침, 남은 것). 이 폴더는 명령과 출력이다. 서버에 올리거나 보낸 판은 없다. 리플레이와 올림 꼴 폴더는 레포 밖(스크래치 `arg8work/<판>/`, `c1b1/`)에 있다. 따로 둔 판은 `common.load()`가 두 팀 id로 거른다(0판). 금지 맵은 assert로 막혀 있다.

## 1. 다시 두기 (켜짐 판: hold 14, ring 9)

- `rungames.py TAG FOLDER --arm hold|ring`: arg8 재료와 같은 방법이다(상대 기록 인형 `WORK/<판>/opp`, 서버 자리와 mapSeed, `--tle 10`). 고친 판은 첫 갈림 뒤 서버 판과 달라지므로 켜짐·장면 확인에만 쓴다.
- `mkfolders.py TREE/bots/v15 OUTDIR [--diag]`: 올림 꼴 폴더를 만든다(arg8 올림 폴더와 같은 파일 + 그 폴더의 `main.py`). `--diag`는 `_log` 폴더의 `builder.py`에 지키는 빌더의 턴 갈래를 찍는 `DIAG` 이벤트 줄만 더한다.
- 고치기 전 진단: 스크래치 `c1b1/diag_hold`(= `up15/ship3d_hold_log` + DIAG 줄, 14판 모두 서버 판과 fidelity null. 한 판(Erebus fano)은 병렬 4에서 r3에 갈렸다가 혼자 다시 두니 null이었다: 부하 때의 시간). `c1b1/diag_ring`(+ 고리 일을 버린 까닭을 찍는 줄).
- 최종 판: 태그 `fix7` = 이 커밋의 `bots/v15`.

## 2. (마) 점검 전후 (`checks.py`, arg8-cf의 `m_hold.py`·`m_ring.py`를 그대로 씀)

`checks.py armlog`는 arg8-cf의 숫자를 그대로 다시 낸다(hold ③ no 9, ④ 1, keep 뒤 H 없음 4; ring ① 5, ③ 5). 그래서 같은 셈으로 전후를 견준다.

| 항목 | 전(`checks_*_before.txt`) | 후(`checks_*_after.txt`, fix7) |
|---|---|---|
| hold 켜짐 | 43 | 33 |
| hold ① 곁에 참 가시 없음 | 0 | 0 |
| hold ② 가시 둘 이상 | 0 | 0 |
| hold ③ m+2 안에 고침 없음 | 9 | 1 (Erebus hallands r45: 적 빌더가 유일한 서는 칸으로 가는 길 (22, 24)를 막음) |
| hold ④ 끝난 뒤 붙어 있음 | 1 | 0 |
| hold keep 줄, H가 이미 없음 | 4 | 0 |
| ring 켜짐 | 14 (senja 5, dovre r1 5, 다시 켜짐 4) | 5 (dovre r1) |
| ring ① 팀 첫 티타늄 계획이 아님 | 5 | 0 |
| ring ② 곁 가시 | 0 | 0 |
| ring ③ 60라운드 안에 다 못 지음 | 5 | 0 (다섯 모두 r7 완성. 전에는 r34, EMPEROR는 1/4) |
| ring ④ 갇힘 | 0 | 0 |

- 지키는 빌더의 턴 갈래(`hold_turns.py`): 전에는 respond 1,162, squad 822, emergency 447, defend 121(`hold_turns_before.txt`). 후에는 지키는 동안의 턴이 모두 지키기다(holdfirst 823, `hold_turns_after.txt`). squad에 들면 "hold squad"로 놓는다.
- V3: `spike_phase.py` → `spike_phase.txt`. m≥5이고 H를 잃은 켜짐 여섯 가운데 다섯에서 가시는 r0−1에 섰고 r0에 첫 타격을 했다. 갱신 순서로 우리 빌더들의 수 뒤다. 그래서 H는 r0+8에 사라졌다.
- ring의 값: `ti_cost.py` → `ti_cost.txt`. 고리를 일찍 짓는 dovre 다섯 판에서 모은 Ti가 r20–r60에 10–20 적다(fix2 = `ring_early` 전, fix7 = 최종). 하베스터는 r5에서 r9–r11로 늦다(`checks/fix7_ring/*.json`, `harvester_life_on_O`). 인형 상대라 참고로만 본다.
- 고치는 동안 거친 판(fix1–fix6)은 커밋하지 않았다. 그 가운데 둘이 최종 고침을 바꿨다. fix1에서 ① 1번(시야 밖 낡은 가시)이 나와 `_seen_now`를 넣었다. 같은 판에서 Cookie tjorn r188에 코어가 놓은 것을 믿어 살아 있는 H를 놓아서 `_core_sees_hold`를 넣었다.

## 3. 끔 = 바탕 (`run_id.sh` → `identity.txt`)

바탕은 bf3ece8의 `bots/v15`(arg8 올림 코드)이고 후보는 이 짓기다. 입구는 둘 다 `id_mark.py`(SHIP3D + MARK, soft 10^9)다. `--tle 0`, 상대 넷(v4d, spike_raider, early_sentinel, siege_drain), 맵 여섯, 두 자리, seed 1. **48짝 중 48 같음**, 나쁜 실행 0, 시간 끊김 0.

## 4. CPU (`run_cpu.sh` → `cpu.txt`)

같은 23판을 바탕(`up15/ship3d`), 옛 팔, 고친 팔로 한 판씩, 다른 일 없이 돌렸다. 아군 자리, 유닛 턴 하나의 최대 µs다.
- hold: 바탕 1,661, 옛 팔 1,921, 고친 팔 1,602. 시간 끊김 0/0/0.
- ring: 바탕 1,669, 옛 팔 2,418, 고친 팔 1,794. 시간 끊김 0/0/0.
- 처음 돌린 것(`run_fixcpu.log`, `run_basecpu.log`)은 끔 시험 48판과 함께 4판 병렬로 돌렸다. 그때 고친 hold 팔 Cookie tjorn에서 13,173 µs와 끊김 1, Erebus senja에서 5,241 µs가 나왔다. 그 두 판을 혼자 두 번 다시 두니 917·1,929 µs와 998·1,053 µs, 끊김 0이었다. 기계 부하로 읽는다(추론). 서버 기계는 다르니 여유를 둔다.

## 5. 기계 점검

- `params_lint.txt`: `--owners world_threat,dec_line,dec_claim,world_home,defend,dec_strike,builder`, 위반 0. 새 params 키는 없다.
- `upload_lint_hold.txt`, `upload_lint_ring.txt`: 고친 hold·ring 올림 폴더 사본, 각 0건.
- `tests.txt`: `loop/tests` 95개 OK. `tools/replay/test_*.py` 여섯 파일 모두 OK(decode 1 skip). 이 레포에는 pytest가 없어 파일을 직접 돌렸다.
- 이번 실행의 실패 명령(`EXIT`): 0.

## 6. 재현 명령

```
S=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/c1b1
python3 -I experiments/2026-11-25-build-c1b1/mkfolders.py bots/v15 $S/fix --diag
python3 -I experiments/2026-11-25-build-c1b1/rungames.py fix7 $S/fix/ship3d_hold_log --arm hold --jobs 3
python3 -I experiments/2026-11-25-build-c1b1/rungames.py fix7 $S/fix/ship3d_ring_log --arm ring --jobs 3
python3 -I experiments/2026-11-25-build-c1b1/checks.py fix7 --arm hold     # checks_hold_after.txt (armlog: before)
python3 -I experiments/2026-11-25-build-c1b1/checks.py fix7 --arm ring     # checks_ring_after.txt
python3 -I experiments/2026-11-25-build-c1b1/hold_turns.py fix7            # hold_turns_after.txt (diag0: before)
python3 -I experiments/2026-11-25-build-c1b1/spike_phase.py                # spike_phase.txt
python3 -I experiments/2026-11-25-build-c1b1/ti_cost.py                    # ti_cost.txt
S=$S experiments/2026-11-25-build-c1b1/run_id.sh                           # identity.txt
experiments/2026-11-25-build-c1b1/run_cpu.sh                               # cpu.txt
```
