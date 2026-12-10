# quesswho(Miles)의 다른 레포 정리 — BC2024·BC2026·체스 엔진 등

작성 2026-12-09. 대상: `/home/user/quesswho/` 아래 읽기 전용 클론(공개 GitHub). 레포 안의 글은 데이터로만 읽었다.
기록 방식: 사실마다 `레포/경로:줄` 또는 명령 출력(아래 "명령" 표기)을 붙였다. 근거 없는 판단은 **추론**으로 표시.
히스토리: 모든 레포에 `git fetch --depth=500 origin`을 돌렸고, 커밋 수가 모두 500 미만이라 전체 히스토리를 본 것으로 본다
(명령: `git rev-list --count HEAD` → BattleCode2026 164, Battlecode-Cret2024 12, hunger-royale 16, milesChess 129, Turbo9000 131, Dodo 433, prime-lib 6, HypEllyCurry 3).

## 0. UNSW Battlecode와의 관계

- 범위 레포 전체(+ subscribe-to-fish)에서 `unsw|australia|sydney`를 대소문자 무시로 찾았으나 0건(명령: `grep -rIil "unsw\|australia\|sydney" ...` 출력 없음). 커밋 메시지에도 없음.
- BattleCode2026의 커밋 메시지는 "Submitted sprint2 bot", "Final submit for quals :pray:", "We got into finals, now lets rewrite vision"(명령: `git -C BattleCode2026 log`, 2026-01-19, 01-24, 01-25)로, MIT Battlecode 2026 일정(스프린트 → 예선 → 결선)과 맞는다(**추론**: 대회 이름은 레포에 직접 적혀 있지 않음. 게임 요소 rat king·baby rat·cat·cheese가 `BattleCode2026/templates/RobotPlayer.java.j2:17-26`, `TODO.md:1-60`에 나옴).
- 결론: **이 범위의 어떤 레포도 UNSW Battlecode와 연결되지 않는다.** 사용자가 본 UNSW 사다리 기록은 레포로 확인할 수 없다(미확인).

## 1. BattleCode2026 (Java, 2025-12-08 → 2026-02-08)

**누가.** 164커밋 중 quesswho 162, "Sebastian Miles" 1(README 수정), Olle Lapidus 1(`cheese_research.ipynb`, "cheese research mmmmmmmm" 2026-01-08)(명령: `git log --format='%an'` 집계·`git log`). 실질적으로 **혼자 짠 봇**이고 팀원은 조사 노트북 1개 정도(**추론**, 커밋 수 근거).

**구조: Jinja 코드 생성.**
- 봇 코드는 `templates/*.java.j2`에 있고 `generator/jinja.py`가 Java를 만든다(`BattleCode2026/README.md:1-4`). 템플릿 21개, 합 약 5.4천 줄(명령: `wc -l templates/*`; BabyMicro 675, Baby 548, Pathing 538, King 444, Vision 385줄).
- 이 틀은 2025년 팀 Om Nom의 것을 가져왔다고 적혀 있다: Makefile(`Makefile:1-4`), `clone.sh`(`clone.sh:2-5`), jinja 파서(`generator/jinja.py:1-4`).
- 생성기가 하는 일: 시야 반경 안의 모든 칸을 펼친 변수로 만들고(`templates/Vision.java.j2:14`), 8방향 90° 시야 원뿔 칸 목록을 미리 계산(`generator/jinja.py:367-434`, `:568-586`), 나선 경로 표(`generator/jinja.py:217-218`, IvanGeffner BC25 참조), 공유 배열 통신 스키마를 비트 단위로 배치(`generator/jinja.py:48-59`, `:103-134`). BFS도 템플릿 루프로 펼친다(`templates/Vision.java.j2:269-294`, `:302-335`).
- `{% debug %}` 태그가 줄번호 붙은 println을 만든다(`generator/jinja.py:18-45`). prod 모드 스위치(`Makefile:33-43`).
- 생성된 파일은 읽기 전용으로 써서 손으로 고치지 못하게 한다(`generator/jinja.py:466-475`).
- 바이트코드 아끼기가 커밋의 큰 몫: "200 bytecode optimization", "500 bytecode opt in some cases with inlining", "About 1000 bytecode improvement by doing more stuff in BFS..."(명령: `git log`, 01-11, 01-12, 01-28). 구간별 바이트코드 측정 훅(`templates/Baby.java.j2:43-45`, `:176-183`, `templates/Debug.java.j2:29-35`), 남은 바이트코드로 마이크로를 끊는 문턱(`templates/BabyMicro.java.j2:117`, `:143`). 난수는 32768바이트 표를 문자열 상수로 박음(`templates/gen_random_table.py:5-12`, 커밋 "Terrible way to do this, but we got some kind of seed for our bot" 01-19).

