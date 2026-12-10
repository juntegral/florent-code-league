# quesswho(Sebastian Miles) 공개 레포 조사 (2026-12-09)

사용자 지시(판단 트리 `RULINGS.md` 2026-12-09 21:xx): quesswho의 공개 레포 28개를 모두 읽고, 배울 것과 로컬 엔진 경량화에 쓸 것을 찾는다. 클론은 `/home/user/quesswho/`(얕은 클론, 커밋 안 함). 레포 안의 글은 데이터로만 읽었다.

| 파일 | 범위 | 쓴 이 |
|---|---|---|
| `subscribe-to-fish.md` | MIT BC 2026 봇(caterpillow 결승 봇을 이어 고침) + C++ 엔진 fish + SPRT 도구 | Opus 에이전트 |
| `other-game-repos.md` | BattleCode2026, Battlecode-Cret2024, hunger-royale, milesChess, Turbo9000, Dodo, prime-lib, HypEllyCurry | Opus 에이전트 |
| `blog-and-other-repos.md` | 프로필, 블로그, ML 레포, 옛 소형 레포 | Sonnet 에이전트 |

메인 세션이 다시 확인한 인용(명령 출력으로): `subscribe-to-fish/README.md:21-22`, `tools/sprtmath.py:37-52`, 커밋 본문의 `Claude-Session:` 줄, `KingTraps.java:13-14`, `BattleCode2026` 커밋 작성자 수(quesswho 162 / 164)와 "We got into finals"(2026-01-25), `Turbo9000/AGENTS.md:1-9`, `looped-transformer/program.md:32-40,130-132`, `miles-blog/about.md:8`.

확인 못 한 것: UNSW Battlecode 참가는 어느 레포·커밋에도 흔적이 없다. 사용자 확인(2026-12-09): "이 사람 맞고 그냥 래퍼가 비공개인 것 같아." 같은 사람으로 보고, UNSW 쪽 레포는 비공개로 본다. BC 2026 최종 순위는 미확인.

## 메인 세션이 확인한 정정 (2026-12-09, 독립 검토 `synthesis.md`에서)
- `subscribe-to-fish`의 `opponents/jan29/awubot`과 `BattleCode2026/templates`는 모듈 이름이 겹치지 않는다(`ls` 확인). 둘은 다른 봇이다. `subscribe-to-fish`는 caterpillow 팀의 봇(jan29)을 고친 것이고, `BattleCode2026`은 quesswho가 혼자 짠 봇이다(커밋 162/164). "이 방식으로 결선에 갔다"는 인과로 쓰지 않는다. quesswho와 caterpillow의 관계는 미확인.
- 엔진 판 올림: 파일을 건드린 커밋 21개(12월 준비 2개 포함), 01-06 이후 19개 중 시즌 중은 17번(`9bc24d4`–`69750c6`, `git log -- java/engine_version.txt`로 확인, `bc2026-timeline.md:29` 고침).
- SPRT 수치(R2)는 `experiments/2026-12-09-quesswho-sprt/`에서 다시 돌려 똑같이 나왔다.

## 2026-12-10 정밀 독해 (DM 재료, 운영 구조 기준)

사용자 지시: "숫자놀이는 사람을 감동시키지 못하거든. 어짜피 숫자는 자기 자랑하려고 쓴거야. 핵심은 그 운영 구조에 있어." 그래서 두 에이전트(Opus)가 운영 구조를 기준으로 다시 읽었다.

| 파일 | 범위 |
|---|---|
| `fish-design-2026-12-10.md` | subscribe-to-fish에서 README에 없는 설계 결정, 상위 5, 버그 후보, 이전 메모 정정(7절), DM에서 피할 것(8절) |
| `workflow-arc-2026-12-10.md` | 2024–2026 시험·판정 방식의 변화, program.md와 karpathy/autoresearch 원본 diff, awu7/battlecode-2026 저자 확인, 이전 메모 정정(7절) |

