# quesswho(Sebastian Miles): 시험·판정 방식의 변화와 subscribe-to-fish

작성 2026-12-10. 쓰임: MIT Battlecode 2027 참가자가 그에게 보내는 첫 DM 한 문장의 재료.
기준: 작업 방식(루프의 구조)을 본다. 게임 안 전략이나 숫자는 갈고리로 쓰지 않고, 숫자는 보조 근거로만 쓴다.

## 0. 읽는 법

- **위치 표기.** `레포/파일:줄`은 `/home/user/quesswho/<레포>` 클론의 HEAD 기준이다. 커밋은 `해시 날짜 시각 타임존`으로 적는다.
- **표시.** 꼬리표가 없는 문장은 파일이나 명령으로 확인한 사실이다. **추론**은 근거 사이를 이은 것이고, **미확인**은 확인하지 못한 것이다.
- **"그가 더한 줄"의 뜻.** 2026-04 이후 그의 레포에는 AI 에이전트가 쓴 글이 섞였을 수 있다(2.5절, 8절 3위). 이 문서에서 "그가 더한 줄"은 "그의 레포에 그의 이름으로 커밋되었고, 가져온 원본에는 없는 줄"이라는 뜻이다. 그가 손으로 쳤다는 뜻이 아니다.
- **같은 사람인가.** subscribe-to-fish 커밋의 작성자 메일(md5만 비교했고 값은 적지 않음)은 BattleCode2026의 quesswho 커밋 44개(2025-12-08..2026-02-08), milesChess 67개, Turbo9000 76개, looped-transformer 1개의 메일과 같다. BattleCode2026의 나머지 quesswho 커밋 118개는 다른 메일을 쓴다.
- **옮기지 않은 것.** 커밋 메일, 이동 중 장소가 적힌 커밋 제목 둘(`143777b`, `5415fdc`), 프로필에 있던 도시 이름. DM에도 쓰지 않는다.
- **내려받은 것(아무것도 실행하지 않음).** 모두 `/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/hooks/` 아래에 있다.
  - `upstream/autoresearch`: karpathy/autoresearch 클론. HEAD `228791f` 2026-03-25, 커밋 36개. 클론은 막히지 않았다.
  - `upstream2/awu7`: awu7/battlecode-2026(subscribe-to-fish의 출발점 봇이 있다는 레포). 블롭 없이 받은 클론이고, 블롭은 읽을 때 몇 개만 받았다.
  - `full/*.git`: 블로그, 프로필, gpt-sv, transformers, looped-transformer의 전체 이력.
  - `calc/denoms.py`: 승률 분모 맞추기와 이항 구간 계산.

## 1. BattleCode2026 (2025-12-08 ~ 2026-02-08)

### 1.1 저장소

- 커밋 164개: quesswho 162, "Sebastian Miles" 1(`c321cd9` 2025-12-25 "Update README.md for Mr lapidus"), Olle Lapidus 1(`c9790c5` 2026-01-08 "cheese research mmmmmmmm").
- 메시지는 모두 한 줄이고 본문이 있는 커밋은 0개다. 작성 시각과 커밋 시각이 다른 커밋도 0개이고, 타임존은 164개 모두 +0100이다.
- `2ae8549` 2026-01-25 03:49 +0100 "We got into finals, now lets rewrite vision".
- 구조: `README.md:5` "4. tester/ contains python code that tests the bot against previous versions." `Makefile:2-3` "# Based on Om Nom's Makefile"(BC2025 팀 Om Nom의 레포 주소가 이어짐).
- 엔진: 시즌 중 `de3194e` 01-06(1.0.2)에서 `69750c6` 01-25(1.2.5)까지 17번 올렸고, `f72d798` 02-07에 1.2.6으로 올렸다.

### 1.2 시험기: 비교 한 번에 몇 판, 자리 바꿈, 시드

- **첫 시험기는 게임 공개 전에 만들었고, 처음부터 자리를 바꿨다.** `2596cc7` 2025-12-11 14:58의 `tester/local_tester.py:54` `sem = asyncio.Semaphore(8)`, `:58-59` `tasks.append(run_game(a, b, maps[i], 0, sem))` / `tasks.append(run_game(b, a, maps[i], 1, sem))`.
- **HEAD의 시험기.**
  - `Makefile:61-62` `test: all` → `uv run python $(TEST_SCRIPT) --mode $(TEST_MODE) --team1=current --team2=$(BASELINE) --mapfile=$(MAP_FILE)`, `:51` `MAP_FILE ?= maps.txt`.
  - `tester/local_tester.py:137` `print(f"Running {len(maps) * 2} matches")`, `:140` `pool_args = [(player1, player2, m, timestamp) for m in maps_partition] + [(player2, player1, m, timestamp) for m in maps_partition]`. 같은 지도 묶음을 (A,B)와 (B,A)로 한 번씩 돌린다.
  - `:156-191` 지도마다 "Tied"인지, `f"Maps {player1} wins on as both red and blue ..."`인지 찍는다. `:193-194` 승률을 소수 둘째 자리까지 찍는다.
  - 멈춤 규칙은 없다. 정해진 묶음을 다 돌리고 사람이 출력을 읽는다.
  - `:68-78` gradle 명령에 시드 인자가 없다.
- **지도 목록과 기본 판 수**(줄 수를 셈):

| 커밋 | 날짜 | maps.txt | allmaps.txt | 비교 한 번의 기본 판 수 |
|---|---|---|---|---|
| `2596cc7` | 2025-12-11 | 4 | 없음 | 8 |
| `2764cc2` | 2026-01-06 | 3 | 없음 | 6 |
| `8e315aa` | 2026-01-15 02:47 | 24 | 없음 | 48 |
| `d4fd58b` | 2026-01-22 11:43 | 24 | 50 | 48(allmaps면 100) |

- **시드.**
  - `tester/tester.py:36` `# Append any extra arguments (Maybe seeds later on)`(`307b203` 2025-12-11에 들어옴).
  - `postmortems/notes.txt:20-21` "Seeding:" / "Using Jinja we can change the seed."
  - 봇 시드 손잡이: `8064ea0` 2026-01-19 09:16 "Terrible way to do this, but we got some kind of seed for our bot". 같은 커밋에서 Makefile에 `SEED ?= 3`를 넣고, `generator/jinja.py`에 `parser.add_argument("--seed", type=int, default=1, required=False, help="Seed of the robot (default: 1)")`를 넣었다. `templates/FastMath.java.j2:14`(8064ea0 기준)은 `randIndex = Math.abs((rc.getRoundNum()*86771 + rc.getID()*13291) ^ ({{ SEED }} * 104729)) & 0x7fff;`이다.
  - 시드는 코드를 만들 때 봇에 박히고, 시험기는 시드를 바꾸지 않는다. 생성된 `java/src/current`의 시드 값은 커밋을 따라 3→2→3→11→3→5→7→2→3으로 바뀌었다. 그가 `make` 때 시드를 손으로 바꿔 돌렸다는 것은 **추론**이다.
  - `3a36e00` 2026-01-23 09:47 "running tests gives 52 and 58 winrate". 같은 커밋에서 생성된 시드가 5에서 7로 바뀐다(diff의 `^ (5 * 104729)` → `^ (7 * 104729)`). 두 숫자가 두 시드에서 나왔다는 것은 **추론**이다.
- **분모**(보조 근거일 뿐, 갈고리로 쓰지 말 것). `7115bf8` 01-10 "91% winrate against previous" 때 maps.txt는 3장(6판)이라 기본 목록으로는 91%가 나올 수 없다. 다른 목록을 썼다고 보이지만 미확인이다. `c7d7fea`의 53%는 k/48로 나오지 않고 100판(allmaps)과 맞는다(**추론**). 100판의 95% 반폭은 약 ±9.8%p다(`calc/denoms.py`).
- **늘려 돌릴 계획.** `tester/modal_tester.py:1` "# Testing using Modal for access to massive amounts of compute"(마지막 수정 `b3f42f2` 2025-12-12). 시즌 중에 썼는지는 미확인이다.

