# 한 주기의 실행 순서 (오케스트레이터용 계약, 설계는 `docs/operations-v1.md`)

예약 작업이 깨우면 이것을 위에서부터 한다. 할 일이 없으면 4로 건너뛰고 짧게 끝낸다.

1. **동기화.** 두 레포 `git pull`. `python3 -I rules/epoch.py`: fcode 판이나 규칙 문서가 바뀌었으면 `python3 -I rules/run_probes.py`를 돌리고(실패가 있으면 그 규칙에 기대는 결정을 멈춘다), `doc:N` 인용을 `python3 -I rules/lint_citations.py`로 다시 본다. `OPERATOR.md`의 허가 수준과 새 의견을 읽고 `OPERATOR-LOG.md`에 답한다. `juntegral/judgment-node-tree`의 `RESEARCH-CHANNEL.md`에서 새 R 항목을 본다.
1½. **기계 점검.** `python3 -I ops/selfcheck.py`. 이상이 있으면 `ops/AUDIT.md`대로 감사 에이전트를 띄우고, 이상부터 처리한다.
2. **정보.** `python3 -I ops/intel.py` (래더 표, 우리 경기, 상위 팀 경기, 리플레이 받기·해독·특징, 상대 서류). 채점용 맵의 판은 받지 않는다.
2b. **진 판 꼬리표.** `python3 -I ops/process_losses.py`: `ops/losses_pending.jsonl`을 비운다. 판마다 `tools/replay/losstag.py`의 지표와 꼬리표(ECONOMY_RACE, SPIKE_STRANGLE, NO_STRIKE, STRIKE_FAILED, CORE_RUSHED, LATE_TITANIUM, EXECUTION; 규칙은 그 파일 머리말)를 `ops/loss_tags.jsonl`에 한 줄씩 쓰고, 지금 활성 판에서 같은 (상대, 꼬리표)가 3판 이상이면 `ops/gaps.jsonl`의 `auto:` 항목을 열거나 고친다. 채점용 맵 다섯과 따로 둔 판(`top5_holdout` 연습 대전, 상위 다섯 팀과의 lofoten·samso·inari)은 받지도 읽지도 않고 결과만 적는다. 새 판을 올리면 `ops/our_versions.json`에 그 판의 봇과 통신 배치를 한 줄 더한다.
3. **카드.** `docs/operations-v1.md` 6절의 고르는 규칙대로 둘까지:
   - 2b가 연 `auto:` 격차 항목 가운데 원리 대조(`principle`)가 "미대조"인 것을 본다. 같은 맵에 이긴 기준 판이 셋 이상이면 해부(`tools/replay/dissect.py`)로 처음 벌어진 곳을 더한다.
   - 장부 1위에 후보가 없으면 제안 에이전트 하나를 띄워 `loop/PROTOCOL.md`대로 한 반복(표적 상대 모드)을 돌리게 한다.
   - 1위 가설이 "해석 안 됨"이면 채널에 M 항목을 쓴다.
   - 서버 판정이 필요하면 연습 대전(K10, `ops/challenge.py`; 허가 3). 판정 규칙은 `docs/decisions.md` 2026-11-20 01:27 항목.
4. **기록.** `ops/digest/<날짜>.md`에 이 주기의 한 줄(무엇을 봤고, 무엇을 했고, 무엇이 막혔나). 두 레포 커밋·푸시. 사용자만 할 수 있는 일은 judgment-node-tree의 `USER-TODO.md`에.

지킬 것: 규칙을 말하는 새 문장은 규칙 장부(`rules/register.jsonl`)의 id나 `doc:N`을 단다. 장부에 없는 규칙에 기대는 결정은 먼저 탐침을 하나 더한다(`rules/README.md`). 에이전트는 한 번에 둘까지. 한 주기의 벽시계 50분 안. 채점용 맵 다섯은 출시 평가 밖에서 쓰지 않는다. 허가 수준을 넘는 행동(연습 대전, 활성화, 제출)은 하지 않는다.

예약 작업: "Florent operations cycle"(id `trig_01MQpBJXsXQ1t15JMao3HEMs`), 매시 55분(UTC), 이 세션으로 깨운다. 2026-11-19 사용자 지시("손이 닿지 않아도 계속 반복해서 진화")로 걸었다.
