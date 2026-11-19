# 실수 기록

형식: 종류 이름 / 고친 곳 / 검출 방법. 같은 종류가 두 번 나오면 심판의 점검으로 옮긴다(`docs/loop-v0.md` 3절). 항목은 덧붙이기만 한다.

| # | 종류 이름 | 고친 곳 | 검출 방법 | 같은 종류의 횟수 |
|---|---|---|---|---|
| 1 | `idle_on_some_map_seat`: 특정 맵·자리에서 일꾼이 하나도 일하지 않고 멈춤. `inari`에서 B 자리의 v1이 모은 티타늄 0, 건물 1이었다(`experiments/2026-11-19-v1fix/idle_check.txt:80`) | `bots/v1`(그 실험의 고침. 같은 파일 `idle_check.txt`의 "after" 표에서 `inari` B가 정상) | 심판의 단계 (나) 멈춤·예외 점검(`loop/referee.py`의 `stage_health`): 고르는 맵 전부에서 후보를 A와 B 자리에 한 번씩 돌려 모은 티타늄 0, 건물 3 미만, 예외, 시간 끊김을 잡는다 | 1 (점검으로 옮겨짐) |
| 2 | `doc_range_trusted_for_width`: 문서의 범위를 믿고 표현 폭을 정함. 규칙 문서는 맵이 8×8–30×30이라고 적었지만(`docs/florent-docs.md`의 "The map") 풀의 `inari`는 44×24이고, 공유 칸의 좌표를 5비트(0–31)로 싸서 좌표가 32로 나눈 나머지로 읽혔다 | `bots/v1/comms.py`(좌표 6비트, `comms.py:46`·`:50`의 `<< 6`, `& 63`). 한 변 64 이상은 같은 결함이 남는다(미해결, `docs/decisions.md`) | 심판의 건강 점검(모은 티타늄 0, 건물 3 미만이면 기각)이 고르는 맵 전부에서 A·B 자리로 잡는다. 맵 은행에 문서 범위를 넘는 크기(한 변 31–48)를 넣었다(`maps/bank/`). 진단·확인: `experiments/2026-11-19-v1fix/` | 1 |
| 3 | `local_engine_accepts_more_than_upload_check`: 로컬 엔진이 받는 것과 업로드 검사가 받는 것이 다름. `bots/v1/main.py`가 `Player = make_player(...)` 꼴이라 서버가 "main.py must define a Player class"로 거절했다(로컬 엔진은 받음) | `bots/v1/main.py`·`c_report.py`·`c_log.py`를 `class Player(_Base):` 꼴로 고침(동작 같음: `experiments/2026-11-19-lint-v1/compare.txt`). 제출본은 `bots/submit_v1/` | `tools/upload_lint.py`(문서의 "Bot requirements"·"Upload limits"를 ast로 점검). 심판의 건강 점검이 후보에 먼저 돌려 실패면 게임 없이 기각하고(`loop/referee.py`의 `stage_health`), 출시 평가가 챔피언에 돌려 실패면 거절한다(`loop/release_eval.py`). 시험: `loop/tests/test_loop3.py` | 1 |
| 4 | `health_check_rejects_outright_win`: 건강 점검이 코어를 깨고 이긴 후보를 "멈춤"으로 거절할 수 있었다. 이긴 판도 모은 티타늄 0, 건물 1일 수 있다(`experiments/2026-11-19-env/m6_rush.txt:7`가 반례, `docs/rules-audit.md` 발견 1) | `loop/referee.py`의 `_health_flags`, `loop/backends.py`의 `health`(`won_decisive`): 코어 파괴·기권으로 이긴 판에는 티타늄 0·건물 3 미만 점검을 걸지 않는다. 예외·시간 끊김은 그대로 본다 | 시험 `loop/tests/test_target.py`의 `TestHealthDecisiveWin`. 규칙 감사(`docs/rules-audit.md`)에서 찾았다 | 1 |
