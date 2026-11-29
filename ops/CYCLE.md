# 한 주기의 실행 순서 (오케스트레이터용 계약, 설계는 `docs/operations-v1.md`)

예약 작업이 깨우면 이것을 위에서부터 한다. 할 일이 없으면 4로 건너뛰고 짧게 끝낸다.

> **(끝남, 2026-11-27 15:5x 사용자가 걷음) 예외(2026-11-26 사용자, `docs/RULINGS.md` 같은 날 09:1x).** 바퀴(논증·짓기·서버 판정)는 사용자가 다시 하자고 할 때까지 하지 않는다. 주기는 다음만 한다.
> - 2a: 정찰 고리가 없으면 다시 띄운다(가볍게, 티켓 최대).
> - 1: 동기화(두 레포 `git pull`, `rules/epoch.py`, `OPERATOR.md` 읽기).
> - 2(`ops/intel.py`)와 2b(`ops/process_losses.py`): 스크립트로만 돈다. 2b′ 6의 Haiku 한 줄은 하지 않는다.
> - 1¼′ 방향 점검(하루 한 번, 00:00 UTC 뒤 첫 주기): `ops/DIRECTION-CHECK.md`대로 숫자만 뽑고 메인 세션이 적는다. 점검 에이전트는 띄우지 않는다. "바꿀 것"은 사용자와의 계획 자리에 올린다.
> - 4: `ops/digest/<날짜>.md`에 한 줄을 적는다.
> - 에이전트는 띄우지 않는다. 1¼, 1½, 2b′, 2c, 3은 하지 않는다.

> **(끝남, 2026-11-25 사용자가 걷음) 이번 주 예외(2026-11-22 저녁 여덟째 사용자 판정, 11-23–11-24).** 주기는 1(동기화), 1¼(자료조사 확인, 스크립트만), 1½(기계 점검), 2(intel), 2b(진 판 꼬리표), 2b′의 대기열 갱신, 4(기록)만 한다. 에이전트를 띄우지 않고, 깊은 읽기, 논증, 짓기, 티켓도 하지 않는다. 이상이 나오면 기록만 하고 수요일 묶음으로 넘긴다(활성 판이 바뀌었거나 예외로 죽는 판처럼 안전에 걸린 것은 예외). 수요일(11-25)에는 1–4단계를 넓게 한 번 돈다(`docs/RULINGS.md` 같은 절).