### 1.3 스냅샷 사다리

- 복사: `Makefile:70-71` `clone: all` → `./clone.sh $(BASELINE)`. `clone.sh:35` `cp -r "$SOURCE_DIR/"* "$NEW_DIR"`, `:42` `sed -i '' -e "s/^package .*;/package $NEW_PACKAGE;/" "$file"`(BSD sed 꼴).
- 번호 스냅샷은 bot1(`54c729b` 2026-01-10)부터 bot19(`8986ebd` 2026-01-29)까지 19개다. 이름 붙은 것은 lectureplayer, rushbot, sprint1(뒤에 traps로 바뀜), backwardBFS, nocatbait, sprint2, traptest, quals(`c451ec3` "Added old quals submission"), newmicro다.
- **시험 통과와 동결이 한 커밋.** `bc2be31` 01-17 23:52 "77% winrate against bot7"이 bot8을 만들고, `c3cbc02` 01-19 22:31 "73% winrate against bot8"이 bot9를 만든다. `0aaf19d` 01-27 07:11 "68% winrate against quals" 9분 뒤에 `5efdefe` 07:20 "Added bot16"이 온다. 곧 이기면 다음 칸으로 얼렸다.
- **기준을 손으로 고침.** `24ae1df` 01-16 09:46 "Updated baseline"이 스냅샷 `java/src/traps/Baby.java`를 고쳤다.
- **상수 스위치.** `acd2569` 01-19 "Let's try now"가 `BAIT_CAT = false`를 넣었다(`templates/Constants.java.j2:39`). 앞날 `080e4bf` 01-18에 nocatbait 스냅샷이 생겼다.
- **코드 안의 측정 메모.** `d13c939` 01-16 "better"의 `templates/Baby.java.j2:70` `tryPlaceRatTrap(); // These traps give about 65% winrate`. 이 줄은 `daef646`(01-20)에서 주석 처리되고 `edbe747`(01-21)에서 지워졌다.
- **정리.** `f72d798` 2026-02-07 "forgot to commit"이 bot1–bot11을 지웠다.

### 1.4 판정 흔적

승률이 든 커밋 제목은 7개다(모두 한 줄, 본문 없음).

| 커밋 | 시각 | 제목(원문) |
|---|---|---|
| `7115bf8` | 01-10 21:14 | "91% winrate against previous" |
| `bc2be31` | 01-17 23:52 | "77% winrate against bot7" |
| `c3cbc02` | 01-19 22:31 | "73% winrate against bot8" |
| `19acfd3` | 01-21 11:56 | "Don't place cat traps too early. 62% winrate" |
| `3a36e00` | 01-23 09:47 | "running tests gives 52 and 58 winrate" |
| `0aaf19d` | 01-27 07:11 | "68% winrate against quals" |
| `c7d7fea` | 01-28 07:13 | "Current wins 53% against bot17, wins 45% against bot16. Maybe time to start again at bot16. Could also be performance. Consider removing cat weights to BFS" |

주저하는 말이 든 제목: `e5aba5b` 01-04 "Writing comms, I haven't tested anything yet so no promises", `cc0b927` 01-10 "Finished writing EnemySet, haven't tested it yet however", `8f5b27e` 01-11 "Testing rush strat", `c2c873f` 01-15 "Better econ I think", `69bb357` 01-17 "Just only noticed now the BFS takes the longest euclidean distance of the shortest chess king move", `acd2569` 01-19 "Let's try now", `5db3306` 01-22 "Trap bot, let's see if its okay", `d913488` 01-23 "I think better pathing", `794c6cf` 01-24 "test", `5505622` 01-27 "New micro but broken", `8986ebd` 01-29 "Something I guess".

대회 판을 보고 고친 흔적: `8a11de2` 01-20 "Dig micro and fixing some stuff I saw on sprint2 matches".

**"start again"의 실제 경과.** 갈라진 점은 `5efdefe` 2026-01-27 07:20 "Added bot16"이다(`git merge-base 85c946e 8986ebd`).

| main 쪽(bot16 뒤 10커밋) | new16 쪽(6커밋) |
|---|---|
| `b04bd95` 01-27 09:24 "Enemy baby health comms" | `a035be7` 01-29 09:05 "Faster vision"(부모 `5efdefe`) |
| `5505622` 01-27 13:21 "New micro but broken" | `7d13d81` 01-29 16:14 "Fix error" |
| `cab24f2` 01-28 02:38 "Adding ally stuff to micro"(bot17·newmicro) | `f72d798` 02-07 14:22 "forgot to commit" |
| `3d845f6`, `4f434dc` 01-28 "More micro codegen", "A little more codegen" | `0a0e246` 02-07, `7fb6ff6` 02-08 "Cleanup" |
| `c7d7fea` 01-28 07:13 (위 표) | `85c946e` 02-08 01:26 "Fixed crash" |
| `10806f8` 01-28 10:13 "About 1000 bytecode improvement by doing more stuff in BFS and storing recording map info only if we have bytecode over at the end of a turn" | |
| `143777b` 01-28, `5415fdc` 01-29(제목에 이동 중 장소, 옮기지 않음) | |
| `8986ebd` 01-29 09:56 "Something I guess"(bot18·bot19) | |

- 병합 `df7e6e1` 2026-02-08 01:27 "Merge branch 'main' into new16"의 부모는 `85c946e`(new16)와 `8986ebd`(main)다. `git diff --quiet 85c946e df7e6e1`은 차이가 없다. HEAD가 `df7e6e1`이다.
- 곧 병합 메시지는 "main을 합친다"지만, 결과 트리는 new16 그대로다. bot16 뒤 main의 커밋 10개(스냅샷 bot17–bot19, newmicro 포함)는 마지막 트리에 들어가지 않았다.
- `c7d7fea` 뒤에도 main에 4커밋이 더 있다. 그러니 두 줄기를 한동안 나란히 돌렸고, 고른 것은 나중이다(**추론**). 대회 제출본이 new16 쪽이었는지는 미확인이다(태그 없음).
- "Could also be performance" 3시간 뒤 `10806f8`(바이트코드 약 1000 절약)이 온다. 여기서 performance가 바이트코드를 뜻했다는 것은 **추론**이다. `c7d7fea`는 `java/gradle.properties`에 `org.gradle.jvmargs=-Xmx1024M`도 넣었다.

### 1.5 오류는 기권으로 드러냄

- `templates/RobotPlayer.java.j2:31-37` 예외를 잡으면 `{% if not prod %}` 아래에서 `rc.resign(); // We should always fix exceptions`.
- `templates/Debug.java.j2:19-24` 바이트코드 한도를 넘으면 기권, `:29-37` 구간별 바이트코드 측정(addBytecodeMeasure), `:46-50` fail은 디버그 빌드에서만 예외.
- `tester/local_tester.py:101-103` 기권이면 `'resign!!!!...'`을 찍고 로그 전체를 출력한다.
- 그러니 1월에는 고장(예외, 연산 초과)이 승률 안의 패배로 섞여 나왔다(**추론**). `c7d7fea`의 "Could also be performance"도 강함과 성능을 한 숫자에서 가르지 못한 흔적으로 읽힌다(**추론**).

### 1.6 기록과 에이전트