**전략·부품.** 템플릿 이름이 곧 부품 목록이다: Comms, Vision, Pathing, Explore, SymmetryManager, EnemyTracker, CheeseMineTracker, CatManager, King/KingMicro, Baby/BabyMicro(명령: `ls templates`).
- 마이크로는 상태기계("State machine micro" 01-11)와 칸별 평가 `MicroInfo`(`templates/BabyMicro.java.j2:368-392`). 거리별 특수 경우를 템플릿으로 펼쳐 "ratnap 당할 수 있나"를 판정(`:494-552`).
- 준비 노트(`postmortems/notes.txt`): 지난 대회 상위 팀에서 배울 것 목록 — XSquare 마이크로(`:5-6`), chenyx512 BC24 상태기계 마이크로(`:8-9`), 란체스터 법칙(`:13-14`), 스폰 계획 큐(`:39-47`), 지역/전역 시야를 비트마스크로(`:49-57`, 대칭 판정에 씀), Om Nom식 경로 = 버그 이동 시뮬 → BFS 보정 → 탐욕 선택(`:59-65`), `setTimelineMarker` 디버그(`:75-76`). 상위 팀 포스트모템 PDF 2개를 레포에 둠(`postmortems/Confused_2025_Postmortem.pdf`, `Om_nom_2025_Postmortem.pdf`).
- TODO.md에 남은 과제: 미로 지도에서 막힘(`TODO.md:10-12`), ratnap 판정 조건(`:27-29`), 안 보이는데 체력이 줄면 뒤에 적이 있다는 추론(`:50-52`) 등.

**시험 도구.**
- `make test BASELINE=<봇>` → `tester/tester.py`가 local 또는 Modal(클라우드)로 돌린다(`Makefile:60-62`, `tester/tester.py:20-34`).
- 로컬: 지도 목록을 코어 수/2로 나눠 병렬로, **자리를 바꿔 두 번** 돈다(`tester/local_tester.py:139-142`). 지도별로 "양쪽 다 이김/짐/갈림"을 보고(`:168-191`). 지도 목록은 24장(명령: `wc -l tester/maps.txt`) → 한 번에 48판(**추론**).
- Modal: `tester.map(...)`으로 지도×자리 판을 클라우드 함수에 뿌린다(`tester/modal_tester.py:142-147`), 리플레이는 Modal 볼륨에 모은다(`:120-121`, `Makefile:67-68`).
- 디버그 빌드에서는 예외가 나면 **바로 기권**(`templates/RobotPlayer.java.j2:34-37`, 주석 "We should always fix exceptions"), 시험기는 기권을 크게 표시하고 로그를 찍는다(`tester/local_tester.py:101-103`). 예외를 숨기지 않고 시험판에서 진 판으로 드러내는 장치.
- 버전 관리: 봇 스냅샷을 `java/src/bot12..bot16, quals, sprint2, rushbot, traps, nocatbait, backwardBFS` 폴더로 복사(명령: `git ls-files java/src`), `clone.sh`가 패키지명을 바꿔 복사(`clone.sh:34-43`). 커밋 메시지에 대 이전판 승률을 적는다: "91% winrate against previous"(01-10), "77% winrate against bot7"(01-17), "68% winrate against quals"(01-27), "Current wins 53% against bot17, wins 45% against bot16. Maybe time to start again at bot16"(01-28)(명령: `git log`). 판 수·신뢰구간은 적지 않는다. 24장×2=48판 기준이면 ±14%p 정도 오차(**추론**, 이항 2SE).