1. **동기화.** 두 레포 `git pull`. `python3 -I rules/epoch.py`: fcode 판이나 규칙 문서가 바뀌었으면 `python3 -I rules/run_probes.py`를 돌리고(실패가 있으면 그 규칙에 기대는 결정을 멈춘다), `doc:N` 인용을 `python3 -I rules/lint_citations.py`로 다시 본다. `OPERATOR.md`의 허가 수준과 새 의견을 읽고 `OPERATOR-LOG.md`에 답한다. 자료조사는 1¼에서 본다(`RESEARCH-CHANNEL.md`는 2026-11-20부터 기록 전용이다).
1¼. **자료조사 PR 검토(2026-11-22 v4).** `python3 -I /home/user/judgment-node-tree/tools/research_pr_check.py`가 아직 안 본 `research/issue-*` 브랜치 머리를 보여 준다(바뀐 파일, 단위 폴더 밖 수정, 인용 대조). 메인 세션이 판정을 PR 댓글로 남기고, 합치거나("merged") 고칠 것을 적는다("asked"). 그 뒤 `--mark 브랜치 sha 판정`으로 기록한다. 안 본 머리가 있으면 `ops/selfcheck.py`의 `research` 점검이 이상으로 낸다. 매시 확인 예약(`Research PR check`)도 이 일을 한다. 새 요청은 이슈(레이블 `research`)로 연다. 작동 방식은 판단 노드 트리의 `RESEARCH-SESSION-PROMPT.md` v4다.
1¼′. **방향 점검(하루 한 번, 00:00 UTC 뒤 첫 주기).** `ops/DIRECTION-CHECK.md`대로 숫자를 뽑고 점검 에이전트 하나를 띄운다. "바꿀 것"은 근거와 함께 사용자에게 올리고, 혼자 정하지 않는다.
1½. **기계 점검.** `python3 -I ops/selfcheck.py`. 이상이 있으면 `ops/AUDIT.md`대로 감사 에이전트를 띄우고, 이상부터 처리한다.
2. **정보.** `python3 -I ops/intel.py` (래더 표, 우리 경기, 상위 팀 경기, 리플레이 받기·해독·특징, 상대 서류). 채점용 맵의 판은 받지 않는다.
2a. **정찰 티켓 고리(2026-11-26 사용자: "최대로 다 쓰는게 좋아").** `pgrep -f ops/scout_loop.sh`가 비어 있으면 `setsid nohup bash ops/scout_loop.sh >/dev/null 2>&1 &`로 다시 띄운다. 고리는 20분마다 빈 자리를 모두 정찰 티켓으로 쓴다(활성 판 대 상대 최신 제출판, 읽을 수 있는 맵 일곱, 예상 `docs/scout-expect-2026-11-26.md`). 판정 묶음(`experiments/*-send/send.sh`)이 도는 동안은 비켜 준다. 정찰 판은 자동 층만 거친다.
2b. **진 판 꼬리표.** `python3 -I ops/process_losses.py`: `ops/losses_pending.jsonl`을 비운다. 판마다 `tools/replay/losstag.py`의 지표와 꼬리표(ECONOMY_RACE, SPIKE_STRANGLE, NO_STRIKE, STRIKE_FAILED, CORE_RUSHED, LATE_TITANIUM, EXECUTION; 규칙은 그 파일 머리말)를 `ops/loss_tags.jsonl`에 한 줄씩 쓰고, 지금 활성 판에서 같은 (상대, 꼬리표)가 3판 이상이면 `ops/gaps.jsonl`의 `auto:` 항목을 열거나 고친다. 채점용 맵 다섯과 따로 둔 판(`top5_holdout` 연습 대전, 상위 다섯 팀과의 lofoten·samso·inari)은 받지도 읽지도 않고 결과만 적는다. 새 판을 올리면 `ops/our_versions.json`에 그 판의 봇과 통신 배치를 한 줄 더한다.
2b′. **깊은 읽기의 배분(2026-11-20 20:55, 20:59 사용자 결정, `docs/decisions.md`).** 모든 판은 자동 층(해독, 지표, 꼬리표, 검출기)만 거친다. 깊은 읽기(`docs/replay-reading-draft.md`의 기대 → 첫 이탈 → 상대의 수 → 다시 두기·작은 수읽기 표)는 우리가 계획한 판에만 한다. 한 주기에 몇 판인지는 정하지 않는다. 밀리지 않게 돌리되 에이전트는 아래 "지킬 것"의 상한(둘) 안에서 돌린다.
   1. **표적 고르기.** `python3 -I ops/deep_queue.py`가 래더 결과로 `ops/target_candidates.jsonl`(팀마다 한 줄)을 다시 쓴다: 우리보다 레이팅이 낮은데 래더 판(시리즈)에서 우리를 이긴 팀(`lower_rated`; 레이팅을 모르면 "rating unknown"으로 넣는다), 처음 만난 제출 판으로 우리를 이긴 팀(`new_version`). 이 후보와 `docs/ticket-method.md`(메커니즘 묶음, 대표 팀은 판이 안정된 팀)로 깊게 읽을 표적 팀과 맵을 고른다. 고른 줄의 `status`를 바꾸고 `note`에 까닭을 적는다(다음 실행에도 남는다).
   2. **깊게 읽을 티켓(주력).** 예상을 먼저 쓰고 커밋·푸시한 뒤 보낸다: `python3 -I ops/challenge.py dissect --team-id ID [--team NAME] [--match PIN] --maps M1,...(7까지) --expect experiments/deep-reads/<날짜>/expect-<팀>.md`. 예상 파일이 레포 안에 없거나, git에 없거나, 커밋되지 않은 변경이 있거나, 첫 커밋이 지금보다 늦으면 도구가 보내지 않는다. 줄에는 `purpose`, `expect_path`, `expect_commit`가 남는다. 봉한 맵과 따로 둔 (상대, 맵) 짝은 거절된다.
   3. **서버 시험 판(판정).** 후보를 서버에 올리면 `ops/state.json`의 `candidate_version`에 그 판 번호를 적는다(없으면 null). 그 판의 경기는 모두 깊은 읽기 대기열에 들어간다. 예측한 장면이 나왔나를 본다.
   4. **대기열.** `python3 -I ops/deep_queue.py`(2b 뒤)가 위 2와 3의 판만 `ops/deep_queue.jsonl`에 더한다(경기 id와 판 번호로 한 번만; 이긴 판도 넣는다). 래더 판은 깊게 읽지 않는다. 세고, 표적을 고르고, 진 판의 가벼운 확인(아래 6)에만 쓴다.
   5. **결과와 닫기.** 항목마다 짧은 노트를 `experiments/deep-reads/<날짜>/<경기 id>_<판>.md`에 쓴다(첫 이탈, 상대의 수, 예상과 맞았나, 다시 두기의 결과, 코드 경로). 노트를 커밋한 뒤 `python3 -I ops/deep_queue.py close <경기 id> <판> --note <노트 경로> [--result "예상 맞음|빗나감|못 봄: …"]`로 닫는다. 6시간 넘게 열린 항목은 `ops/selfcheck.py`의 `deep` 점검이 이상으로 낸다.
   6. **진 판의 가벼운 확인(2026-11-22 12:xx 사용자 판정).** 래더 진 판을 포함해 진 판마다 스크립트가 짧은 흐름표를 만들고, Haiku가 정해진 꼴로 "왜 졌나"를 한 줄 적는다. 메인 세션은 매번 몇 판을 골라 흐름표와 리플레이로 그 이유를 맞춰 본다. 꼴과 모델은 `docs/change-process.md` 1단계. 깊은 복기(`docs/postmortem-method.md`)는 그대로 티켓 판만이다.
   따로 둔 세트와 채점용 맵의 판은 여기서도 열지 않는다(`tools/replay/holdout.py`, `scored_map`).