- 기록은 커밋 제목뿐이다(본문 0개). `TODO.md:24` "Test if attacking rats are better than placing traps with King. Maybe a combo works best?". 준비 노트 `postmortems/notes.txt:40` "Something that held me back last year was the spawning. ..."(지난 대회 후기 PDF 둘과 함께, `5aea443` 2025-12-08).
- **에이전트 흔적 0.** 커밋 메시지에서 `claude|copilot|gpt|chatgpt|agent|co-authored`가 0건, 파일에서 `claude|copilot|chatgpt|co-authored`가 0건, AGENTS·CLAUDE 파일이 없다. `.gitignore`에 `.DS_Store`가 있다(macOS).

## 2. 다른 레포

### 2.1 Battlecode-Cret2024 (2024-01-17..02-07, 커밋 12개)

판을 폴더로 나눴다(cretplayer1, 1_1, 2, 2_1, 2_2, 2_3, defensive). 시험기는 없다. 폴더 스냅샷 습관이 2026 전부터 있었다는 근거다.

### 2.2 milesChess (커밋 129개, 모두 quesswho)

- 2024년에는 시험 도구 없이 Elo를 적었다: `c0e031b` 2024-10-29 "TT cutoff, improves speed by ~50%", `6c9ab69` 2024-11-17 "... +~200 elo", `4a2b3ae` 2024-11-18 "Singular extensions with significant elo gain".
- `c25f3e5` 2026-08-08 15:52 +0200 "Added benchmark tooling and benchmark suites": 약 1,057줄(benchcmp.py, build_ref.sh, setup_tools.sh, sprt.sh, tactics.py, Bench.h). **같은 커밋에서 `.gitignore`에 `.claude/`를 넣었다.** 2분 뒤 `c03d56b` 15:54 "Merge branch 'worktree-fix-warnings'".
- `README.md:16-19` "Four tools that compare two builds. Each takes a baseline and a challenger, either of which can be any git ref; the default is the working tree against HEAD. Baselines are built in a temporary git worktree, so uncommitted work is untouched."
- `README.md:42-44` "Depth mode's node count is exact: identical numbers mean the search walked an identical tree. It cannot measure strength, since a slower engine scores the same."
- `README.md:95-97` "`TIMEMARGIN` ... It is there for the machine, not the engine: without it a suspend or a parallel build decides a game."
- `README.md:99-100` "The last line is the result. `H1 accepted` means keep the change, `H0 accepted` means do not. The elo figure comes with an error bar."
- `scripts/sprt.sh:24-27` "Read the ending line. "H1 accepted" means the change is good, "H0 accepted" means it is not (which includes "not good enough to keep the complexity"). The elo number printed alongside is an estimate with a real error bar, so a +5 with +/- 12 next to it has not established anything."
- `scripts/sprt.sh:79-80` "-repeat plus -games 2 plays every opening twice with the colours swapped, so neither engine gets the good side of an unbalanced position more often." `:90` `-sprt elo0="$ELO0" elo1="$ELO1" alpha=0.05 beta=0.05 model=normalized`.
- 다음 날 제목에 오차 막대가 붙는다: `17ca17e` 2026-08-09 "Killer move heuristics +117 +/- 24.14", `0411abe` "History heuristics: +106 +/- 22 elo", `7e7584e` "SEE pruning in quiesence search: +37.52 +/- 15.02". 같은 날 `fd107b1` "Improved mobility eval: +42 ELO"는 오차 없이 적었다.
- 대칭 회귀 시험: `ad1de53` 2026-08-08 "Added regression testing for color symmetry" → `e053c6a` "Fixed asymmetric evaluation for different colors."
- **공개 레포에서 SPRT의 첫 흔적은 이 커밋이다.** `-i -S sprt`로 찾으면 milesChess `c25f3e5` 2026-08-08, Turbo9000 `a25322c` 2026-08-24, subscribe-to-fish `d1277a2` 2026-11-25뿐이다. datascienceai의 걸림은 노트북 안 base64 그림의 글자다.

### 2.3 Turbo9000 (2026-08-10..09-19, 여럿이 함께 쓴 레포)

- 작성자: quesswho 76, "Sebastian Miles" 25, Adrian Tudev 24, copilot-swe-agent[bot] 6.
- SPRT 스크립트는 그의 것이다: `a25322c` 2026-08-24 quesswho "Added an SPRT script". `82ec053` 2026-09-02에 scripts/를 tools/로 옮겼다.
- **주의: 태그를 기준판으로 삼는 규칙은 그의 것이 아니다.** `README.md:46-49` "Bump the version on every new NNUE evaluation or major change, in the same PR that changes the net. After the change merges to main, tag the merge commit with `v0.X.0`; that tag is then the default baseline for `tools/sprt.sh`."는 Adrian Tudev가 썼다(`1b93f65` 2026-09-04, `git blame`).
- `6063d1f` 2026-09-02 quesswho "movegen: cut a quarter of the instructions per node". 본문 끝: "Perft goes from 113.0 to 147.4 Mnps and search Mnps from 2.98 to 3.12, measured interleaved and pinned; counted under cachegrind that is 23.7% fewer instructions for perft and 4.4% fewer per search node. Move ordering changes with the single pass, so this wants an SPRT before it is trusted for strength."
- `f6f5077` 2026-09-05 "Sebastian Miles" "search: hold malus quiets that failed against the one that cut (#42)". 본문에 원리 설명, 노드 수, fastchess 출력 전체가 있다("Games: 1400, Wins: 545, Losses: 439, Draws: 416 ...", "LLR: 2.98 (101.0%) (-2.94, 2.94) [0.00, 10.00]", "SPRT ([0.00, 10.00]) completed - H1 was accepted").
- AGENTS.md(quesswho가 `b71bba6` 2026-08-10 "Add rust coding guidelines"로 만들고 08-16, 08-17에 세 번 고침):
  - `:4-5` "Implement exactly what is asked. No extra commands, options, error paths or helpers for what might be needed later."
  - `:7` "Never use em-dashes (—) in comments."
  - `:8-9` "`cargo fmt` and `cargo clippy` are not installed, so write rustfmt style by hand and check the work with `cargo test`."
- copilot-swe-agent[bot] 커밋 6개(2026-08-11) 뒤 같은 날 `2ffd35f` "Fix copilot mistakes.". `4bb95f1` 2026-09-02 "tests: removed clanker test".

### 2.4 looped-transformer (커밋 1개)

- `de415fc` 2026-07-22 00:04 +0200 "Added minimal reproducable code and loop". 전체 이력으로 받아도 1개다.
- `README.md:15` "Looping the block stack twice lowers val_bpb from 1.322 to 1.315 (replicated across two seeds) and raises zero-shot BLiMP to 71.7, improving every low-variance downstream benchmark, at zero additional parameters." `:17` 확장 시도는 "neutral to negative"라고 적었다.
- `train.py:1-4` "Autoresearch pretraining script. Single-GPU, single-file. / Cherry-picked and simplified from nanochat."는 원본 train.py 머리말과 똑같다. **그의 말이 아니다.**
- program.md는 3절.

### 2.5 Dodo

- `062e03d` 2026-04-14 "Initialize CLAUDE.md and renderdoc skills".
- 2026-06-07의 `f939e39`, `f7aee17`, `ca8662c` 본문에 "Co-Authored-By: Claude Sonnet 4.6".
- `ba3bfa9` 2026-10-06에 CLAUDE.md를 AGENTS.md로 바꿨다. `AGENTS.md:49` "**Comments**: NEVER EVER use em dashes (the `—` character, U+2014) anywhere: not in comments, not in documentation, not in commit messages, not in this file."

### 2.6 gpt-sv (2026-08-29..09-27, 커밋 19개, 모두 quesswho)

- `scripts/smoke_test.sh:2` "# Offline end-to-end check: data -> model -> optimizer -> checkpoint -> eval."(`75a5c98` 2026-08-29)
- `tests/test_invariants.py:1` "Tests for bugs that would not crash training but would quietly hurt it."(`75a5c98` 2026-08-29)
- `scripts/supervise.sh:2-3` "# Run scripts/train.sh and restart it from the latest checkpoint whenever it / # exits with an error."(`e0d739f` 2026-09-27)