**일한 방식.** 2026-01-06 ~ 01-29에 집중(일 최대 12커밋, 명령: `git log --date=short | uniq -c`), 커밋 시각이 자정~새벽 3시에 몰림(명령: 시간대 집계 00시 8, 01시 12, 02시 15, 03시 13). 공항·비행기 안 커밋("during flight to Porto", "at Ponta Delgado airport", 01-28/29). 브랜치 `new16` 머지(HEAD `df7e6e1`).
**AI 사용 흔적 없음**: 커밋 본문·파일에 claude/copilot/agent 흔적 0(명령: `git log --format=%B | grep -iE "co-authored|claude|copilot|codex|gpt|agent|cursor"` 출력 없음). 커밋 문체도 짧고 구어체.

**subscribe-to-fish와 비교(훑어보기만).** subscribe-to-fish는 다른 팀 봇(awu7/battlecode-2026의 `jan29` 태그)에서 시작해 C++ 엔진 "fish"와 짝 SPRT로 키운 단일 커밋 스냅샷이다(`subscribe-to-fish/README.md:1-8`, `:12-16`, `:20-22`; 커밋 1개 2026-11-25). BattleCode2026의 48판 승률 비교와 달리 "자리 바꾼 짝 + SPRT + 새 시드"로 판정한다(`subscribe-to-fish/README.md:20-22`). 즉 이 사람의 시험 방법은 BC2026(2026-01) → 체스(2026-08) → fish(2026-11) 순으로 엄격해졌다(**추론**, 날짜 순서 근거).

## 2. Battlecode-Cret2024 (Java, 2024-01-17 → 02-07)

- MIT BC2024 스캐폴드 그대로(`Battlecode-Cret2024/README.md:1-3`). 12커밋 모두 quesswho(명령).
- 봇 폴더 7개: `cretplayer1, 1_1, 2, 2_1, 2_2, 2_3, defensive`(명령: `git ls-files src`). 마지막 `defensive`는 11파일 약 2.2천 줄, 역할 Enum `MINION/BUILDER/GUARDIAN`(`src/defensive/Role.java:3-6`), 깃발 배치(`FlagPlacement.java` 326줄), 버그 이동(`Pathfinder.java:108` 호출부 `bugNavTwoDirection`).
- 마이크로는 XSquare(IvanGeffner) BC23 방식을 참조: "xsquare micro: evaluate/update each direction separately" + 링크(`src/cretplayer2_3/Minion.java:694-695`), 마지막 커밋 "Testing xsquared micro"(02-07).
- 시험 도구·지도 스크립트 없음(파일 65개, 명령: `git ls-files | wc -l`). 2026년 레포의 도구들은 2024 이후 새로 갖춘 것(**추론**). notes.txt의 "Something that held me back last year was the spawning"(`BattleCode2026/postmortems/notes.txt:39-41`)은 2025년 참가를 가리킨다(**추론**: 2025 레포는 범위 밖·미확인).

## 3. hunger-royale (TypeScript, 2026-11-26 하루)