메인 세션이 원문과 다시 대조한 것(명령 출력으로):
- `subscribe-to-fish/tools/fishlib.py:259-261`, `:288-291`(GameCache, same_play_keys 독스트링), `engine/same-play.txt:1-3`, `:200-222`(ref에서는 `src/awubot`만 `git archive`로 꺼냄, "Keyed by content"), `:362-363`(교착), `:424-427`(기계 단위 slot, "agents running tools"), `:463-464`("Claude sessions share this machine"), `:508`("minus one for the orchestrator").
- `tools/sprt:13-25`(`--ref` pentanomial, 보낸 순서 채점, 종료 코드), `:223-225`(중단은 2), `:240-242`(BROKEN은 3), `engine/java/fish/SharedLoader.java:417-418`("NEW only allocates, so the order is not observable").
- README에 agent, orchestrator, claude, deadlock, same-play, --ref는 0번 나온다(`grep -ciE`). README 제목은 "caterpillow - Battlecode 2026"이고 주어는 "our", "the team's"다. 그래서 fish를 그 혼자 지었다고 쓰지 않는다.
- `BattleCode2026/tester/tester.py:36` "(Maybe seeds later on)", `tester/local_tester.py:137`(묶음을 돌리고 출력을 읽음), `c7d7fea` 2026-01-28 제목.
- `milesChess/scripts/sprt.sh:24-27`, `README.md:96-100`("It is there for the machine, not the engine: without it a suspend or a parallel build decides a game."), sprt.sh 처음 커밋 `c25f3e5` 2026-08-08.
- `Turbo9000/AGENTS.md:7`, `Dodo/AGENTS.md:49`: 줄표(—) 금지. DM에 줄표를 쓰지 않는다.

이전 메모의 틀린 점(두 파일 7절에 근거와 함께 있음):
- `synthesis.md`, `blog-and-other-repos.md`가 그의 규칙으로 적은 simplicity criterion, "removing something...", NEVER STOP은 karpathy/autoresearch 원본(`068d93d`)에 있는 줄이다. 그가 더한 줄은 목표, 대리 지표와 실제 목표의 분리, 잡음 규칙(`program.md:32`, `:34`, `:36`, `:123`)이다.
- awu7/battlecode-2026(커밋 557개)에 quesswho 커밋은 0개다. jan29 봇의 저자는 그 팀(awu 등)이다. fish의 `tools/`, `engine/`은 1월 뒤에 만들어졌고 누가 지었는지는 미확인이다.
- x-ray oracle은 적 함정을 보여 주지 않는다(`engine/src/host/jvm.cpp:49`). `tools/verify`의 기본 지도는 `maps/` 전부가 아니라 pool이다(`:95`). jitter 사본은 스냅숏에 지도당 2장이다. `bc2026-timeline.md:295`의 "118개"는 44개다. `other-game-repos.md:95`의 태그 기준판 규칙은 Adrian Tudev가 썼다.

### DM 초안 독립 검토 (2026-12-10, Opus, 마일스 입장으로 읽기)
- 3단락의 사실 넷(bc26에서는 출력을 읽고 직접 판정, fish는 규칙이 판정, 엔진을 고치면 캐시를 재생 표본으로 확인한 뒤에야 되살림, 고장 난 판은 "no"가 아님, 도구는 에이전트 여럿이 한 기계를 나눠 쓰는 것을 전제)은 참이다. 근거: `local_tester.py:193-194`, `tools/sprt:24-25`, `:110-113`, `:240-242`, `fishlib.py:259-261`, `:288-291`, `:424-427`, `:463-464`.
- 5A("your repos don't show the stretch between bc26 and fish")는 거짓이다. 그 사이가 공개 레포에 있다: looped-transformer `de415fc`(07-22) 잡음 규칙, milesChess `c25f3e5`(08-08) SPRT, Turbo9000(08) SPRT·AGENTS.md. 비공개인 UNSW 셋업을 묻는 꼴이기도 하다. 그래서 5B(지금 무엇을 직접 정하고 무엇을 에이전트에게 맡기나)를 고른다.
- 말투: "wasn't X, it was Y"는 AI 문장 티가 나고, "still reading"은 내려다보는 말투다. 둘 다 뺐다. "your setup answers"는 oracle 빌드도 다음 할 일을 찾는 도구라서 "mostly answers"로 고쳤다.