### 2.7 블로그와 프로필

- miles-blog: 커밋 17개(2026-05-23..10-11). 글은 vogel, collapsible, gpt-sv 셋이다. Battlecode, 시험, 에이전트 글은 없다. `about.md:8` "Hi, I'm Sebastian Miles (quesswho)."
- quesswho/quesswho: 커밋 5개(2026-03-08..11-27). `58931c8` 2026-03-08에 "I care about performance, correctness, and understanding how things work."가 들어갔다가 `8a3122a` 2026-07-25에 빠졌다. 지금 `README.md:6` "My current interest is language models architectures." Battlecode와 UNSW 언급은 없다.

## 3. program.md: 원본 틀과 그가 더한 줄

비교 대상: 그의 `looped-transformer/program.md`(2026-07-22)와 karpathy/autoresearch `program.md`. 원본 program.md의 마지막 변경은 `068d93d` 2026-03-09이고, HEAD `228791f`의 program.md와 내용이 같다. 그의 파일은 이 판과 가장 가깝다(바뀐 줄 80개). 원본 program.md 이력 9커밋 중 8개가 Andrej Karpathy, 1개가 dumko2001(`bdf0c0d` "Allow agent to diagnose crashes by reading the python stack trace")다.

| 내용 | 원본 줄 | 그의 줄 | 판정 |
|---|---|---|---|
| 제목 "# autoresearch" | `:1` | `:1` | 원본(그도 이름을 그대로 둠) |
| 첫 설명 | `:3` "This is an experiment to have the LLM do its own research." | `:3` "This is an research loop to conduct experiments, schedule training, and evaluations." | **그가 고침** |
| 고칠 파일 하나 | `:26` "Modify `train.py` — this is the only file you edit." | `:25` "Modify `train.py`. This is the only file you edit." | 원본(줄표만 마침표로) |
| CANNOT 목록, "Modify the evaluation harness" | `:28`, `:31` | `:27`, `:30` | 원본 |
| 목표 | `:33` "**The goal is simple: get the lowest val_bpb.**" | `:32` "**The goal: maximize downstream eval performance, with val_bpb as a fast secondary signal.**" | **그가 고침** |
| 대리 지표와 실제 목표를 가름 | 없음 | `:34` "**val_bpb and the downstream evals decouple — do not optimize bpb alone.** ... Judge **architecture / training-objective / data / tokenizer / context** changes on the **benchmark**, not bpb." | **그가 더함** |
| 잡음 규칙 | 없음 | `:36` "**Account for variance — the benchmark is noisy.** ... (1) never treat a single-run benchmark delta smaller than the per-task noise as real; (2) confirm promising changes with **multiple seeds** and/or the **full eval** (larger test sets → lower variance — it has surfaced real gains the fast eval hid); (3) when you log a benchmark number, note its variance (how many seeds, fast vs full)." | **그가 더함** |
| VRAM | `:35` "meaningful val_bpb gains" | `:38` "meaningful gains" | 그가 조금 고침 |
| **Simplicity criterion** 전체 | `:37` "... removing something and getting equal or better results is a great outcome — that's a simplification win. ..." | `:40` "... removing something and getting equal or better results is a great outcome; that's a simplification win. ..." | **원본**(줄표 하나만 `;`로) |
| 분리 실행(WSL, headless) | 없음 | `:68-80` | **그가 더함** |
| 두 기록 파일과 분산 메모 | 없음 | `:84` "... **`eval_results.tsv`** for the downstream benchmark scores (one row per evaluated model: the per-task numbers plus a note on variance — seed count, fast vs full)." | **그가 더함** |
| LOOP FOREVER | `:94` | `:114` | 원본 |
| 루프 4–9단계 | `:99-104` | `:119-124` | **그가 고침**(아래) |
| 남기기 규칙 | `:103` "8. If val_bpb improved (lower), you "advance" the branch, keeping the git commit" / `:104` "9. If val_bpb is equal or worse, you git reset back to where you started" | `:123` "8. Decide keep vs discard by the *right* metric for the change: for pure optimization tweaks (LR / WD / schedule), val_bpb suffices. For architecture / objective / data / tokenizer / context changes, judge on the benchmark — and a benchmark delta within the noise (see "Account for variance") is NOT a win; confirm with extra seeds or the full eval before keeping." / `:124` "9. If it's a real improvement on the metric that matters, "advance" the branch (keep the commit). Otherwise `git reset` back to where you started." | **그가 고침** |
| "completely autonomous researcher" | `:106` | `:126` | 원본 |
| Timeout | `:108` "~5 minutes" | `:128` 10 epochs, ">2x"면 실패로 침 | 그가 고침 |
| Crashes | `:110` | `:130` | 원본 |
| **NEVER STOP** | `:112` "... think harder — read papers ..." | `:132` "... think harder: read papers ..." | **원본**(줄표만 `:`로) |
| 잠자는 동안 예시 | `:114` "approx 12/hour, for a total of about 100" | `:134` "you may complete dozens of experiments" | 그가 고침 |

- 브리프가 물은 네 구절: "simplicity criterion"과 "removing something and getting equal or better results"와 "NEVER STOP"은 **원본**이다. "never treat a single-run benchmark delta smaller than the per-task noise as real"만 **그의 파일에만 있다**.
- 그가 더한 운영 규칙 원문:
  - `:70` "They must be started **headless/detached**: launch with `setsid nohup ... & disown` *inside* WSL so the training process is not a child of the launching session's `wsl.exe`. A run kept attached to the assistant session (foreground tool call, or plain `run_in_background`) dies when the session is cancelled or restarted — this killed a control run at 88% once."
  - `:80` "This gives each run a stable, findable log path in the repo — do not leave logs only in session-temp locations, and do not let training output stream into the assistant's context (redirect, then grep)." 이 가운데 "출력을 맥락에 흘리지 말라"는 원본에도 있다(원본 `:99` "redirect everything — do NOT use tee or let output flood your context"). 그가 더한 것은 로그를 세션 밖 고정 자리에 두라는 부분이다.
  - `:119` "... and do NOT leave the run attached to the session — a cancelled session must not kill training"(원본 `:99`에 없는 부분).
  - `:120` "For any change that can decouple from bpb (architecture, objective, data, tokenizer, context — see the goal section), also run the downstream benchmark; bpb alone cannot judge these."
- 사소한 관찰: 원본에서 가져온 줄의 줄표(—)는 `;`, `:`, `.`로 바뀌었는데, 그가 더한 줄(`:34`, `:36`, `:70`, `:84`, `:123`)에는 줄표가 남아 있다. 그의 다른 레포는 줄표를 금한다(Turbo9000 `AGENTS.md:7`, Dodo `AGENTS.md:49`). 이 차이가 무엇을 뜻하는지는 미확인이다.

## 4. subscribe-to-fish: 동기, 주어, 사람