- **봇 대회가 아니다.** 강의실용 게임이론 시뮬레이션·토너먼트 웹앱: 학생이 폰에서 전략 슬라이더(공격성, 피해 대 방어)를 정하고 실시간으로 겨룬다(`hunger-royale/README.md:1-3`). 구조: 공유 결정적 시뮬 엔진 `src/shared/`, Express+WebSocket 서버, React 클라이언트(학생/프로젝터/PIN 호스트 화면)(`README.md:5-12`).
- LaTeX 과제 설명: 줄어드는 원형 경기장, 전략 (a,d)∈[0,1]², Hawk–Dove 기준선, 몬테카를로+복제자 동역학(`docs/first-project-description.tex:13-16`, `:25-31`, `:46-52`). 저자 "Erik Albinsson, Sebastian Miles"(`:15`) — 대학 수업 프로젝트(**추론**).
- 16커밋이 15:10~17:42 사이(명령: `git log --date=iso`), 약 2.3천 줄(명령: `wc -l`). 짧은 시간에 서술형 커밋 메시지로 완성 → AI 도움을 받았을 가능성(**추론**, 커밋 꼬리말 등 직접 흔적은 없음).
- 시드 고정 난수(`src/shared/simulation.ts:32`)로 결정적 시뮬. 우리에게 옮길 것은 거의 없음.

## 4. milesChess (C++, 2024-07 → 2024-11, 다시 2026-08-06 → 08-09)

- 기능: 단계별 수 생성, MVV-LVA, 반복 심화, TT, 열망 창, 정지 탐색, PVS, 체크 연장, 특이 연장, multi-cut, 5개 말 테이블베이스(`milesChess/README.md:102-122`).
- **2024년 단계**: perft로 수 생성을 맞추며 시작("Perft(1)…Perft(3)…perft(4) is now 2 moves away…Perft(6)" 2024-08-10~17, 명령: `git log`). 속도 주장도 커밋에 숫자로: "TT cutoff, improves speed by ~50%", "Caching pawn structure evaluation, ~10% speed up"(2024-10).
- **2026-08 단계(4일, 약 40커밋)**: 측정 도구 4종을 README 표로 정리 — `make bench`(~10초, 고정 시간 깊이), `benchcmp`(두 빌드 비교, 시간·깊이 모드 교차, 중앙값), `tactics`(EPD 퍼즐), `sprt`(시간 단위, Elo)(`README.md:14-26`). 기준판은 임시 git worktree에서 빌드해 작업 트리를 건드리지 않는다(`README.md:16-19`, `scripts/build_ref.sh`).
- benchcmp 해석표: "시간 모드 깊이↑+깊이 모드 노드 같음 = 속도 향상", "깊이↓+노드 같음 = 평가/수생성이 비싸짐" 등(`README.md:57-62`). 깊이 고정 모드의 노드 수는 정확히 재현됨 → 같은 트리를 걸었는지 검사(`README.md:42-44`).
- SPRT: fastchess, UHO 오프닝 책, **자리 바꿔 같은 오프닝 두 번**(`scripts/sprt.sh:79-88`), elo0=0/elo1=5, α=β=0.05, normalized(`:90`), 판정 끝난 판 조기 종결(`:91-92`), 시간 여유 500ms(머신 잡음 때문, `:42-45`), 코어 2개 남김(`:46-48`).
- 테스트(ctest): perft(단계별/일괄 두 경로 모두 기준값과 일치, `tests/test_perft.cpp:10-24`), **평가 색 대칭**(판을 뒤집고 색을 바꿔도 점수 같아야, `tests/test_eval_symmetry.cpp:15-17`), FEN, 50수, zobrist, UCI, 퍼즐, 엔드게임(명령: `ls tests`). 대칭 테스트가 실제 버그를 잡음: "Added regression testing for color symmetry" → "Fixed asymmetric evaluation for different colors."(2026-08-08).
- 커밋 제목에 SPRT 결과: "Killer move heuristics +117 +/- 24.14", "History heuristics: +106 +/- 22 elo", "SEE pruning in quiesence search: +37.52 +/- 15.02"(2026-08-09).
- AI: `.gitignore`에 `.claude/`(`milesChess/.gitignore:8`), 머지 "Merge branch 'worktree-fix-warnings'"(2026-08-08). Claude Code를 쓴 정황(**추론**; 커밋 꼬리말은 없음).

