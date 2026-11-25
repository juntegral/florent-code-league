# A4+C5 `defense.sentinel_first` 결정 기록 고침의 확인 (2026-11-25)

설계 노트: `docs/build-a4-2026-11-25.md`. 근거 판정: `docs/decisions.md` 2026-11-25 로컬 판정("A4+C5: 보류. 결정 기록이 바뀌지 않은 고름도 찍는다"), 준비 노트 `docs/prep-next-build-e3-a2-a4.md` A4 절. 스위치는 그대로 꺼져 있다(SHIP3D). 행동은 바꾸지 않았다(아래 3절 32/32). 서버에 올리거나 보낸 판은 없다. 리플레이는 레포 밖(스크래치 `a4/replays_*`)에 있다. 봉인 맵과 판정 맵은 실행기가 거절한다(`rungames15.py` `refused`). 따로 둔 판은 쓰지 않았다(모두 로컬 판).

## 1. 나무와 입구

- 바탕 나무 `$S/before` = `bots/v15` at 3b3c08d(고치기 전, `mkbots.py --rev HEAD`, tree sha256 cd842a2b8ba48117). 입구 `id_mark`(SHIP3D+MARK), `id_sen`(SHIP3D+SENTINEL+MARK+REPORT), `id_bmark`(SHIP3D+MARK+REPORT). 모두 `cpu.soft_us` 10^9.
- 고친 나무 `$S/after` = 이 커밋의 `bots/v15`(tree sha256 ae122617372bf3b6). 입구 `id_mark`, `id_sen`.
- 진단 사본 `$S/afterdiag` = 고친 나무 + `mkdiag.py`(스위치의 고름이 바탕과 다른 **모든** 턴에 `SFX …` 한 줄을 stdout에 찍음. 찍기만 함).
- 명령: `run.sh`(아래 6절). 한 번에 두 판까지.

## 2. 고침 두 차례

| 판 | 기록 줄이 서는 때 | 켬 32판의 DL 줄 | 파일 |
|---|---|---|---|
| 고치기 전 | 순서가 바뀐 때(`focus`), 자리 후보를 하나라도 뺀 때(`offline`), 그 표적에 지은 때(`gunner`/`spike`) | 56줄, 11판(offline 40, focus 1, gunner 8, spike 7) | `on_before.txt` |
| 첫 고침(v1) | 스위치의 고름(표적, 자리·종류, 서는 칸 집합)이 같은 상태에서 바탕이 고를 것과 다를 때 | 47줄, 11판(stand 28, spot 18, focus 1) | `on_after_v1.txt` |
| 최종 | v1과 같되, 서는 칸 집합만 다를 때(`stand`)는 이번 턴의 걸음이 달라질 때만(`_walk_differs`) | **31줄, 11판(spot 18, stand 12, focus 1)** | `on_after.txt` |

- v1의 턴별 진단(`actions_v1.txt`, 자동 스냅숏 f0f9b95에 남은 첫 실행 출력): 고름이 다른 턴 348, 그 가운데 첫 갈림 전(행동이 같았던 턴) 123이고 그 123 가운데 117이 `stand`였다(here 1/1 41, 0/0 76). here 1/1은 두 쪽 모두 이미 서는 칸 위라 같은 자리에 짓는다. 0/0은 대부분 같은 키 `("def", g)`의 저장된 길을 따라 같은 걸음을 둔다(`Builder.go_inner`). 그래서 `stand`를 걸음 기준으로 좁혔다. v1의 실행 파일(rows)은 최종 실행이 덮어썼다.

## 3. 행동이 그대로인가 (`actions.txt`)

- 옛 기록 팔과 고친 팔: **32/32 같은 판**(branch.fidelity 갈림 없음). 고친 팔과 진단 사본: 32/32 같은 판.
- 끔 = 바탕: **48/48 같음**, 나쁜 실행 0, 시간 끊김 0(`identity.txt`, c1b1의 `run_id.sh`와 같은 격자: 상대 넷 × 맵 여섯 × 두 자리, seed 1, `--tle 0`).

## 4. 켜짐과 행동이 달라진 턴 (켬 32판, `--tle 10`, 바탕 쌍둥이 `id_bmark`)

| 셈 | 옛 기록 | 최종 기록 |
|---|---|---|
| DL 줄 / 켜진 판 | 56 / 11 | 31 / 11 |
| 첫 갈림 전의 줄(그 턴 행동 같음) | 30 | 10(그 가운데 5는 뒤에 갈리는 판의 앞선 줄) |
| 첫 갈림 턴의 줄 | 5 | 7 |
| 첫 갈림 뒤의 줄(짝이 더 견주지 못함) | 21 | 14 |

