# CLAUDE.md

Florent Code League 대회 레포다(봇, 실험, 기록). 메인 세션이 정하고 돌리는 법은 `ops/LOOP.md`(한 장)를 먼저 읽는다. 2026-11-29 사용자 판정으로 앞의 규칙은 `docs/archive/CLAUDE-2026-11-29.md`에 보관했다. 그 문서와 절차 문서들(`docs/change-process.md` 등)은 참고만 한다.

## 목표

- **우승.** 제출 동결 2026-12-04 22:59 UTC, 단판 탈락, 매치마다 7판 4선승.
- 메인 세션이 마음대로 정하고 진행한다(2026-11-29 사용자: "니 원하는 대로 해", "구시대적인 내 계획은 전부 무시"). 실제 변화가 먼저다. 결정과 시험에는 힘을 적게 쓴다. 지나친 신중함을 경계한다.

## 지키는 것 (이것만)

- **사용량:** 하루 사용량이 주간 사용량의 14%를 넘지 않게 한다(2026-11-29 사용자). 그 안에서 에이전트 수·모델·순서는 메인 세션이 정하고 동결 당일까지 쉬지 않고 돌린다(2026-11-29 사용자 "그냥 에이전트 자체는 니가 알아서 해", "당일까지"). 재는 법: `ops/agent_cost.py`로 대화 기록의 usage를 세어 `ops/cost_log.jsonl`에 적는다(알림의 토큰 수는 실제 사용량이 아님). 11-29 측정: 주간 10% ≈ API 가격 환산 $144 → 1% ≈ $14, 하루 14% ≈ $200(에이전트+메인 세션). 사용자가 보내는 사용량 화면으로 다시 맞춘다.
- **코드 구조는 유지한다**(`bots/v15/`: 모듈, `params.py` 스위치, `entries.py` 입구, `main_*.py` 올림 입구). 안을 고치는 것은 자유다.
- **올리기 간격:** 활성 판이 서버 정찰 판 35판(5장) 이상을 받기 전에는 새 판을 올리지 않는다(2026-11-29 사용자 의견 "서버 결과에 의해서 버전에 대한 우선순위가 변할수 있는거면 기다리는게 나은거 아닌가?"에 메인 세션이 따름). 짓기는 기다리지 않고 이어서 하고, 올릴 때는 지은 스위치를 모두 켠 메가믹스로 올리되, 로컬에서 섞인 판이 하나씩 켠 판보다 무너지지 않는지 먼저 본다(사용자 의견 2026-11-29 "메가믹스"; 예: `experiments/2026-11-29-v42/README.md`). 서버 판에서 스위치마다 켜짐·제 몫을 리플레이 표시로 세고, 잘못 켜지거나 손해인 것만 다음 판에서 끈다.
- **진척의 기준(2026-11-29 사용자):** 같은 상대에게 전에 진 지도를 이기면(L→W) 진척이다. `ops/flips.py` → `ops/flips.md`, 정찰 고리는 진 지도가 남은 상대(`ops/rechallenge.txt`)를 먼저 붙인다.
- **아이디어 출처(2026-11-29):** 공격/수비 × 모방(상위 7팀)/자체 가설 네 칸. 메가믹스마다 공격 스위치 하나 이상과 수비 하나 이상, 당분간 공격 쪽을 먼저 짓는다. 모방은 행동과 그 조건을 함께 옮긴다. 상위 팀 공부는 하루 한 번 새 판만 더한다.
- **올리기:** 짧은 안전 점검(로컬 몇 판 `--tle 10`: 예외 0, 시간 초과 0) 뒤 올리면 바로 활성이 된다. 활성 판은 `ops/state.json` `expected_active`, 올린 판은 `ops/our_versions.json`에 적는다. 대회 중 옛 판으로 되돌리지는 않는다(나쁜 것은 다음 판에서 뺀다).
- **보안(예외 없음):** 채점용 맵(sognefjord, aland, andoya, gotland, varanger)과 판정용 맵(lofoten, samso, inari)은 열거나 돌리거나 해독하지 않는다. 따로 둔 판은 `tools/replay/holdout.py`로 거르고 해독하지 않는다. `ops/cache/match_info*`는 출력하지 않는다. Florent 토큰은 네트워크 비밀로만 두고 `~/.fcode/credentials.json`은 자리표시다. 리플레이·5 MB 넘는 파일은 커밋하지 않는다.
- **커밋:** 작성자·커미터 `juntegral <jun0829park@gmail.com>`, 꼬리말 없음(2026-11-20 사용자). 브랜치 `claude/vibrant-noether-frsy52`.
- **보고:** 하루 한 번 KST 10:00 무렵(예약 "Florent daily report"). 첫 줄에 활성 봇에 실제로 들어간 동작 변화의 수와 이름. 좋게 말하지 않고 숫자로.
- 사용자의 말은 `docs/RULINGS.md`에 그대로 남긴다. 문서는 한국어, 식별자·명령·커밋은 영어.

## 도구 메모

- 로컬 대전: `.venv/bin/fcode run A B maps/<맵>.map26 --seed N --tle 10 --json --replay <scratch>`(fcode 2.6.0, 없으면 `python3 -m venv .venv && .venv/bin/pip install fcode==2.6.0`).
- 서버 표: `ops/challenge.py dissect`(보내기 스크립트 꼴 `experiments/2026-11-27-arg13-send/send2.sh`; 표를 낸 뒤 챔피언을 다시 활성으로).
- 정보·진 판: `ops/intel.py`, `ops/process_losses.py`. 정찰 고리 `ops/scout_loop.sh`(세션이 깨어 있을 때만 돈다).
- 올림 폴더: `experiments/2026-11-29-v31/mkup.py`(입구 이름을 더해 씀), 검사 `tools/upload_lint.py`, `tools/params_lint.py`.
- 리플레이 해독 `tools/replay/decode.py`, 그래프 `tools/replay/graphfeat.py`. 지렛대(r150 코어까지 이어진 Ti 하베스터) 정의는 `experiments/2026-11-26-lever-count/README.md`.