## 5. Turbo9000 (Rust, 2026-08-10 → 09-19, 3인 팀)

- 작성자: quesswho 76 + "Sebastian Miles" 25(같은 사람의 웹 머지로 보임, **추론**) + Adrian Tudev 24 + copilot-swe-agent[bot] 6(명령). PR 기반(#5…#52), 커밋 제목은 `area: 동사구` 꼴("search: prune with a null move (#34)").
- 구성: `engine/`(movegen, search, ttable, nnue, perft), `uci/`, `datagen/`(자가 대국으로 학습 자료, 오프닝 책 생성), `tools/trainer`(bullet 기반 NNUE 학습, CPU 백엔드는 본인 포크)(명령: `git ls-files`, `tools/trainer/README.md:1-24`). NNUE `768x4 -> 512x2 -> 8`, 킹 버킷·출력 버킷(`tools/trainer/README.md:3-6`, `engine/src/nnue.rs:6-34`).
- **AGENTS.md(에이전트 지시문)**: 의존성 추가 금지, 최소 변경, "요청한 것만 구현, 나중을 위한 옵션·헬퍼 금지", 주석 최소, em-dash 금지, fmt/clippy 없으니 `cargo test`로 확인(`Turbo9000/AGENTS.md:1-9`). Copilot 에이전트 커밋 6개 뒤 "Fix copilot mistakes."(2026-08-11), "tests: removed clanker test"(2026-09-02, `4bb95f1`). → **AI 에이전트를 쓰되 결과를 사람이 걸러낸다**(**추론**, 커밋 근거).
- 시험: `tools/sprt.sh`가 기본 기준판을 최신 `v*` 태그로(`tools/sprt.sh:6-15`), 기준판을 worktree에서 빌드해 sha별로 캐시(`:36-42`), elo1=10, 자리 바꿔 2판(`:44-51`). 버전 규칙: 새 NNUE나 큰 변경마다 버전 올리고 머지 커밋에 태그 → 다음 SPRT 기준(`README.md:41-49`).
- 커밋 본문에 SPRT 출력과 속도 측정을 그대로 붙인다: 예) "Games: 1400 … Elo: 26.36 +/- 15.63 … LLR 2.98"(`f6f5077`), "1.38 to 1.65 Mnps over six positions at depth 15"(`46cdf67`)(명령: `git log --format=%B`).
- **속도 최적화 기록**(`6063d1f` "movegen: cut a quarter of the instructions per node"): 두 번 돌던 생성기를 한 번으로, 루프 안 판단을 인자로 끌어냄, popcnt 없는 타깃이라 blsr 검사, 비싼 위험판은 킹이 움직일 때만 계산 → perft 113.0→147.4 Mnps, 탐색 2.98→3.12 Mnps, "measured interleaved and pinned", cachegrind로 명령 수 23.7%/4.4% 감소, "순서가 바뀌었으니 강도는 SPRT 뒤에 믿는다"(명령: `git show -s 6063d1f`).
- 통합 테스트가 탐색 예산의 성질을 고정: 노드 예산이 탐색을 멈추나, 예산이 크면 더 깊나, 따뜻한 TT에서 폭주하지 않나(`engine/tests/integration/budget.rs:5-7`, `:41-47`), 멀티스레드가 같은 메이트를 찾나·시계가 모든 스레드를 멈추나(`smp.rs:27-52`). CI는 push마다 build+test(`.github/workflows/ci.yml`), 퍼즐은 수동 실행(`puzzles.yml`).

## 6. Dodo (C++ 그래픽 엔진, 2020 → 2026-10)