- 턴별(진단 사본 SFX, 중복 줄이지 않음): 고름이 다른 턴 44. 첫 갈림 전 11(focus 2, spot 4, stand 5: 계획(목적지·길)은 바뀌었으나 그 턴의 보이는 수는 같음), 첫 갈림 턴 8, 뒤 25.
- 바탕과 갈린 판 8. 그 가운데 7판은 첫 갈림 턴에 SFX가 있다. 나머지 1판(b26 자리 B 대 early_sentinel)은 r60의 SFX(빌더 u815061438, `spot`: 바탕은 거너 (10,13), 스위치는 (12,12))가 r61에 보인다. r61에는 지킨 표적(`def_target`)이 그대로라 같은 상태의 바탕도 (12,12)를 고른다. 그래서 그 턴에는 줄이 없다. 기록은 r60에 섰다(on_report "OK": 갈림이 첫 DL 뒤).
- 켜졌는데 판이 끝까지 같은 판 3: fano 자리 A(stand 3줄: 걸음 계획이 다름), heimaey 두 자리(spot 1줄씩: 자리가 바뀌었으나 그 표적이 곧 사라짐). 옛 기록에서 이런 판은 heimaey 두 자리(7줄씩)와 b10 대 siege_drain 자리 A(2줄)였다.
- 옛 기록이 놓친 것: fano 자리 A는 옛 기록 0줄이다. 서는 칸만 거른 턴은 옛 기록이 찍지 않았다(자리 후보 수가 같으면 `offline`이 서지 않음).
- 지은 줄(`gunner`/`spike`)은 최종 기록에서 0이다. 고른 자리에 도착해 짓는 턴은 지킨 표적 때문에 같은 상태의 바탕도 같은 자리를 고른다. 자리를 바꾼 결정은 그 앞 턴의 `spot`/`focus` 줄에 있다.

## 5. 안전·CPU·기계 점검

- 켬 32판: 실패 0, 잡힌 예외 0, 시간 끊김 0(`on_after.txt`).
- 우리 쪽 유닛 턴 최대(`cpu.txt`): 바탕 쌍둥이 3,421 µs, 옛 팔 6,434 µs, 고친 팔 3,044 µs. 켜진 11판의 중앙값 1,270 / 1,141 / 1,253 µs. 다른 에이전트 판과 함께 돈 부하가 섞여 있다(추론: 옛 팔 6,434는 같은 판이 고친 팔에서 3,044 아래). 고친 팔은 센티넬 표적이 있는 턴에 바탕의 고름을 한 번 더 셈한다(걸음 거리 BFS 최대 1회, 서는 칸만 다를 때 walk_bfs 2회).
- `params_lint.txt`: `--owners world_threat,dec_line,dec_claim,world_home,defend,dec_strike,builder` 위반 0. 새 params 키 없음.
- `upload_lint_sentinel.txt`: 이 커밋의 `bots/v15`에서 arg8 올림 폴더가 뺀 넷(diag_placebo, main_ship3d_mark, ref_A, ref_C)을 빼고 `main.py` = `main_ship3d_sentinel.py`인 사본, 0건.
- `tests.txt`: `loop/tests` 95 OK, `tools/replay/test_*.py` 일곱 파일 OK(decode 1 skip).
- 실패 명령(`EXIT`): 0.

## 6. 재현 명령

```
S=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/a4
M=experiments/2026-11-25-hyp-build/mkbots.py
python3 -I $M $S/before --rev 3b3c08d mark=SHIP3D+MARK sen=SHIP3D+SENTINEL+MARK+REPORT bmark=SHIP3D+MARK+REPORT
python3 -I $M $S/after mark=SHIP3D+MARK sen=SHIP3D+SENTINEL+MARK+REPORT
python3 -I $M $S/afterdiag sen=SHIP3D+SENTINEL+MARK+REPORT
python3 -I experiments/2026-11-25-build-a4/mkdiag.py $S/afterdiag/v15
S=$S experiments/2026-11-25-build-a4/run.sh                      # rows_*.jsonl, run_*.log
python3 -I experiments/2026-11-25-hyp-build/identity.py $E/rows_idbase.jsonl $E/rows_idcand.jsonl --base id_mark.py --cand id_mark.py   # identity.txt
python3 -I experiments/2026-11-25-hyp-build/on_report.py $E/rows_on_before.jsonl --on id_sen.py --base id_bmark.py --dl turret.answer/offline $E/rows_on_bmark.jsonl   # on_before.txt (on_after.txt likewise)
python3 -I experiments/2026-11-25-build-a4/actions.py experiments/2026-11-25-build-a4   # actions.txt
python3 -I experiments/2026-11-25-build-a4/cpu.py experiments/2026-11-25-build-a4       # cpu.txt
```
(`E=experiments/2026-11-25-build-a4`. 첫 실행 때 `--rev HEAD`는 3b3c08d였다.)
