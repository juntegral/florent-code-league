# R1 장면 세기 (기계 일, 판정 없음)

만든 날 2026-11-25. 물음은 `docs/selection-argument-9.md` §14.2의 F3·F5·F6·F7과 대안 R1c의 덮개다. 아래는 센 사실이고, 판정은 메인 세션이 한다. `bots/`와 `ops/`는 건드리지 않았다.

## 명령 (레포 뿌리에서, 모두 EXIT 0)
| 일 | 명령 | 결과 |
|---|---|---|
| 계측 사본(relay-diag 사본 + BR 줄에 sq/eco/pul/cull 표시) | `python3 -I experiments/2026-11-25-r1-counts/instrument2.py` | scratch `r1counts/bot`(출력만 더함) |
| v15 서버 70판 다시 두기 + 같음 확인(4개 병렬, `--tle 10`) | `python3 -I experiments/2026-11-25-r1-counts/run.py --jobs 4 > experiments/2026-11-25-r1-counts/run_log.txt` | `runs/<판>.json`, `run_log.txt`: fidelity first_divergence null 70/70 |
| 장면·쌍 세기 | `python3 -I experiments/2026-11-25-r1-counts/scenes.py --jobs 4 > experiments/2026-11-25-r1-counts/scenes_log.txt` | `out/scenes.jsonl`(컨베이어 죽음 2,511행), `out/pairs_f6f3.jsonl`(87), `out/games.jsonl` |
| 표 | `python3 -I experiments/2026-11-25-r1-counts/report.py > experiments/2026-11-25-r1-counts/tables.md` | `tables.md`, `tables_pergame.md` |

- 70판 모두 null이다. 70번째 판(`8b59d180…_game_4`, EMPEROR Tung dovre)은 baserepro(`up9/base`)에서는 r680에서 갈렸으나 이 계측 사본에서는 null이다. 머리 표본은 baserepro와 같은 69판이고 그 판은 뺐다(쌍 1개, 컨베이어 죽음 43).
- 리플레이와 stderr 로그는 scratch(`r1counts/work/<판>/`)에만 있다. 금지 맵·holdout은 `common.load()`가 해독 전에 거른다(거른 판 0).

## 정의와 근사 (결과 전 §14.2 문구에 맞춤, 근사는 여기에 모음)
- 스냅숏 r = r번째 턴 뒤 상태. 로그의 `r`은 같은 번호(로그 pos와 스냅숏 pos가 400줄에서 모두 같음).
- 컨베이어 죽음 = 내 `conveyor`(분배기 제외)가 `update_hp` 음수와 함께 제거된 턴 r_d. 머리 표는 피해로 죽은 것만(전부 피해였다: 2,631/2,631).
- 빌더 기억의 적 가시 = `ESP` 줄(턴 끝에 기억이 바뀔 때만 찍음)의 마지막 상태. r_d의 기억 = r_d 이하 마지막 `ESP`.
- 장면의 하베스터 H = r_d−1에 그 칸으로 물리적으로 출력이 흐르는 내 하베스터(`fwd_reach`; 줄이 코어까지 이어져 있지 않아도 됨). `cut_this` = 그 H가 r_d−1에 이어져 있었고 r_d에 끊김. F6 경로 셈과 4c는 `cut_this`만.
- 빈 칸을 본 때 r_c = r_d 이후 첫 r: 그 빌더가 r−1에 살아 있고, 칸에 건물(빌더 제외) 없음(스냅숏 r−1), 빌더 위치(스냅숏 r−1)가 r²≤20, 그 빌더 r의 기억에 곁 가시 없음. 중간에 칸이 차면(`occupied`)·빌더 죽으면(`builder_dead`) 그 빌더는 끝.
- 앎 = 그 빌더가 r_d..r_c에 그 칸의 `lost (2,1,x,y)`를 봤고, 그때 기억에 곁 가시가 있고, 그 턴 `ld=-`·`sq=eco=pul=cull=0`·가지가 defend/home_clear/emergency 아님. 한 장면에 후보 빌더가 여럿이면 앎인 후보를 먼저, 그다음 가장 빠른 r_c.
- 코어 시야 r²≤36은 코어 2×2 발판의 가장 가까운 칸에서 잼(`world_home.py:135-136`, `:387-392`, 규칙 장부 R-CORE-12). 중심 기준이 아니다. 시야는 정적이라 잃은 때와 빈 칸이 된 때 값이 같다.
- 한계: 빌더 시야·위치는 턴 시작(전 라운드 끝) 위치로 근사. 기억은 로그가 찍은 상태 그대로(모형 없음). F5의 '자유'는 그 턴 BR 가지·플래그로 정의하므로 가지가 먼저 정해진 뒤의 라벨이다. F5 값은 30라운드 창의 위끝(하베스터가 O에 서고 `chain_connected`)이다. 쌍·장면의 n이 작은 칸(F3)은 비율이 아니라 개수로 읽을 것.

## 읽을 때 (사실)
표는 `tables.md`. 요약은 보고에 있다.