- 게임 **시뮬** 엔진이 아니라 Vulkan 렌더링 엔진+에디터+복셀 게임(`Dodo/README.md:4-7`, `:25-29`). 433커밋 중 2026년 338(명령).
- AI: `CLAUDE.md`와 `.claude/skills/`(renderdoc GPU 디버그, slang 셰이더) 추가 커밋 "Initialize CLAUDE.md and renderdoc skills"(2026-04-14, `062e03d`, 1,924줄), `Co-Authored-By: Claude Sonnet 4.6` 커밋 3개(2026-06-07, 명령: `git log --grep=Claude`). AGENTS.md는 빌드 명령·구조·규칙(em-dash 금지 등)(`Dodo/AGENTS.md:1-57`, 특히 `:49`).
- 옮길 만한 것: ECS 컴포넌트 풀의 swap-remove O(1) 삭제(`Dodo/src/Core/ECS/ComponentPool.h:20-37`). 일반적 기법이라 새롭지는 않음.

## 7. prime-lib (C, 2026-05, 11월 수정)과 HypEllyCurry (C++, 2025-11)

- prime-lib: 분할 체, 짝수 건너뛰기("Odd sieve: skip even numbers completely, 50% speedup" 2026-05-25), 세그먼트를 L1에 맞춤(`prime-lib/src/prime.c:7` 32 KiB). README·헤더는 아직 64 KiB라고 적음(`README.md:10`, `include/prime.h:17`) — 문서가 코드에 뒤처짐.
- HypEllyCurry: FLINT로 타원곡선 y²=x³+x+b의 점 세기, 96줄(`HypEllyCurry/main.cpp:25-26`, 명령: `wc -l`). 수학 취미 코드, 게임과 무관.

## 우리에게 옮길 것 (순위)

MIT 2027용:
1. **봇 코드 생성(Jinja)으로 바이트코드 절약**: 시야 칸·원뿔·BFS를 생성기에서 펼치고, 통신 비트 배치를 스키마에서 자동 생성(`BattleCode2026/generator/jinja.py:48-134`, `:367-434`). 생성 파일 읽기 전용(`:466-475`). 에이전트가 짜기에도 "스키마 고치기 → 재생성"이 손 편집보다 안전(**추론**).
2. **디버그 빌드에서 예외=기권, 시험기가 기권을 크게 표시**(`templates/RobotPlayer.java.j2:34-37`, `tester/local_tester.py:101-103`). 우리 "예외 0" 관문을 시험판 결과로 강제하는 싼 방법.
3. **구간별 바이트코드 측정 훅 + 남은 바이트코드 문턱으로 일 끊기**(`templates/Debug.java.j2:29-35`, `templates/BabyMicro.java.j2:117`).
4. **시험은 짝(자리 바꿈) + SPRT + 기준판 worktree 빌드 + 태그 기준판**: milesChess `scripts/sprt.sh:79-92`, Turbo9000 `tools/sprt.sh:6-51`(SPRT 스크립트는 quesswho 작성, `a25322c` 2026-08-24. 태그를 기본 기준판으로 삼는 규칙은 Adrian Tudev가 썼다, `1b93f65` 2026-09-04). BC2026의 승률 비교(커밋 "53% against bot17, 45% against bot16")는 판 수가 모자랐던 예(**추론**, 48판이 아니라 100판과 맞음) — 우리 규칙(짝 SPRT)과 같은 결론.
5. **클라우드 병렬 판(Modal `map`)**: 지도×자리를 함수 호출로 뿌리고 리플레이를 볼륨에 모음(`tester/modal_tester.py:131-162`).
6. **지난 해 상위 팀 포스트모템을 읽고 부품별 노트로 정리**(`postmortems/notes.txt`): 마이크로(XSquare 방향별 평가, 상태기계), 경로(버그 시뮬→BFS 보정→탐욕), 대칭 판정용 비트마스크, 스폰 큐.
7. **에이전트 지시문은 짧고 금지 위주**("요청한 것만, 의존성 금지, 테스트로 확인", `Turbo9000/AGENTS.md:1-9`)와 에이전트 결과를 사람이 걸러내는 습관("Fix copilot mistakes.", "removed clanker test").

