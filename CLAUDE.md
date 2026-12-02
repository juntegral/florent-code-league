# CLAUDE.md

Florent Code League 대회 레포다(봇, 실험, 기록). 여기에는 **바뀌지 않는 것만** 둔다(40줄 이하, 날짜 붙은 임시 규칙 금지). 지금 돌리는 법은 `ops/LOOP.md`(한 장, 고쳐 씀)를 먼저 읽는다. 사용자 말 원문은 `docs/RULINGS.md`, 판정 기록은 `docs/decisions.md`(마지막 몇 개만 읽음), 옛 규칙은 `docs/archive/`.

## 목표

- **우승.** 제출 동결 2026-12-04 22:59 UTC, 단판 탈락, 매치마다 7판 4선승. 동결 당일까지 쉬지 않는다.
- 메인 세션이 정하고 진행한다(2026-11-29 사용자: "니 원하는 대로 해"). 실제 변화가 먼저다. 지나친 신중함을 경계한다.

## 지키는 것

- **사용량:** 대회가 끝난 뒤 주간 사용량을 10% 남긴다(2026-11-30 사용자). 12-03 Max 결제로 들어오는 클라우드 크레딧 $100(≈ 7%)은 먼저 쓰이므로 전체 양에 더해 계산한다(사용자). 11-30은 7% 더(합 약 14%), 12-01–12-04는 남은 양을 고르게(하루 ≈ 15%, ≈ $210, 시간당 ≈ $9). 재는 법: `ops/agent_cost.py` → `ops/cost_log.jsonl`(1% ≈ $13.5, 사용자 화면으로 다시 맞춤).
- **코드 구조(전역 명령, 2026-12-02 사용자):** 새 동작은 **스위치로 붙이지 않고 코드를 고친다**. 받아들인 고침이 곧 코드이고, 버린 시도는 되돌린다. 비교는 커밋끼리 한다(버전별 스냅샷은 커밋). 전략을 짤 때는 `docs/florent-docs.md`의 구조물·유닛·벽 특성을 읽고 근거로 적는다(영역별 발췌 허용). `bots/v15`(서버 v110)는 고치지 않는다.
- **올리기:** 로컬 안전 점검(`--tle 10`, 예외 0, 시간 초과 0) 뒤. 활성 판은 `ops/state.json`, 올린 판은 `ops/our_versions.json`에 적는다. v15(서버 v110)와 v16 사이는 자유롭게 바꿔 올린다(2026-12-02 사용자: "우리 고유 봇이기 때문에 그냥 마음대로 해도 돼"). 동결 뒤에는 아무것도 올리지 않는다.
- **지도:** 스프린트는 **새 지도**에서 한다(공식 공지 확인, 2026-12-02 사용자: "Format: Single elimination, Best of 7 per match, on new maps"). 지도별 표·칸 목록·베낀 순서는 본선에 쓸모없다. 판정은 생성 지도(`maps/bank`, `maps/dev`)에서 한다. 새 코드는 `bots/v16`(지도 표 없음, `docs/RULINGS.md` 2026-12-02 15:xx).
- **보안(예외 없음):** `ops/cache/match_info*`는 출력하지 않는다. Florent 토큰은 네트워크 비밀로만 두고 `~/.fcode/credentials.json`은 자리표시다. 리플레이·5 MB 넘는 파일은 커밋하지 않는다.
- **커밋:** 작성자·커미터 `juntegral <jun0829park@gmail.com>`, 꼬리말 없음(사용자 2026-11-20). 브랜치 `claude/vibrant-noether-frsy52`.
- **보고:** 하루 한 번 KST 10:00 무렵(예약 "Florent daily report"). 첫 줄에 활성 봇에 실제로 들어간 동작 변화의 수와 이름. 좋게 말하지 않고 숫자로.
- 사용자의 말은 `docs/RULINGS.md`에 그대로 남긴다. 문서는 한국어, 식별자·명령·커밋은 영어.

## 도구

- 로컬 대전: `.venv/bin/fcode run A B maps/<맵>.map26 --seed N --tle 10 --json --replay <scratch>`(fcode 2.6.0; 없으면 `python3 -m venv .venv && .venv/bin/pip install fcode==2.6.0`). 올리기: `.venv/bin/fcode submit <폴더> --name <이름>`(바로 활성).
- 올림 폴더 `experiments/2026-11-29-v37/mkup.py OUT (REV | --src bots/v15)`, 검사 `tools/upload_lint.py`, `tools/params_lint.py`. 시험 상대 RUSHT(러시)·CUTT(줄 끊기).
- 서버: 정찰 고리 `ops/scout_loop.sh`(상위 7팀, 진 지도 남은 팀 먼저), 점수 `ops/scoreboard.py`, 지도 뒤집힘 `ops/flips.py` → `ops/flips.md`·`ops/regressions.md`.
- 리플레이 해독 `tools/replay/decode.py`, 그래프 `tools/replay/graphfeat.py`. 엔진 상수 `.venv/lib/python3.13/site-packages/fcode/_types.py`.
