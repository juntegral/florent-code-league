# 한 주기의 실행 순서 (오케스트레이터용 계약, 설계는 `docs/operations-v1.md`)

예약 작업이 깨우면 이것을 위에서부터 한다. 할 일이 없으면 4로 건너뛰고 짧게 끝낸다.

1. **동기화.** 두 레포 `git pull`. `python3 -I rules/epoch.py`: fcode 판이나 규칙 문서가 바뀌었으면 `python3 -I rules/run_probes.py`를 돌리고(실패가 있으면 그 규칙에 기대는 결정을 멈춘다), `doc:N` 인용을 `python3 -I rules/lint_citations.py`로 다시 본다. `OPERATOR.md`의 허가 수준과 새 의견을 읽고 `OPERATOR-LOG.md`에 답한다. `juntegral/judgment-node-tree`의 `RESEARCH-CHANNEL.md`에서 새 R 항목을 본다.
1¼. **자료조사 감시(2026-11-20 v3: 이슈와 PR).** 판단 노드 트리 원격에 `research/issue-*` 브랜치가 생기거나 그 브랜치에 새 커밋이 오는 것을 기다리는 백그라운드 셸이 살아 있는지 본다. 없으면 다시 띄운다(한 번에 최대 2시간). PR이 오면 메인 세션이 다음 순서로 처리한다: 인용을 `tools/verify_quotes.py`로 다시 대조한다 → 단위 폴더 밖을 건드리지 않았는지 본다 → 판정을 PR 댓글로 남긴다 → main에 합치고 이슈를 닫는다. 새 요청은 이슈(레이블 `research`)로 연다. 작동 방식은 판단 노드 트리의 `RESEARCH-SESSION-PROMPT.md` v3에 있다.
1½. **기계 점검.** `python3 -I ops/selfcheck.py`. 이상이 있으면 `ops/AUDIT.md`대로 감사 에이전트를 띄우고, 이상부터 처리한다.
2. **정보.** `python3 -I ops/intel.py` (래더 표, 우리 경기, 상위 팀 경기, 리플레이 받기·해독·특징, 상대 서류). 채점용 맵의 판은 받지 않는다.
2b. **진 판 꼬리표.** `python3 -I ops/process_losses.py`: `ops/losses_pending.jsonl`을 비운다. 판마다 `tools/replay/losstag.py`의 지표와 꼬리표(ECONOMY_RACE, SPIKE_STRANGLE, NO_STRIKE, STRIKE_FAILED, CORE_RUSHED, LATE_TITANIUM, EXECUTION; 규칙은 그 파일 머리말)를 `ops/loss_tags.jsonl`에 한 줄씩 쓰고, 지금 활성 판에서 같은 (상대, 꼬리표)가 3판 이상이면 `ops/gaps.jsonl`의 `auto:` 항목을 열거나 고친다. 채점용 맵 다섯과 따로 둔 판(`top5_holdout` 연습 대전, 상위 다섯 팀과의 lofoten·samso·inari)은 받지도 읽지도 않고 결과만 적는다. 새 판을 올리면 `ops/our_versions.json`에 그 판의 봇과 통신 배치를 한 줄 더한다.
2b′. **깊은 읽기(2026-11-20).** 모든 판은 자동 층(해독, 지표, 꼬리표, 검출기)만 거친다. 깊은 읽기(`docs/replay-reading-draft.md`의 기대 → 첫 이탈 → 상대의 수 → 다시 두기·작은 수읽기 표)는 아래에 해당하는 판만 한다. 한 주기에 몇 판인지는 정하지 않는다. 밀리지 않게 에이전트를 함께 돌린다.
   - 새로 본 상대 판(제출 버전)에게 진 첫 판.
   - 어느 검출기에도 걸리지 않은 진 판(원인이 아직 이름이 없는 판).
   - 서버 시험 중인 후보의 판(예측한 장면이 나왔나를 보는 판정).
   - 하루 한 번, 이긴 판 하나(계획된 승리인가 운인가).
   따로 둔 세트와 채점용 맵의 판은 여기서도 열지 않는다.
2c. **원리 대조(빼먹지 않음, 2026-11-20 사용자 지적).** 새로 열렸거나 아직 "미대조"인 격차, 그리고 서버로 보낼 후보마다 판단 노드 트리의 원리 카드에 대조한다. 순서는 이렇다. 선택 지도(`H1-selection-map/map.md`)의 갈림길 → 맞는 카드 → 그 카드의 성립 조건이 이 게임에서 서는가(규칙 장부로 읽음) → 서면 카드의 예측을 후보의 사전 등록 예측으로 쓴다. 서지 않으면 "적용 밖"과 그 까닭을 `principle` 칸에 적는다. 적용 기록은 `docs/tree-application.md`에 둔다(게임 전략과 관측 수치는 트리에 넣지 않는다).
3. **카드.** `docs/operations-v1.md` 6절의 고르는 규칙대로 둘까지:
   - 2b가 연 `auto:` 격차 항목 가운데 원리 대조(`principle`)가 "미대조"인 것을 본다. 같은 맵에 이긴 기준 판이 셋 이상이면 해부(`tools/replay/dissect.py`)로 처음 벌어진 곳을 더한다.
   - 장부 1위에 후보가 없으면 제안 에이전트 하나를 띄워 `loop/PROTOCOL.md`대로 한 반복(표적 상대 모드)을 돌리게 한다.
   - 1위 가설이 "해석 안 됨"이면 채널에 M 항목을 쓴다.
   - 서버 판정이 필요하면 연습 대전(K10, `ops/challenge.py`; 허가 3). 판정 규칙은 `docs/decisions.md` 2026-11-20 01:27 항목.
4. **기록.** `ops/digest/<날짜>.md`에 이 주기의 한 줄(무엇을 봤고, 무엇을 했고, 무엇이 막혔나). 두 레포 커밋·푸시. 사용자만 할 수 있는 일은 judgment-node-tree의 `USER-TODO.md`에.

지킬 것: 규칙을 말하는 새 문장은 규칙 장부(`rules/register.jsonl`)의 id나 `doc:N`을 단다. 장부에 없는 규칙에 기대는 결정은 먼저 탐침을 하나 더한다(`rules/README.md`). 에이전트 수는 묶지 않는다. 밀리는 일이 없는 선에서 함께 돌린다(2026-11-20 사용자 지시: 큐가 병목이 되면 안 된다). 한 주기의 벽시계 50분 안. 채점용 맵 다섯은 출시 평가 밖에서 쓰지 않는다. 허가 수준을 넘는 행동(연습 대전, 활성화, 제출)은 하지 않는다.

예약 작업: "Florent operations cycle"(id `trig_01MQpBJXsXQ1t15JMao3HEMs`), 매시 55분(UTC), 이 세션으로 깨운다. 2026-11-19 사용자 지시("손이 닿지 않아도 계속 반복해서 진화")로 걸었다.