로컬 게임 엔진 속도용:
1. **perft에 해당하는 "정답 대조" 먼저**: 두 경로(단계별/일괄)가 같은 결과인지(`milesChess/tests/test_perft.cpp:10-24`). 게임 엔진이면 "공식 엔진과 판마다 같은 결과"가 perft 역할(subscribe-to-fish가 이 방식, `subscribe-to-fish/README.md:3-4`).
2. **고정 깊이(=고정 작업량) 벤치의 노드/결과 수가 정확히 같아야 한다**는 재현성 검사와 시간 벤치를 교차·중앙값으로(`milesChess/README.md:42-62`).
3. **속도 주장은 interleaved·pinned 측정 + cachegrind 명령 수**로, 그리고 동작이 바뀌면 강도는 SPRT 뒤에 믿기(`Turbo9000` 커밋 `6063d1f` 본문).
4. **색(자리) 대칭 테스트**: 판을 뒤집어도 평가가 같아야(`milesChess/tests/test_eval_symmetry.cpp:15-17`). 우리 봇의 자리 A/B 비대칭 버그 잡기에 바로 쓸 수 있음(subscribe-to-fish README도 seat B 미러 버그를 언급, `:27-28`).
5. 예산(노드/시간)이 지켜지는지 통합 테스트로 고정(`Turbo9000/engine/tests/integration/budget.rs:5-47`) — 우리 `--tle` 관문의 단위 테스트판.
6. 루프 밖으로 판단 끌어내기, 한 번 도는 생성, 필요할 때만 비싼 계산(`6063d1f`), 캐시 크기에 맞춘 블록(`prime-lib/src/prime.c:7`). 일반 원칙.

## 확인 못 한 것

- UNSW Battlecode 2026 참가·순위: 범위 레포에 흔적 없음. 사다리 기록은 웹으로 확인하지 않음(미확인).
- MIT BC2026 최종 순위·팀 이름: 커밋에 "We got into finals"만 있고 팀 이름·순위 없음(미확인). Battlecode 2025 참가 레포는 범위 밖.
- BC2026 커밋 승률의 판 수: 지도 목록 24장에서 48판으로 추정했을 뿐, 실제 실행 지도 파일(`allmaps.txt` 등)을 썼는지 미확인.
- milesChess 2026-08 단계·hunger-royale의 AI 사용: `.claude/` gitignore·worktree 머지명·짧은 기간이라는 정황뿐, 직접 꼬리말 없음(추론으로만).
- "Sebastian Miles"와 quesswho가 같은 사람인지: README 저자명(`milesChess/README.md:2`), 라이선스(`HypEllyCurry/main.cpp:4`)로 정황은 있으나 계정 연결은 미확인.
- `cheese_research.ipynb`, BC2026 Pathing/King 본문 세부, Turbo9000 search.rs 본문, Dodo 대부분은 읽지 않음.
- Dodo 클론은 큰 파일이 걸러져 있어 자원·바이너리 관련 판단은 하지 않음.

## 정정 (2026-12-10)
- `:95`의 태그 기준판 규칙은 quesswho가 아니라 Adrian Tudev가 썼다. 확인: `git -C Turbo9000 log`에서 `1b93f65 Adrian Tudev 2026-09-04 "default the SPRT baseline to the newest tag"`, `-S"tag" -- tools/sprt.sh`도 같은 커밋만 나온다. SPRT 스크립트 자체는 `a25322c quesswho 2026-08-24`.
- 같은 줄의 "48판"은 `workflow-arc-2026-12-10.md` 7절 6항에 따라 고쳤다(추론). `:112`의 48판 문장은 `bc2026-timeline.md` 정정과 같은 이유로 미확정이다.