- 커밋 `d1277a2`: 작성 2026-11-25 08:07:12 +0100, 커밋 18:41:50 +0100, 작성자 quesswho. 제목 "awubot at 90.9% vs jan29, with the fish engine, tools and maps". 본문에 "A single-commit snapshot. ... tools/ runs paired SPRT tests; maps/ and testmaps/ hold the official, generated and jittered maps.", 재현 명령 `tools/sprt wt --base opponents/jan29/awubot --maps all --seed 66000000 --max-pairs 6560 --elo0 381 --elo1 386`, 꼬리 "Claude-Session: (세션 URL 생략)".
- **"왜 만들었나"를 1인칭으로 말하는 문장은 없다.** 목적을 말하는 문장은 넷이다.
  - `engine/README.md:3-4` "A reimplementation of the Battlecode 2026 game engine (official engine 1.2.6) for testing: it must play move for move like the official engine, so a result on fish is a result on the real game."
  - `README.md:3-4` "... **fish**: a C++ reimplementation of the Battlecode 2026 game engine that plays games move for move like the official engine (1.2.6), many times faster, plus the tools to test bot changes with it."
  - `README.md:43-45` "The engine made this possible: fish plays the official game exactly but fast enough to test each idea on thousands of games, and oracle builds (the same engine with one rule bent for one team) showed where the remaining Elo was: our baby rats' survival (enemy traps and grabs), not the king's own deaths."
  - `README.md:113-116` 빠른 까닭: "That removes the per-robot class loading that dominates the official engine's time (every robot of awubot loads a 3.4 MB class), and lets the JIT compile the bot once."
  - 그러니 README가 말하는 동기는 "공식 게임과 똑같은 결과를, 생각 하나마다 수천 판 돌릴 만큼 빨리"다. 그 밖의 개인적 동기는 미확인이다.
- **주어.** README에 "I"는 0번 나온다(`grep -w`). "team's" `:6`, `:96` / "us" `:31` / "we" `:34` / "our" `:44`, `:49` / "my"는 `:67`의 예시 이름 `my-branch`뿐이다.
- **사람 이름.** awu7(`:7`, 레포 주소)과 Luzivog(`:48`, `:49` "Only ideas were taken: that repository is AGPL-3.0, and all code here is our own.")뿐이다. quesswho와 Miles는 0번이다. "caterpillow"는 제목 `:1` "# caterpillow - Battlecode 2026"과 캐시 경로(`tools/fishlib.py:21` `~/.cache/caterpillow/jdk21`)에만 나온다.
- 저장소 이름 "subscribe"는 어디에도 설명이 없다. "fish"가 fishtest를 가리킨다는 것은 **추론**이다(`tools/sprtmath.py:1` "(as in fishtest)", `README.md:71` "fishtest's GSPRT").
- **출발점 봇의 저자(새로 확인).** awu7/battlecode-2026은 공개 레포다.
  - 커밋 557개, 2026-01-06..2026-01-30. 작성자 이름: caterpillow 296, awu 186, naman-doshi 47, Naman Doshi 19, Yiheng You 8, awu7 1. **quesswho와 Sebastian Miles는 0개다.**
  - 원격에 태그가 없다(2026-12-10 `git ls-remote`: 브랜치 32, 태그 0). README가 말하는 태그 `jan29`는 지금 원격에서 볼 수 없다.
  - fish의 `opponents/jan29/awubot` 파일 64개는 모두 awu7 커밋 `a70328e`(2026-01-29 22:12:46 +0000, 작성자 awu)의 `src/awubot`에 같은 내용으로 있다(블롭 해시 비교). 곧 출발점 봇은 그 팀이 쓴 코드다.
  - caterpillow와 Naman Doshi의 커밋 일부는 +1100이다. 호주 동부 여름 시간이라 UNSW 쪽 팀일 수 있다는 것은 **추론**이고, 미확인이다.
  - 그 팀의 1월 시험기 `autoscrims/ABtest.py`(첫 커밋 `c96abcd` 2026-01-19 21:06 +1100 caterpillow): `:2` "python autoscrims/ABtest.py TEAM_A TEAM_B [--maps-dir DIR] [--maps MAP1,MAP2] [--reps N]", `:5` "--reps repeats each map N times (each repeat runs both sides); --seed fixes the seed for all entries.", `:103` `def binom_p_value(wins: int, total: int) -> float:`. SPRT, Elo, LLR는 없다(grep 0). 곧 1월에는 그의 시험기도 그 팀의 시험기도 SPRT가 아니었다.
  - fish의 `tools/` 파일 11개와 `engine/` 파일 25개는 하나도 awu7 이력에 없다. `testmaps/` 246개도 없다. `src/awubot` 71개 중 14개만 awu7의 어떤 판과 같다. 반면 fish의 `jinja.py`는 awu7의 `jinja.py`와 바이트까지 같다(블롭 `e67566f`, awu7의 86커밋에 있음).
  - 결론: 출발점 봇과 `jinja.py`는 그 팀의 것이고, 엔진과 도구와 시험 지도는 1월 뒤에 만들어졌다. **누가 지었는지는 미확인이다**(커밋은 quesswho와 Claude 세션, README의 주어는 "our", "the team's").

## 5. 두 대회 사이의 공개 흔적

- **UNSW.** 공개 레포 28개 어디에도 UNSW 흔적이 없다(걸린 것은 Crow 글꼴의 "AUSTRALIA", Lawnmower의 "unswizzled", datascienceai의 잡음). 이전 메모 `README.md:13`에 따르면 사용자는 2026-12-09에 UNSW 쪽 레포를 비공개로 보기로 했다.
- **비공개 개발 이력의 흔적(fish).**
  - `engine/same-play.txt:3` "a5c03b65bb22  # before the NEW init-call fix (127dbaf): 1200/1200 games same (b76cc4f vs jan29 and vs challenger)". `127dbaf`, `b76cc4f`는 fish 레포에도 awu7 레포에도 없다.
  - `README.md:51` "In this snapshot the only git ref is `HEAD`, so where the examples below name tags, use `wt`, `HEAD` or a bot folder." 곧 원래 레포에는 태그가 있었다.
  - 코드 주석이 옛 판 `v3`을 부른다: `CatLaneTrap.java:22` "(healthy cats trapped from round 1: -8 vs v3)", `RatKing.java:39` "(checkerboard against v3)", `KingFormationCoordinatorStrategy.java:349` "(36-89 from 2000 hp in replayed losses against v3, ...". 이 셋과 ablation 이름은 jan29 판에는 없다(grep 0).
  - 없는 도구를 부른다: `tools/fishlib.py:464` "(tools/cluster)", `engine/same-play.txt:2` "`tools/sameplay KEY`". 둘 다 스냅샷에 없다.
- **도구의 계보.**
  - BC2026의 시험 도구(tester/, Makefile, clone.sh)는 fish에 없다. fish 루트 파일은 .gitignore, LICENSE, README.md, build.gradle, client_version.txt, engine_version.txt, gradle.properties, gradlew, gradlew.bat, jinja.py뿐이고, 이 가운데 jinja.py는 그 팀의 파일이다.
  - 설계는 8월 체스 도구와 닮았다. milesChess `README.md:17-18` "the default is the working tree against HEAD" ↔ fish `tools/sprt:8` "tools/sprt                          the working tree's bot against HEAD". milesChess `scripts/sprt.sh:79` "plays every opening twice with the colours swapped" ↔ fish `tools/sprt:4` "Each opening (map, seed) is played twice with the sides swapped". fish의 sprt가 그의 체스 도구에서 이어졌다는 것은 **추론**이다.
  - 12월의 늘려 돌릴 계획(`tester/modal_tester.py:1` "massive amounts of compute")과 11월의 "Heavy testing belongs on the cluster (tools/cluster)"(`tools/fishlib.py:463-464`)는 같은 생각으로 보인다(**추론**).
- **에이전트 파일과 날짜.**

| 날짜 | 흔적 | 위치 |
|---|---|---|
| 2025-12..2026-02 | 0건 | BattleCode2026 |
| 2026-04-14 | CLAUDE.md와 skills | Dodo `062e03d` |
| 2026-06-07 | "Co-Authored-By: Claude Sonnet 4.6" 3커밋 | Dodo |
| 2026-07-22 | 에이전트가 도는 연구 루프(program.md), 분리 실행 규칙 | looped-transformer `de415fc` |
| 2026-08-08 | `.gitignore`에 `.claude/`(시험 도구와 같은 커밋) | milesChess `c25f3e5` |
| 2026-08-10..17 | AGENTS.md(4커밋) | Turbo9000 |
| 2026-08-11 | copilot 커밋 6개, 같은 날 "Fix copilot mistakes." | Turbo9000 `2ffd35f` |
| 2026-10-06 | CLAUDE.md를 AGENTS.md로 | Dodo `ba3bfa9` |
| 2026-11-25 | "Claude-Session:" 꼬리, 에이전트를 셈에 넣은 slot 잠금 | subscribe-to-fish `d1277a2`, `tools/fishlib.py:424-427` |