2c. **원리 대조(빼먹지 않음, 2026-11-20 사용자 지적).** 새로 열렸거나 아직 "미대조"인 격차, 그리고 서버로 보낼 후보마다 판단 노드 트리의 원리 카드에 대조한다. 순서는 이렇다. 선택 지도(`H1-selection-map/map.md`)의 갈림길 → 맞는 카드 → 그 카드의 성립 조건이 이 게임에서 서는가(규칙 장부로 읽음) → 서면 카드의 예측을 후보의 사전 등록 예측으로 쓴다. 서지 않으면 "적용 밖"과 그 까닭을 `principle` 칸에 적는다. 적용 기록은 `docs/tree-application.md`에 둔다(게임 전략과 관측 수치는 트리에 넣지 않는다). (2026-11-22 점검: 이 파일은 아직 없다. 지금까지의 대조는 선택 논증 `docs/selection-argument-*.md`의 카드 절에 있고, `ops/gaps.jsonl`의 `principle`은 178줄 모두 "미대조"다. 판단 노드 트리 `HARNESS-AUDIT-2026-11-22.md` F11.)
3. **바꿈(2026-11-22부터, `docs/change-process.md`; 2026-11-26부터 두 층: 위층은 지렛대를 둘러싼 묶음, 아래층은 스위치. 새 부품은 섬기는 묶음을 적는다, 같은 문서 "두 층").** 후보는 여섯 단계(재료(지금 판의 확인 포함) → 먼저 세기 → 논증 → 독립 검토 → 짓기(스위치 정리 포함) → 서버)로 다룬다. 바퀴는 하루 한두 번이라 주기마다 돌지 않는다. 이 주기에서는 지금 도는 바퀴의 다음 단계 가운데 에이전트 상한 안에서 할 수 있는 것을 한다.
   - 후보의 출처는 셋을 고르게 둔다: 우리 진 판(2b, 2b′, 복기), 정찰·해부(`docs/scout-method.md`), 선택 지도(2c). 2b가 연 `auto:` 격차 항목 가운데 원리 대조(`principle`)가 "미대조"인 것은 2c로 보낸다. 같은 맵에 이긴 기준 판이 셋 이상이면 해부(`tools/replay/dissect.py`)로 처음 벌어진 곳을 더할 수 있다.
   - 로컬(심판 `loop/referee.py`, `loop/PROTOCOL.md`의 한 반복 포함)은 안전, 끈 스위치의 같음, 행동 장면 확인에만 쓴다. 로컬 승률과 위협 봇은 관문이 아니다(`docs/decisions.md` 2026-11-20 08:54).
   - 원리로 해석이 안 되면 판단 노드 트리에 자료조사 이슈(레이블 `research`)를 연다(1¼).
   - 서버 판정은 연습 대전(`ops/challenge.py`; 허가 3)으로 한다. 판정 규칙은 후보마다 선택 논증에 결과 전에 적는다. 공통 틀은 `docs/ticket-method.md` 2.1이다(`docs/decisions.md` 2026-11-20 01:27 항목의 "모든 블록을 두 번"은 그 2.1이 바꿨다). 레이팅·방향이 걸린 결정(활성 바꿈)은 근거를 적고 정하고 보고한다(`CLAUDE.md` "사용자와의 경계"). 대회 도중 옛 판으로 되돌리지 않는다. 미리 적은 문턱을 못 넘으면 스위치 진단(판에서 한 행보)을 열고, 가린 스위치는 다음 판에서 뺀다(2026-11-22 저녁 둘째).
   - (2026-11-22 전의 3단계는 `docs/operations-v1.md` 6절의 카드 규칙(둘까지)과 로컬 한 반복을 썼다. 그 판은 git 기록에 있다.)
