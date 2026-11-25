# 거르개 재보정: ladder_top 꼭두각시 묶음 (v13 SHIP3 대 v11 SHIP)

사실만 적는다. 거르개는 서버 티켓 승급용 거름이고 판정이 아니다.

## 방법

- 묶음 `ladder_top`: 선택 목록 `ladder_top_selection.md`(실행 전에 커밋 6952796), 60판. 규칙: 최신 래더 표(`loop/ladder/20261125T002204Z-ladder.json`) 상위 15팀 상대의 우리 래더 판, 우리 서버 버전 5·9·11만(5: 42판, 9: 7판, 11: 11판), 상대 12팀, 맵 7개(oresund fano hallands dovre tjorn heimaey senja). 봉인 맵·판정 맵·`holdout.py` 제외는 디코딩 전에 적용(풀 154판, holdout으로 38판 제외). 새로 받은 리플레이 없음(디스크에 있는 것만; 코드에서 내려받기를 거부).
- 꼭두각시: 기록된 상대 쪽, react 모드, `PUPPET_REACT_FROM=0`, 기록된 자리·seed. 후보와 기준은 같은 맵·자리·seed·꼭두각시로 짝 비교. `--tle 10`, 동시 2판. 도구 변경: `loop/selfplay_filter.py`에 `ladder_top` 묶음 추가(목록을 md에서 읽음).
- 위약 대조: 기준 v11에는 `placebo_from`이 없어서 기준 위약은 불가. 지난 보정과 같은 잡음 바닥으로 대신: v13(`c_log_ship3`) 대 자신, 위약(`c_log_ship3_placebo`, R=100)을 같은 60판에 걸어 위약이 뒤집는 판 수를 쟀다.
- 서버 값: 판당 -0.142 (v13 vs v11, `experiments/2026-11-22-v13-ship/revert_check.txt`).

## 명령 (출력은 *_run.txt, 표는 *_summary.txt, 쌍별 줄은 각 폴더 pairs_ladder_top.jsonl)

    python3 -I loop/selfplay_filter.py run --cand bots/v13/c_report.py --base bots/v11/c_report.py --set ladder_top --out experiments/2026-11-25-selfplay-filter/ladder_top
    python3 -I loop/selfplay_filter.py run --cand bots/v13/c_log_ship3.py --base bots/v13/c_log_ship3.py --set ladder_top --placebo --placebo-entry bots/v13/c_log_ship3_placebo.py --placebo-from 100 --out experiments/2026-11-25-selfplay-filter/ladder_top_noise
    python3 -I loop/selfplay_filter.py run --cand bots/v12/c_report.py --base bots/v11/c_report.py --set ladder_top --out experiments/2026-11-25-selfplay-filter/ladder_top_v12
    python3 -I loop/selfplay_filter.py summary --out <폴더> [--server-delta -0.142]

실패한 명령(EXIT/ERROR) 0건.

## 결과

| 짝 | 쌍 | 갈라진 쌍 | 기준 승률 | 후보 승률 | 차이 (SE 짝 / SE 맵, 맵 7개) | 후보 뒤집힘 이김쪽/짐쪽 | 서버 | 부호 |
|---|---|---|---|---|---|---|---|---|
| v13 SHIP3 대 v11 SHIP | 60 | 48 | 0.433 | 0.700 | +0.267 (0.075 / 0.094) | 20 / 4 | -0.142 | 다름 |
| v12 SHIP2 대 v11 SHIP | 60 | 44 | 0.433 | 0.667 | +0.233 (0.073 / 0.090) | 18 / 4 | 6시리즈 모두 짐(-92 레이팅), 판당 값 없음 | 방향 다름 |

잡음 바닥(v13 대 자신, 위약 R=100, `ladder_top_noise_summary.txt`): 60판 모두 같음(갈라짐 0), 위약 뒤집힘 이김쪽 2 / 짐쪽 0.

## 읽기

- 이 묶음도 서버와 반대 부호다(+0.267, 서버 -0.142; 서버와의 격차 +0.409). v12도 같은 쪽(+0.233)으로 서버의 6전 6패와 반대다.
- 후보 뒤집힘 24판(20/4)은 잡음 바닥 2판보다 훨씬 많다. 곧 이 차이는 위약 잡음이 아니라 v13·v12와 v11의 행동 차이에서 온다.
- 기준 승률 0.433, 후보 0.700으로 둘 다 서버(우리 v11 0.508, v13 0.366)와 크게 다르다. 꼭두각시는 기록된 수를 되풀이해서 상대가 우리 수에 적응하는 실제 상대와 다르다. 이 묶음에서 갈라진 뒤의 상대 쪽 쏠림이 후보에 유리한지 불리한지는 이번 시험으로 가려지지 않았다(미확인).
- 지난 emperor 13쌍(부호 같음, 후보 쪽 쏠림 가능성 있음)과 합쳐 읽으면, 부호가 서버와 같았던 것은 v13이 기록한 판 묶음 하나뿐이다.