## 6. 시간선: 시험·판정 방식이 바뀐 차례

| 시기 | 판정 단위와 결정 | 잡음 처리 | 스냅샷·기준판 | 에이전트 | 기록 | 근거 |
|---|---|---|---|---|---|---|
| 2024-01..02 | 시험기 없음 | 없음 | 폴더 판 | 없음 | 없음 | Cret2024 |
| 2024-10..11 | 도구 없이 Elo를 적음 | 없음 | 없음 | 없음 | 제목 "+~200 elo" | milesChess `6c9ab69`, `4a2b3ae` |
| 2025-12-08..11 | 게임 공개 전에 시험기를 지음: 자리 바꾼 두 판, 정해진 지도 목록 | 시드 없음("Maybe seeds later on") | `make clone` 폴더 복사 | 없음 | 준비 노트 | `2596cc7`, `tester.py:36`, `clone.sh:35` |
| 2026-01 | 6→48→(100)판 묶음을 다 돌리고 출력을 읽음. 이기면 botN으로 얼림. 마지막에 줄기째 다시 시작(new16) | 봇 시드를 생성 때 박음, 손으로 바꿈(**추론**) | bot1–bot19와 이름 붙은 폴더, 기준판을 손으로 고치기도 함 | 0건 | 커밋 제목의 승률, 본문 없음 | 1.2–1.4절 |
| 2026-04..06 | (시험 흔적 없음) | | | CLAUDE.md, Co-Authored-By | | Dodo |
| 2026-07-22 | 에이전트가 루프를 돌고, 남기기는 "맞는 지표"로 정함 | "never treat a single-run benchmark delta smaller than the per-task noise as real", 여러 시드 | 가지와 `git reset` | 에이전트가 실험 주체, 분리 실행 | `results.tsv`, `eval_results.tsv`에 분산 메모 | 3절 |
| 2026-08-08..09 | SPRT. "H1 accepted means keep the change" | "+5 with +/- 12 ... has not established anything", 자리 바꾼 짝 | 아무 git ref, 임시 worktree에서 빌드 | `.claude/`, AGENTS.md | 제목에 오차 막대 | milesChess, Turbo9000 |
| 2026-09 | SPRT 전에는 강해졌다고 믿지 않음. 속도는 따로 잼 | | 태그 기준판(Adrian Tudev가 씀) | copilot 고침 | 본문에 SPRT 출력 전체 | Turbo9000 `6063d1f`, `f6f5077` |
| 2026-11-25 | 변경마다 직전 판과 짝 시험, 종료 코드 0/1/2/3, 판정은 끝난 순서와 무관 | 새 시드에서 이기고 어디서도 지지 않아야 남김, 흔든 지도, 분산에 한 짝씩 더함 | git ref를 내용 해시로 캐시, 판마다 캐시, 고정 닻(`--ref ... --base jan29`) | 기계 단위 slot에 "agents running tools", Claude-Session | 커밋 본문에 재현 명령, 코드 주석에 ablation 이름과 잰 값 | 4절, 8절 |

이음에 대한 주의: 표의 칸은 각 날짜의 근거로 확인한 것이다. 칸 사이의 인과(예: 1월의 시드 문제를 겪고 7월에 잡음 규칙을 썼다)는 **추론**이다. 2026-02..07 사이 Battlecode 쪽 공개 흔적은 없다.

## 7. 이전 메모에서 고칠 것

1. `synthesis.md:17`, `:50`, `:83`, `blog-and-other-repos.md:47-49`, `:87`: "고칠 파일 하나", "평가 하네스 수정 금지", keep/discard와 `git reset`, "NEVER STOP", simplicity criterion은 Karpathy의 원본 틀이다. 그의 것은 목표 줄(`:32`), 대리 지표(`:34`), 잡음(`:36`), 분리 실행(`:68-80`), 기록 분산 메모(`:84`), 남기기 규칙(`:119-124`), Timeout(`:128`)이다.
2. `bc2026-timeline.md:295` "BattleCode2026 커밋 118개의 작성자 메일과 같다" → **44개**가 같다. 118개는 다른 메일이다(둘 다 이름은 quesswho).
3. `bc2026-timeline.md:293` "변하지 않은 것: Jinja 코드 생성(두 레포의 DebugExtension이 같은 꼴...)" → fish의 `jinja.py`는 awu7 팀의 `jinja.py`와 바이트까지 같다(블롭 `e67566f`). 그가 1월 도구를 가져간 근거가 아니다.
4. `other-game-repos.md:95` "태그 기준판 ... Turbo9000 `tools/sprt.sh`" → 태그를 기본 기준판으로 삼는 규칙은 Adrian Tudev가 썼다(`1b93f65` 2026-09-04). SPRT 스크립트 자체는 quesswho의 것이다(`a25322c` 2026-08-24).
5. `blog-and-other-repos.md:4` "저장소마다 커밋 1개 날짜만" → 얕은 클론 탓이다. 전체 이력은 miles-blog 17개, quesswho 프로필 5개, gpt-sv 19개, transformers 37개다. looped-transformer만 정말로 1개다.
6. `bc2026-timeline.md:222`, `other-game-repos.md:112`의 "48판" → `c7d7fea`의 53%는 k/48로 나오지 않고 100판과 맞는다(**추론**). `7115bf8`의 91%는 그때 기본 목록(3장, 6판)으로는 나올 수 없다.
7. `subscribe-to-fish.md:10`, `README.md:7`의 "awu7/battlecode-2026 태그 jan29" → 지금 원격에 태그가 없다. jan29 봇은 awu7 커밋 `a70328e`(2026-01-29, awu)와 파일 64개가 모두 같다. quesswho는 그 레포에 커밋이 없다.

## 8. 깊이 읽은 사람만 아는 사실: 상위 3 (구조 기준)

고른 기준은 넷이다. (1) 그의 루프 구조에 관한 것인가(무엇이 자동이고 무엇을 그가 정하나, 변경이 남거나 버려지는 길, 시험과 스냅샷의 배치, 에이전트의 자리, 기록). (2) 1월에서 11월까지의 변화가 보이는가. (3) 깊이 읽어야만 보이는가. (4) 틀릴 위험과 남의 공을 그에게 돌릴 위험이 낮은가. 숫자는 보조 근거로만 쓴다.

### 1위. 가져온 루프에서 그가 직접 쓴 것은 "판정" 층이다: 대리 지표와 실제 목표를 가르고, 잡음 안의 차이는 이긴 것으로 치지 않는다.

**(a) 원문 근거**
- program.md 대조(3절). 루프의 뼈대는 원본 그대로다: "only file you edit"(`:25`), "Modify the evaluation harness" 금지(`:30`), Simplicity criterion(`:40`), LOOP FOREVER(`:114`), NEVER STOP(`:132`).
- 원본에 없고 그의 파일에만 있는 것은 판정에 관한 줄이다.
  - `:32` "**The goal: maximize downstream eval performance, with val_bpb as a fast secondary signal.**"(원본 `:33` "get the lowest val_bpb"를 바꿈)
  - `:34` "**val_bpb and the downstream evals decouple — do not optimize bpb alone.**"
  - `:36` "never treat a single-run benchmark delta smaller than the per-task noise as real; (2) confirm promising changes with **multiple seeds** and/or the **full eval** (... it has surfaced real gains the fast eval hid)"
  - `:123` "Decide keep vs discard by the *right* metric for the change ... a benchmark delta within the noise ... is NOT a win; confirm with extra seeds or the full eval before keeping."(원본 `:103-104` "If val_bpb improved (lower), you "advance" the branch" / "If val_bpb is equal or worse, you git reset"를 바꿈)