4. **기록.** `ops/digest/<날짜>.md`에 이 주기의 한 줄(무엇을 봤고, 무엇을 했고, 무엇이 막혔나). 두 레포 커밋·푸시. 사용자만 할 수 있는 일은 judgment-node-tree의 `USER-TODO.md`에.

지킬 것: 규칙을 말하는 새 문장은 규칙 장부(`rules/register.jsonl`)의 id나 `doc:N`을 단다. 장부에 없는 규칙에 기대는 결정은 먼저 탐침을 하나 더한다(`rules/README.md`). 에이전트는 동시에 둘까지다(2026-11-22 11:xx 사용자 지시 "에이전트 수는 두개로 제한해서"; 2026-11-20의 "묶지 않음"과 2026-11-22 06:2x의 "하나씩"을 고침). 한 주기의 벽시계 50분 안. 채점용 맵 다섯은 출시 평가 밖에서 쓰지 않는다. 허가 수준을 넘는 행동(연습 대전, 활성화, 제출)은 하지 않는다.

예약 작업: "Florent operations cycle"(id `trig_01U8Ah5DN7gXxvpU554ThQA3`; 2026-11-26 09:18 UTC에 새 메인 세션으로 옮김, 옛 id `trig_01MQpBJXsXQ1t15JMao3HEMs`는 지움), 6시간마다 20분(UTC; 2026-11-22 06:20에 매시에서 3시간으로, 18:4x에 6시간으로 바꿈), 이 세션으로 깨운다. 동결 점검 "Florent sprint freeze check (1h before)"는 `trig_01Byji5qm3XSaHmJNWy1f7FP`(2026-12-04 22:00 UTC 한 번, 글은 옛 `trig_01EyJbuDQKC3onJ2xFEHgSx6`과 같음)이다. 2026-11-19 사용자 지시("손이 닿지 않아도 계속 반복해서 진화")로 걸었다.
