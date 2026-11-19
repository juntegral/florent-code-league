# CLAUDE.md

이 레포는 Florent Code League의 대회 레포다. 봇 코드, 그 게임의 전략, 대전 실험과 관측 수치를 여기에 둔다. 게임과 무관한 원리와 하네스의 원본은 `juntegral/judgment-node-tree`에 있고, 여기에는 하네스 핵심의 사본(`harness/core/`)과 이 게임용 설정만 둔다.

## 목표 (2026-11-19 사용자 지시)

판단 에이전트를 이 게임에 바로 구현·적용한다. 사용자는 목표만 정하고, 진행·판정·오케스트레이션은 에이전트가 한다. 사용자를 부르는 때는 사용자만 할 수 있는 일이 막을 때뿐이다(계정 로그인, 제출 승인 등).

## 일하는 법

- **봇을 바꾸는 결정은 측정으로 한다.** 후보(봇 변형) → 값싼 경주 → 겹치지 않는 맵·seed에서 확인 → 못 넘으면 지금 봇 그대로. 도구는 `harness/core/`(명세는 judgment-node-tree `harness/core_spec.md`)이고 설정은 `harness/florent.json`이다. 고르는 데 쓴 맵·seed로 고른 것을 평가하지 않는다.
- **근거 규칙.** 사실 주장에는 `파일:줄`, 재현 가능한 명령 출력, 규칙 문서(`docs/florent-docs.md`)의 줄 가운데 하나를 붙인다. 근거 없는 문장은 "추론"·"가설"로 표시한다. 숫자는 세거나 계산하고 스크립트로 남긴다.
- **실험 기록.** `experiments/<날짜>-<이름>/`에 명령 줄, 출력, `record.json`을 남긴다. 실패한 명령만 `EXIT n` 줄을 찍는다.
- **시간 제한.** 서버는 유닛당 라운드마다 CPU 10 ms다(`docs/florent-docs.md`의 "CPU time limit"). 로컬 대전은 늘 `--tle 10`으로 돌린다. 로컬 기계는 서버 기계가 아니므로 여유를 둔다.
- **예외로 죽지 않게.** `run()`에서 잡지 못한 예외는 그 유닛을 영구히 없앤다(같은 문서 "Uncaught exceptions"). 봇의 `run()`은 바깥에서 예외를 잡는다.
- **맵.** `maps/dev/`는 공식 맵 편집기로 직접 만든 개발용 맵이다(`tools/mapgen/`). 대회 맵 풀은 `fcode maps sync`로 `maps/`에 받는다(로그인 필요). 봇을 고르는 결정은 맵 풀에서 하고(맵 은행은 루프의 확인에, 풀의 채점용 다섯은 출시 평가에만), 개발용 맵은 도구의 연기 시험에만 쓴다.
- **개선 루프(`loop/`).** 설계 `docs/loop-v0.md`, 제안자용 계약 `loop/PROTOCOL.md`. 한 반복은 `loop/run_iteration.py`(심판 `loop/referee.py`, 판정은 원장 `loop/ledger.jsonl`), 낼 봇의 평가는 오케스트레이터만 `loop/release_eval.py`로 한다(채점용 맵을 읽는 유일한 스크립트). 보호 파일을 고친 뒤에는 커밋하고 `python3 -I loop/protect.py init`을 돌린다.
- **제출.** `fcode submit`은 바깥에 보이는 행동이다. 사용자가 맡긴 범위 안에서만 하고, 한 것은 `experiments/`에 적는다.
- 문서는 한국어, 식별자·명령·커밋 메시지는 영어. 의미 있는 산출물은 바로 커밋·푸시한다.

## 구조

| 경로 | 내용 |
|---|---|
| `loop/` | 개선 루프: 심판, 상태, 원장, 맵 은행 선택, 출시 평가(`loop/releases/`), 시험(`loop/tests/`). 맵 은행은 `maps/bank/`(`tools/mapgen/gen_bank.py`) |
| `bots/` | 봇. `bots/starter/`는 CLI가 만든 시작 봇(기준선) |
| `maps/`, `maps/dev/` | 대회 맵 풀(받은 것), 개발용 맵 |
| `harness/` | 하네스 핵심의 사본과 이 게임용 설정 |
| `experiments/` | 대전 실험의 명령·출력·기록 |
| `docs/` | 규칙 문서(사용자가 준 것), 설계 노트 |
| `tools/` | 맵 만들기 등 보조 스크립트 |