- 자기 결과에도 같은 규칙을 썼다: `looped-transformer/README.md:15` "(replicated across two seeds) ... improving every low-variance downstream benchmark".
- 1월에는 이 층이 비어 있었다. 시험기에 시드가 없고(`tester/tester.py:36` "(Maybe seeds later on)"), 봇 시드는 생성 때 박는 손잡이였다(`8064ea0` 2026-01-19 "Terrible way to do this, but we got some kind of seed for our bot").
- 8월: milesChess `scripts/sprt.sh:26-27` "a +5 with +/- 12 next to it has not established anything."
- 11월: subscribe-to-fish `README.md:21-22` "kept only if it won on fresh seeds and lost nowhere else", `:100-101` "Good for checking that a gain is not tied to the exact pool maps.", `tools/sprtmath.py:43-44` "so a short run where every pair went the same way cannot look certain."

**(b) 그에게 왜 의미가 있을지(추론)**
- 원본과 diff해야만 보이는 사실이다. program.md를 훑은 사람은 NEVER STOP과 simplicity criterion을 기억하는데, 그것은 원본 틀이다. 그가 손댄 자리(목표, 대리 지표, 잡음, 남기기 규칙)를 짚으면 "틀이 아니라 네 판단 규칙을 봤다"는 뜻이 된다.
- 그 줄들은 겪은 일에서 나온 말투다("it has surfaced real gains the fast eval hid"). 적은 사람에게는 값이 큰 줄이다.
- Battlecode와 LM 연구를 잇는 줄기다. 1월 시험기의 빈자리(시드)에서 7월의 잡음 규칙을 거쳐 11월의 "fresh seeds, lost nowhere else"로 간다. 이 이음은 추론이고, 그가 1월 일을 떠올려 규칙을 썼다는 근거는 없다.

**(c) 위험**
- 저자: 더한 줄을 그의 에이전트가 썼을 수 있다. "네가 쓴 규칙"보다 "네 루프에 들어간 규칙"이 안전하다.
- 원본 언급: program.md 제목이 "# autoresearch"라 그도 출처를 숨기지 않는다. 그래도 "Karpathy 틀"을 앞세우면 "베꼈다"로 읽힐 수 있다. 원본 이야기는 빼고 그가 더한 것만 말한다.
- 함정: simplicity criterion, "removing something and getting equal or better results", NEVER STOP, keep/discard/reset, `train.py:3` "Cherry-picked and simplified from nanochat"은 모두 원본이다. 이것을 그의 것으로 칭찬하면 틀린다.
- 11월 근거(fish README)는 "our", "the team's"로 쓰여 있어 그 혼자의 규칙인지 미확인이다. 1위의 중심 근거는 그 혼자의 레포(looped-transformer, milesChess)에 둔다.
- 너무 파고든 느낌: "52 and 58"이나 `tester.py:36` 같은 1월의 작은 줄을 DM에 넣으면 감시하는 느낌이 든다. DM에는 높은 층(판정 규칙)만 쓴다.

### 2위. 남길지 버릴지의 결정이 그의 눈에서 실행 가능한 판정으로 옮겨 갔다. 1월의 가장 큰 버림은 줄기 하나였고, 11월에는 변경마다 같은 문을 지난다.

**(a) 원문 근거**
- 1월에는 그가 출력을 읽고 정했다: `tester/local_tester.py:137` `print(f"Running {len(maps) * 2} matches")`, `:156-191` 지도별 "Tied"와 "wins on as both red and blue", `:193-194` 승률. 멈춤 규칙은 없고, 결정은 커밋 제목에 남았다(1.4절의 7개).
- 1월의 가장 큰 결정: `c7d7fea` 2026-01-28 07:13 "Maybe time to start again at bot16. Could also be performance." 뒤에 `5efdefe` "Added bot16"에서 new16 줄기를 열었다(`a035be7` 2026-01-29 09:05). 병합 `df7e6e1` 2026-02-08 "Merge branch 'main' into new16"의 트리는 new16 끝 `85c946e`와 같다(`git diff --quiet` 차이 없음). HEAD가 `df7e6e1`이다. bot16 뒤 main의 10커밋은 마지막 트리에 없다. 병합 메시지만 읽으면 안 보이고, 트리를 견줘야 보인다.
- 8월(그 혼자의 레포): milesChess `README.md:99-100` "The last line is the result. `H1 accepted` means keep the change, `H0 accepted` means do not." `scripts/sprt.sh:24-25` "(which includes "not good enough to keep the complexity")".
- 9월: Turbo9000 `6063d1f` 본문 "so this wants an SPRT before it is trusted for strength."
- 11월: subscribe-to-fish `README.md:21-22` "Every change was a paired test against the version before it on the same openings, and kept only if it won on fresh seeds and lost nowhere else; a week of these added up." `:74-75` "Exit codes: 0 stronger, 1 not stronger, 2 undecided (hit `--max-pairs`), 3 broken ...". `tools/sprt:21-22` "so the verdict depends on the code and the openings, never on which game finished first." 물려받은 규칙을 지우는 일도 같은 문을 지났다: `README.md:40-41` "An ablation of 66 rules found two inherited ones that had turned harmful ...; removing them was worth about +20 Elo."

**(b) 그에게 왜 의미가 있을지(추론)**
- 운영 구조의 핵심 변화다. 1월에는 그가 판정자였고(출력 읽기, 줄기째 다시 시작), 11월에는 미리 적어 둔 규칙이 판정하고 결과를 종료 코드로 돌려준다. 사람이 지켜보지 않아도 돌 수 있는 꼴이다(3위와 맞물림).
- 이 관찰은 "그 사이에 무엇을 배웠나"라는 일반 질문으로 바로 이어진다. 사용자가 원하는 질문 꼴(어떻게 일했나)과 맞다.

**(c) 위험**
- 1월에도 변경 하나씩 시험했다(`19acfd3` "Don't place cat traps too early. 62% winrate"). "1월엔 변경 단위 시험이 없었다"고 말하면 틀린다. 말할 수 있는 것은 "결정 규칙이 출력 읽기였다"와 "가장 큰 버림이 줄기 하나였다"까지다.
- new16은 접은 줄기를 가리킨다. 아픈 데를 찌르는 느낌이 날 수 있다. DM에는 `c7d7fea`와 new16을 직접 적지 말고 "1월엔 판정을 네가 했다" 정도로만 쓴다.
- 대회 제출본이 new16 쪽이었는지는 미확인이다.
- 11월 도구를 그가 지었는지는 미확인이다(4절). 그 혼자의 근거는 8월 milesChess다.
- 종료 코드 자체는 흔한 공학이다. 새로운 점은 "미리 적은 규칙 + 끝난 순서와 무관한 판정 + 변경마다 적용"이라는 조합이다.
- 숫자(53%, 45%)를 갈고리로 쓰지 않는다.

### 3위. AI 에이전트가 루프 안으로 들어왔고, 도구가 그것을 전제로 짜였다. 1월 레포에는 에이전트 흔적이 하나도 없다.

**(a) 원문 근거(날짜순)**
- BattleCode2026(2025-12..2026-02): 커밋 메시지와 파일에서 에이전트 흔적 0건, AGENTS·CLAUDE 파일 없음.
- Dodo `062e03d` 2026-04-14 "Initialize CLAUDE.md and renderdoc skills". 2026-06-07 세 커밋에 "Co-Authored-By: Claude Sonnet 4.6".
- looped-transformer `program.md`(2026-07-22, 에이전트가 도는 루프)에 그가 더한 운영 규칙: `:70` "A run kept attached to the assistant session (foreground tool call, or plain `run_in_background`) dies when the session is cancelled or restarted — this killed a control run at 88% once." `:80` "This gives each run a stable, findable log path in the repo — do not leave logs only in session-temp locations". ("출력을 맥락에 흘리지 말라"는 원본 `:99`에 이미 있으니 그의 것으로 치지 않는다.)
- milesChess `c25f3e5` 2026-08-08: 시험 도구를 넣은 같은 커밋에서 `.gitignore`에 `.claude/`.
- Turbo9000 `AGENTS.md:4-5`(2026-08-10..17) "Implement exactly what is asked. No extra commands, options, error paths or helpers for what might be needed later." copilot 커밋 6개 뒤 같은 날 `2ffd35f` 2026-08-11 "Fix copilot mistakes."
- subscribe-to-fish `d1277a2` 2026-11-25 꼬리 "Claude-Session: ...". `tools/fishlib.py:424-427` "The slot count is per machine, not per tool, so any number of tools (or agents running tools) at once can never start more JVMs than the memory holds". `:463-464` "At most 40% of the memory: the desktop, browsers and Claude sessions share this machine. Heavy testing belongs on the cluster (tools/cluster)".

**(b) 그에게 왜 의미가 있을지(추론)**
- 1월은 사람 혼자 도는 루프였다. 11월에는 에이전트가 시험을 돌리고, 사람은 규칙과 기반(기계 단위 slot, 메모리 한도, 세션과 떨어진 실행, 세션 밖 고정 로그)을 짓는다. 2위의 "판정이 규칙이 됨"과 맞물린다. 규칙이어야 에이전트에게 맡길 수 있다.
- 그가 적은 운영 규칙은 겪은 사고에서 나왔다("killed a control run at 88% once"). 같은 일을 하는 사람만 이런 줄의 값을 안다. DM을 보내는 쪽도 에이전트로 일하므로, 서로 실제로 부딪히는 문제로 말을 열 수 있다.

**(c) 위험**
- AI 사용을 짚으면 사람에 따라 "네 실력이 아니라 AI 덕"으로 들릴 수 있다. 그는 Co-Authored-By와 Claude-Session을 스스로 남기니 금기는 아니다. 그래도 "에이전트가 했다"가 아니라 "에이전트가 돌 자리를 지었다"로 말한다.
- fish의 slot 주석은 팀원이나 에이전트가 썼을 수 있다. fish의 도구와 엔진은 1월 뒤에 만들어졌지만 누가 지었는지는 미확인이다.
- "88%" 일화는 너무 구체적이다. DM에는 넣지 않는다.
- "1월 0건 → 11월 전제"의 까닭은 추론이다. 비공개 작업은 보지 못했다.

### DM에 덧붙일 수 있는 구절(영어, 고르기용)

사용자는 자기 초안의 내용은 두고 디테일만 더하기를 바란다(아래 "메모리에서 온 것"). 그래서 문장을 새로 쓰지 않고 끼울 구절만 둔다. 그가 줄표를 싫어하므로(Turbo9000 `AGENTS.md:7`, Dodo `AGENTS.md:49`) 줄표(—)는 쓰지 않았다.

1. "the judging rules you added to your autoresearch loop (the real target over the proxy, and nothing inside the noise counts as a win)"
2. "how the keep or throw away call moved from reading a win rate yourself in January to a test that just exits stronger or not stronger"
3. "how your tooling is built around agents running it, one slot pool per machine and runs kept headless"

### 차순위

4. **시험 배치와 스냅샷: 폴더 사다리와 직접 대결에서, git ref와 고정 닻으로.**
   - 1월: `make clone` 폴더 복사(`clone.sh:35`), bot1–bot19, 이기면 같은 커밋에서 얼림(`bc2be31`, `c3cbc02`), 기준판을 손으로 고침(`24ae1df`). 직접 대결이라 사다리끼리 엇갈릴 수 있었다(`c7d7fea`, 숫자는 보조).
   - 8월: milesChess `README.md:16-19` "either of which can be any git ref; the default is the working tree against HEAD. Baselines are built in a temporary git worktree".
   - 11월: fish `README.md:63-64` "bots are compiled from git and cached by content under `.fish/bots`", `tools/fishlib.py:216` "Keyed by content, so the working tree and a ref with the same code share a build and their games.", `README.md:76-77` 판마다 캐시. `tools/sprt:13-19` `--ref`: 두 후보가 같은 닻(jan29)과 같은 판을 두고 겨뤄 "Openings both bots play alike cancel ... the reference's own edge over the base drops out." 상수는 다시 빌드하지 않고 바꿈(`engine/java/fish/Host.java:121-123` "tuning a constant needs no recompile").
   - 위험: Turbo9000의 태그 기준판은 Adrian Tudev의 것이다. fish 저자는 미확인이다. 공학적으로 흔한 이야기로 들릴 수 있다.
5. **질문마다 다른 계측기.** 1월에는 강함, 성능, 고장이 한 승률에 섞였다(디버그 기권 `RobotPlayer.java.j2:35`, "Could also be performance"). 8월에는 속도와 강함을 갈랐다(milesChess `README.md:42-44` "It cannot measure strength, since a slower engine scores the same."). 9월에는 속도를 따로 재고 강함은 SPRT에 맡겼다(Turbo9000 `6063d1f`). 11월에는 충실도(`tools/verify`, `README.md:119-121`, `engine/same-play.txt`), 속도(`tools/bench`), 강함(`tools/sprt`), 고장(exit 3, `--strict`)이 따로 있고, 판마다 예외, 연산 초과, 바이트코드를 남긴다(`engine/src/main.cpp:145-148`). 위험: 기술적이고 긱하다.
6. **기록 방식.** 2024년 도구 없는 Elo 주장(`6c9ab69`) → 1월 제목의 승률 → 8월 제목의 오차 막대(`17ca17e`) → 9월 본문에 SPRT 출력 전체(`f6f5077`) → 11월 커밋 본문의 재현 명령(`d1277a2`), 코드 주석의 ablation 이름(`KingTraps.java:13-14` "(Ring cat traps were tried too: no gain, ablation kt-ringcat.)")과 잰 값(`TrapAvoid.java:14-20` "Measured, it springs about as many traps as before ..."). 위험: 11월 근거의 저자가 미확인이다.

### DM에서 피할 것

- simplicity criterion, NEVER STOP, keep/discard를 그의 생각으로 칭찬하기(원본 틀이다).
- jan29나 awubot을 그의 BC2026 봇이라 부르기, fish를 그 혼자 지었다고 말하기(4절).
- Turbo9000의 태그 기준판을 그의 것으로 말하기(Adrian Tudev).
- 커밋 제목의 승률이나 "88%" 같은 숫자를 갈고리로 쓰기.
- 이동 중 장소, 사는 도시 같은 사생활.
- "이 방식으로 결선에 갔다" 같은 인과.
- 줄표(—).

## 메모리에서 온 것

- 대회 레포(florent-code-league) 메모의 DM 예절 노트: 사용자는 상위 선수에게 작업 방식만 묻고 코드나 세팅은 요구하지 않는다. 2026-12-09 Miles에게 보낼 초안을 두고 사용자는 "너무 긱한데? ... 이건 너무 국소적인 형태의 질문이라 좀 별로야", "내가 적은 부분에서 디테일만 첨가를 하고, 내용은 바꾸지 마."라고 했다. 그래서 8절의 구절은 끼울 디테일로만 두었고, 차순위 5(계측기)는 긱하다는 위험을 적었다.
