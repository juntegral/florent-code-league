# subscribe-to-fish 정밀 독해: README 밖의 설계 결정 (2026-12-10)

- 대상: 클론 `/home/user/quesswho/subscribe-to-fish`. 커밋은 `d1277a24d7556fe38373c5c7e18e70056e6bdd26` 하나뿐이다(작성자·커미터 quesswho, 2026-11-25, 원격 `github.com/quesswho/subscribe-to-fish`, 태그 없음). 커밋 본문은 재현 명령으로 끝나고, 그 뒤에 `Claude-Session:` 꼬리말 한 줄이 붙어 있다(`git log -1 --format=%B`).
- 방법: 읽기만 했다. 클론 안의 코드는 실행하지 않았다. 셈은 `grep`/`awk`/`find`/`git ls-files`/`git log`로 했고, 수식 재계산은 스크래치패드에 둔 내 스크립트를 `python3 -I`로 돌렸다(`minpairs_llr.py`, `readme_llr*.py`; 그의 코드를 복사하거나 import하지 않음).
- 표기
  - [README]: `README.md`에 있음.
  - [engine/README]: `engine/README.md`에만 있음.
  - [코드]: 코드·주석에만 있음.
  - (기존): 의뢰서에 "이미 찾은 것"으로 적힌 것. 깊이를 더한 경우만 다시 적었다.
  - "추론": 원문에 없는 내 해석. "미확인": 확인하지 못한 것.
- 인용은 영어 원문 그대로 옮겼다. 위치는 클론 루트 기준 `파일:줄`이다.

## 0. 한 줄 요약

그가 공들인 곳은 빠른 엔진 자체보다 **결과를 믿을 수 있게 하는 배관**이다(종합, 추론). 개별 근거는 모두 원문에 있다.
- 엔진이 바뀌면 캐시가 비고, 증거를 적은 한 줄이 있을 때만 옛 판이 되살아난다.
- 판정은 코드와 오프닝만의 함수로 짰고, 실패는 판정이 되지 않는다.
- 한 기계를 여러 도구와 에이전트가 함께 쓰는 것을 처음부터 전제했다.
- 규칙의 이유와 버린 시도를 코드 옆에 적었다.

## 1. 상위 5 (운영 구조 기준: 사람·에이전트·도구의 고리)

순서는 지시받은 기준을 따랐다. 무엇이 자동이고 무엇이 사람 몫인가, 변화가 착상에서 판정을 거쳐 넣기·지우기까지 어떻게 가나, 에이전트가 무엇을 만질 수 있나, 몇 개를 동시에 어떻게 떼어 돌리나, 결과를 어떻게 기록해야 나중에도 믿을 수 있나. 숫자는 뒷받침으로만 썼다.

### 1위. same-play 장부: 엔진을 고치면 결과는 기본으로 버려지고, 재생 증거를 적은 한 줄이 있어야 되살아난다 [코드]

- 원문
  - `tools/fishlib.py:260-261`: "Results of games already played, by (bots, map content, seed). Engine changes clear it (see engine_key), except for the older engines listed in engine/same-play.txt, whose games are read too."
  - `tools/fishlib.py:289-291`: "A key goes in only after a sample of its cached games was replayed on the new engine and every result matched (tools/sameplay); list the keys it already trusted too. The file is not part of the engine key, so editing it keeps the cache."
  - `engine/same-play.txt:2-3`: "# Add a key only when `tools/sameplay KEY` matched every replayed game; keep the keys already listed." / "a5c03b65bb22  # before the NEW init-call fix (127dbaf): 1200/1200 games same (b76cc4f vs jan29 and vs challenger)"
- 막는 문제: 엔진을 고친 뒤 옛 엔진으로 둔 판이 새 판과 섞여 판정이 몰래 오염되는 것을 막는다. 반대 방향의 비용도 막는다. 엔진을 조금만 고쳐도 쌓은 판을 모두 잃는 일이다.
- 운영 구조
  - 무효화는 자동이다. `engine_key`가 엔진 소스 바이트의 해시라서(`tools/fishlib.py:305-310`) 엔진이 바뀌면 새 폴더로 간다.
  - 옛 결과를 다시 믿을지는 사람(또는 지시받은 에이전트) 몫이다. 재생 검사를 하고, 그 근거(고친 커밋, 표본, 상대)를 한 줄로 남긴다.
  - 캐시는 버전 관리 밖이다(`.gitignore:1-2` "# test state: built bots and the game cache" / `.fish/`). 장부만 git 안에 있다(`git ls-files`).
  - 장부를 고쳐도 캐시는 그대로다("editing it keeps the cache").
- 그가 이해받았다고 느낄 까닭: README에는 "engine version"이라는 말 한 번뿐이다(`README.md:76-77`). 이 장치는 fishlib와 세 줄짜리 파일을 함께 읽어야 보인다.
  - 덧붙여(추론): 장부의 유일한 항목 "NEW init-call fix"는 `engine/java/fish/SharedLoader.java:417-418`의 주석과 이름이 맞는다. 그 주석은 이 순서가 관측될 수 없다고 논증한다: "After a NEW, not before it: ... NEW only allocates, so the order is not observable."
  - 같은 수정이라면, 논증으로는 결과가 바뀔 수 없는 고침도 1200판을 다시 두어 확인한 뒤에야 옛 캐시를 믿었다는 뜻이다.

### 2위. 한 기계를 여러 도구·에이전트가 나눠 쓴다는 전제 (기존 + 새 깊이) [코드]

- 기존: `tools/fishlib.py:424-427`의 기계 전체 slot("any number of tools (or agents running tools) at once can never start more JVMs than the memory holds")과 `:463-464`의 "the desktop, browsers and Claude sessions share this machine".
- 새 깊이
  - 풀 사이 교착: `tools/fishlib.py:362-363` "An idle worker gives its slot back: slots are shared by every pool on the machine, and a pool whose finished workers kept theirs while its queued games waited for one could deadlock with another pool." 놀고 있는 워커는 5초 뒤 slot을 돌려준다(`IDLE_SECONDS = 5`, `:313`).
  - 오케스트레이터 몫: `tools/fishlib.py:508` "One worker per core, minus one for the orchestrator, within the machine's slots." README는 "the tools run one worker per core"로만 적었다(`README.md:117`).
  - 남의 메모리도 본다: `:426-427` "A process also waits while the machine has less than MIN_FREE_GB available, whatever else is using it." 여기서 `MIN_FREE_GB = 6.0`이다(`:430`). 기다린 지 10초면 이유를 출력한다(`:482-484`).
  - 빌드도 slot을 잡는다: `:154` "with slot():  # javac takes up to 4 GB".
  - 동시 제출: `:136-139` "Several processes may build the same key at once (parallel tools/cluster submissions): each works in its own temporary folder, the first rename wins and the others drop theirs, so nobody ever reads a half-written build or source tree." 계측한 클래스 캐시도 pid 임시 파일과 원자적 이동으로 쓴다(`engine/java/fish/SharedLoader.java:134-137`). 캐시에 쓰지 못해도 계측 결과는 그대로 쓰고 캐시만 건너뛴다(`SharedLoader.java:139` "a read-only cache just means doing the work").
  - 클러스터: `:439` "Physical memory, or the cgroup's limit when lower (a Slurm job)." 클러스터 작업은 `FISH_SLOTS`를 코어 수로 둔다(`:464`). `tools/cluster`는 스냅숏에 없다.
  - `:325` "pools may share one": 결과 큐 하나를 여러 풀이 나눠 쓸 수 있다. 스냅숏의 도구 중 이 인자를 쓰는 것은 없다(`grep "results="`). 그러니 여러 풀을 한 프로세스에서 돌리는 도구가 스냅숏 밖에 있었을 것이다(추론).
- 막는 문제
  - 에이전트마다 "코어 수만큼" 워커를 띄워 메모리를 넘기는 것.
  - 풀끼리 slot을 쥐고 서로 기다리는 교착.
  - 반쯤 쓴 빌드를 읽는 것.
  - 오케스트레이터가 CPU를 못 받는 것.
- 운영 구조: 동시성의 상한이 도구별이 아니라 기계별이다. 무거운 시험은 클러스터로 내보낸다. slot 수는 (전체 메모리 − 6 GB)의 40%를 1.5 GB로 나눈 값과 코어−1 중 작은 쪽이다. 주석이 드는 까닭은 데스크톱, 브라우저, Claude 세션이 같은 기계를 쓴다는 것이다(`:463-465`, `:429`).
- 그가 이해받았다고 느낄 까닭: "agents running tools", "Claude sessions", "orchestrator", "deadlock"은 README에 한 번도 나오지 않는다(grep 0건). 이 부분이 "에이전트 여럿이 함께 쓰는 작업 방식"을 가장 직접 드러낸다.

### 3위. 판정의 경계: 입력은 코드와 오프닝뿐이고, 실패는 판정이 아니며, 넣기는 도구 밖이다 (기존 + 새 깊이) [코드]

- 기존: `tools/sprt:21-22`의 보낸 순서 채점과 `:121-122`의 `advance()` 주석.
- 새 깊이
  - 오프닝 순서는 결정적이다: `tools/sprt:41` "Deterministic order: all maps at one seed (shuffled), then the next seed. Reruns hit the cache." 시드마다 모든 지도가 한 번씩 나오므로, 어디서 멈춰도 지도 비중이 고르다(추론).
  - 한 오프닝의 판은 함께 보낸다: `:183` "Keep every worker busy; an opening's games go out together." 그래서 앞부분 채점이 오래 막히지 않는다(추론).
  - 종료 코드는 넷이다. 코드 쪽 문구가 README보다 넓다.
    - `tools/sprt:24-25`: "Exit: 0 stronger, 1 not stronger, 2 undecided, 3 broken (an engine error in any game, or bot exceptions with --strict) or could not run."
    - README(`README.md:74-75`)에는 "could not run"이 없다.
    - `tools/fishlib.py:33` `def die(msg, code=3):` 때문에 컴파일 실패, 모르는 봇, 지도 없음, 엔진 미빌드도 모두 3이다.
  - 실패는 판정이 되지 않는다.
    - 엔진 오류가 하나라도 모이면 더 보내지 않는다(`tools/sprt:184` `and not errors`). 통계가 어느 쪽이든 `BROKEN`과 3으로 끝난다(`:240-242`).
    - 오류 결과는 캐시하지 않는다(`tools/fishlib.py:280-281` `if not self.enabled or "error" in result:` / `return`).
    - 죽은 워커의 판은 새 워커에서 한 번 다시 둔다(`:372`). 그래도 깨지면 "a broken game is reported, not fatal"(`:389`).
    - 사용자 중단은 1(NOT STRONGER)이 아니라 2(UNDECIDED)다(`tools/sprt:223-225`).
  - 후보 ref에서는 봇 폴더만 가져온다.
    - `tools/fishlib.py:204` `git("rev-parse", f"{name}:src/{BOT_PACKAGE}")`, `:212` `["git", "archive", name, f"src/{BOT_PACKAGE}"]`.
    - 엔진·도구·지도·상대는 도구를 돌리는 체크아웃의 것이다. 그래서 갈래가 엔진이나 판정 도구를 고쳐도 그 갈래의 판정에는 들어가지 않는다(코드로 확인한 동작).
    - 그것이 이 목적으로 지은 설계인지는 추론이다.
    - `wt`일 때는 같은 체크아웃이 심판이기도 하다(경계).
  - 도구는 묻는 쪽을 막지 않는다: 같은 코드끼리 견줘도 출력만 하고 계속 돈다(`tools/sprt:78-81`).
  - 넣기는 도구 밖이다.
    - README의 넣기 규칙은 "kept only if it won on fresh seeds and lost nowhere else"다(`README.md:21-22`).
    - 새 시드로 다시 돌리기와 "다른 데서 지지 않음" 확인을 자동으로 하는 도구는 스냅숏에 없다.
    - sprt는 약한 지도와 강한 지도 각 6장을 찍어 그 재료만 준다(`tools/sprt:236-239`).
- 막는 문제
  - 빨리 끝난 판이 먼저 채점되어 이른 멈춤이 한쪽으로 기우는 것. 판 길이와 결과가 얽혀 있다는 점은 추론이다.
  - 캐시가 있느냐 없느냐로 판정이 달라지는 것.
  - 엔진 오류나 중단이 "더 약함"으로 읽히는 것.
  - 깨진 판이 캐시에 남아 다음 시험을 오염시키는 것.
- 운영 구조
  - 자동: 판 두기, 캐시, STRONGER/NOT/UNDECIDED/BROKEN.
  - 부르는 쪽의 몫: 가설(`--elo0/--elo1`), 지도, 시드, 상대, `--strict`, 그리고 넣기.
  - 종료 코드 넷은 사람이 아니라 부르는 프로그램(오케스트레이터나 에이전트)과 맺은 약속으로 읽힌다(추론).

### 4위. `--ref` 기준선: 아이디어 갈래 여럿을 한 기준선과 같은 오프닝에서 견준다 [코드, README에 0건]

- 원문
  - `tools/sprt:13`: "tools/sprt my-branch --ref research --base jan29     paired: my-branch against research, both playing jan29"
  - `tools/sprt:15-19`: "With --ref, the candidate and the reference both play the base on the same openings and the test is on the difference of their pair scores per opening (pentanomial GSPRT). Openings both bots play alike cancel, so a decision takes several times fewer games, and the reference's own edge over the base drops out. Its games come from the cache when played before. elo0/elo1 are then Elo of the candidate over the reference, measured against the base (default 0 and 5)."
  - `tools/sprtmath.py:74-76`: "H0 and H1 means of t: the candidate elo0 or elo1 Elo above the reference, both measured against the opponent at the reference's score there (so elo0 = 0 is t = 0.5 exactly)."
  - `tools/sprt:98`: `flips = [0, 0]  # paired mode: games lost->won and won->lost against the reference's game in that seat`, 출력 `:161`.
- 코드로 확인한 동작
  - 판 키에는 역할(후보·기준)이 없다. 키는 `{a.key}_{b.key}{xray}{props}/{map.stem}_{_file_hash(map)}_{seed}`다(`tools/fishlib.py:246`).
  - 그래서 기준선의 판은 `tools/sprt research --base jan29`로 둔 판과 같은 캐시 항목이다. 기준선은 한 번만 값을 치르고, 갈래마다 자기 판만 둔다.
- 막는 문제
  - 아이디어마다 기준선의 판을 다시 두는 비용.
  - 기준선이 상대에게 가진 우위가 차이 검정에 섞이는 것.
  - 두 봇이 똑같이 두는 오프닝이 잡음을 늘리는 것.
- 운영 구조
  - 고정 상대(`--base`), 기준 갈래(`--ref`), 아이디어 갈래 여럿을 둔다. 예시의 `research`는 기준 갈래 이름으로 보인다(추론).
  - `flips`는 변화가 실제로 몇 판의 결과를 바꿨는지 보여 준다. 켜졌나, 제 몫을 했나를 보는 재료다(추론).
  - README의 "paired test against the version before it"(`README.md:21`)가 이 모드를 가리키는지는 미확인이다. 평범한 모드도 "짝"이라고 부른다(`README.md:70`).
- 그가 이해받았다고 느낄 까닭: README에는 `--ref`가 아예 없다(grep 0건). 이 모드는 실제로 날마다 아이디어를 돌린 방식이었을 가능성이 크다(추론).

### 5위. 코드 주석이 결정 장부다: 조건부 채택, 이름 붙은 실패, 잰 기전 (기존 TrapAvoid + 새 깊이) [코드]

- 조건부 채택(지도 크기로 가름)
  - `src/awubot/robot/rat/combat/moves/ThrowPlanner.java:51-52`: "// small maps: plain positioning (jan29); on 901-1200 tiles the planner was better against both opponents" / `if (mapWidth * mapHeight <= 900) return false;`
  - `src/awubot/robot/king/KingFormationCoordinatorStrategy.java:555-556`: "On small maps (<= 900 tiles) the second king still waits for 5: the earlier one (3) gained on mid-sized and tortuous maps but lost there, against both opponents."
- 이름 붙은 실패와 음의 결과
  - `src/awubot/robot/king/KingTraps.java:13-14`: "(Ring cat traps were tried too: no gain, ablation kt-ringcat.)"
  - `src/awubot/robot/rat/CatLaneTrap.java:22`: "(healthy cats trapped from round 1: -8 vs v3)"
  - `src/awubot/robot/king/KingCombatStrategy.java:523`: "No defensive dirt toward cats: it cost 25 action cooldown and 10 cheese a block, and walled the king in."
- 리플레이에서 본 지도가 근거로 나온다
  - `KingCombatStrategy.java:51` "(gen_1_30, t_minus_five_minutes_j0, bed, gen_1_48)"
  - `KingFormationCoordinatorStrategy.java:65` "on Stash_j0", `:187` "clockwisdom_j1", `:365` "gen_1_73"
  - 생성 지도(gen)와 jitter 지도가 진단에도 쓰였다.
- 기대한 기전과 잰 기전이 다를 때 이유를 고쳐 적었다(기존 TrapAvoid에 더한 깊이)
  - `src/awubot/robot/rat/combat/TrapAvoid.java:18-20`: "Measured, it springs about as many traps as before (most moves in that state bite, grab or trap); what it gains is the healthy rat holding distance 2 instead of stepping in."
  - README도 이득을 같은 기전으로 적는다: "keeping healthy rats at that distance instead of stepping in"(`README.md:31-32`).
- 상대는 여럿이었다
  - "both opponents"가 3곳(`ThrowPlanner.java:51`, `KingFormationCoordinatorStrategy.java:556`, `TrapAvoid.java:13`), "v3"가 3곳 나온다.
  - `engine/same-play.txt:3`에는 "vs jan29 and vs challenger"가 있다.
- 지운 규칙은 코드에 흔적이 없다
  - 물려받은 두 규칙은 jan29에 있다: `opponents/jan29/awubot/robot/king/KingSpawningStrategy.java:34-36`의 `if (RobotTracker.numCats > 0 && RobotTracker.numAllies == 0) { thresh += 10; }`, 그리고 `opponents/jan29/awubot/robot/rat/combat/CombatStrategy.java:446`의 `if (enemy.location.distanceSquaredTo(GlobalArray.nearestRatKing) <= 36) return true;`.
  - 두 규칙 모두 `src/awubot`에는 없고, 지웠다는 주석도 없다(grep).
  - 스냅숏 안에서 지움의 기록은 README의 묶음 한 줄(`README.md:40-41`)뿐이다.
- 막는 문제: 다음 사람이나 다음 에이전트가 같은 실패를 되풀이하는 것. 작은 지도 예외 같은 조건을 "정리"하다 지워 버리는 것.
- 운영 구조: 넣은 규칙과 버린 시도는 그 코드 옆에 이유와 함께 남긴다. 지운 규칙은 코드에서 사라지고 README에만 묶음으로 남는다.

### 6위 밖이지만 강한 것

- 6. oracle(x-ray)이 따로 지은 빌드가 아니라 판마다 켜는 측정 장치라는 것(3.6).
- 7. 결과 JSON에 원인별 사망·피해 집계가 늘 들어가 캐시가 곧 진단 자료가 된다는 것(3.8).
- 8. 엔진 쪽의 "봇이 관측할 수 있는 것은 바뀌지 않는다" 불변식과, 확신이 없으면 느리지만 정확한 길로 물러서는 습관(3.11).

## 2. README 수준의 사실 (`README.md` 1–121줄 전체를 읽음)

여기 있는 것은 "README 밖"이 아니다.

- 봇 하나(`src/awubot`)와 fish를 담았다. fish는 공식 엔진 1.2.6과 수마다 같게 두는 C++ 재구현이고 "many times faster"이며, 시험 도구가 딸려 있다(`README.md:3-4`). 속도 배수 숫자는 저장소 어디에도 없다(grep).
- 커밋 하나짜리 스냅숏이다. 출발 봇은 팀의 최종 토너먼트 봇 `jan29`(awu7/battlecode-2026의 태그)이고, `opponents/jan29/awubot`으로 상대로 들어 있다(`README.md:6-8`).
- 결과(`README.md:12-17`)
  - 345장 모두에서 오프닝마다 자리를 바꿔 두 판씩 두었다.
  - +399.6 [+389.1, +410.8] Elo, 승률 90.9%(13120판 중 1195패), seeds 66000000, 6560짝.
  - 재현 명령: `tools/sprt wt --base opponents/jan29/awubot --maps all --seed 66000000 --max-pairs 6560 --elo0 381 --elo1 386`.
  - "games are deterministic in map, seed and bot code"(`:14`).
- 넣기 규칙: "Every change was a paired test against the version before it on the same openings, and kept only if it won on fresh seeds and lost nowhere else; a week of these added up."(`README.md:21-22`)
- 변화 여섯 묶음: 버그, 쥐 덫, 고양이 경주, 왕·경제, 전투 세부, 규칙 지우기(`README.md:24-41`). "An ablation of 66 rules found two inherited ones that had turned harmful ... about +20 Elo"(`:40-41`).
- "oracle builds (the same engine with one rule bent for one team) showed where the remaining Elo was: our baby rats' survival (enemy traps and grabs), not the king's own deaths."(`README.md:44-45`)
- Luzivog 저장소에서는 아이디어만 가져왔다. 그쪽은 AGPL이다(`README.md:47-49`). 이 스냅숏의 ref는 `HEAD`뿐이다(`:51`).
- 후보는 `wt`, 가지, 태그, 커밋 중 하나다. "bots are compiled from git and cached by content under `.fish/bots`"(`README.md:63-64`).
- sprt는 짝으로 둔다. fishtest식 GSPRT이고 기본은 Elo 0 대 10, alpha = beta = 0.05다(`README.md:66-72`).
- 종료 코드 0/1/2/3. 캐시 키는 "(bot code, map content, seed, engine version)"(`README.md:74-78`).
- 다른 도구로 run, replay, bench, verify, mapgen이 있다. 나쁜 판은 공식 엔진 리플레이로 본다(`README.md:79-88`).
- 지도 프리셋은 pool, gen, jitter, all이다. jitter는 "Good for checking that a gain is not tied to the exact pool maps." 생성 지도는 엔진 검사와 놀 수 있음 검사를 통과한다(`README.md:92-104`).
- fish의 작동(`README.md:106-117`)
  - 줄 단위 이식.
  - 공식 계측기 사용.
  - continuation.
  - 공유 클래스(awubot은 로봇마다 3.4 MB 클래스를 싣는다).
  - 따뜻한 워커("the tools run one worker per core").
- `tools/verify`는 "a hash of the whole game state"를 비교한다. `FISH_ISOLATED=1`이 있다(`README.md:119-121`).
- README에 없는 말(grep 0건)
  - `--ref`, `same-play`, `sameplay`, `slot`, `xray`, `x-ray`, `props`, `bc.testing`
  - `orchestrator`, `agent`, `Claude`, `deadlock`, `pentanomial`, `flips`, `KEY`, `git archive`, `MIN_PAIRS`, `prefix`
  - "cluster"는 한 번 나오지만 광산 무리라는 뜻이다(`README.md:35`).

## 3. README 밖 결정 상세

1위부터 5위의 근거는 1절에 다 적었다. 여기서는 1절에 없는 것만 적는다.

### 3.1 same-play 장부의 경계 [코드]

- 표본 검사다: "a sample of its cached games was replayed"(`tools/fishlib.py:289`). 실제 항목은 "1200/1200 games same"이다(`engine/same-play.txt:3`).
- 표본을 고르는 법과 크기의 규칙은 `tools/sameplay`에 있었을 텐데, 그 도구는 스냅숏에 없다(미확인).
- "keep the keys already listed"(`engine/same-play.txt:2`) 때문에 신뢰가 엔진 판을 넘어 이어진다(전이). 설계에서 고른 쪽으로 보인다(추론).
- 읽기 순서는 현재 엔진의 폴더가 먼저다: "The current engine's game folder, then those of the engines it plays the same as."(`tools/fishlib.py:301`) 쓰기는 현재 폴더에만 한다(`:282`).

### 3.6 oracle(x-ray): 따로 지은 빌드가 아니라 판마다 켜는 측정 장치 [코드; README는 "oracle builds"라고만 함]

- `tools/sprt:66-69`: "oracle: the candidate's rats sense a full circle (what perfect vision is worth); 'robots' or 'map' for only robots or only the map, 'team' for robots that any allied rat sees"
- 후보 자리에만 켠다: `tools/sprt:194-195` `if args.xray and role == "c": xray = ("A" if seat_a else "B") + ...`
- 판 키에 들어간다: `tools/fishlib.py:244` `xray = f"_xray{self.xray}" if self.xray else ""`. 그래서 보통 판의 캐시와 섞이지 않는다.
- 엔진 쪽 구현
  - `engine/src/game/world.hpp:171-174`: "Testing oracle (x-ray): the team's rats sense a full circle, their vision radius in every direction, for robots (SEE_ROBOTS), the map (SEE_MAP) or both. Actions and rules that depend on facing (attacking, grabbing from behind, carrying in front) keep the real cone." / "SEE_TEAM: robots that any allied rat sees, within the rat's own vision radius (perfect sharing)."
  - `engine/src/game/world.cpp:724`: "Acting needs the real vision cone, x-ray or not."
  - SEE_TEAM도 제 시야 반경 안으로 묶인다(`world.cpp:703`).
- 같은 코드 경고는 x-ray일 때만 꺼진다(`tools/sprt:78`, `:80`의 `and not args.xray`). 같은 봇에 oracle만 켜서 견주는 것이 의도한 쓰임으로 보인다(추론). 정확한 명령은 스냅숏에 없다.
- x-ray는 적 함정을 보여 주지 않는다
  - 근거: `engine/src/host/jvm.cpp:49` `const Trap* trap = w.trapAt(l, self.team);`. MapInfo에는 제 팀의 함정만 적힌다. README도 "Traps are invisible to the other team."라고 적는다(`README.md:30`).
  - 그러니 README `:44-45`의 "enemy traps and grabs" 결론은 x-ray만으로는 나올 수 없다. 스냅숏 밖의 다른 oracle이나 3.8의 원인별 통계에서 왔을 것이다(추론).
  - 스냅숏에 남은 oracle은 x-ray 하나다.
- 막는 문제
  - 아이디어(예: 시야 공유)를 짓기 전에 그 상한을 모르는 것.
  - oracle이 행동까지 바꿔 상한을 부풀리는 것.
  - oracle 판이 보통 판과 섞이는 것.

### 3.7 후보 짓기와 내용 키 [README 일부 + 코드]

- `wt`는 `ROOT/src/awubot`을 그 자리에서 읽는다(`tools/fishlib.py:200-201`).
- ref는 트리 id로 `.fish/src/<tree[:16]>`에 `git archive`를 풀고, 원자적으로 게시한다(`:203-215`). 작업 트리는 건드리지 않는다.
- `tools/fishlib.py:216`: "Keyed by content, so the working tree and a ref with the same code share a build and their games." 키는 상대 경로와 바이트를 sha256한 값의 앞 16자다(`:128-133`).
- `tools/fishlib.py:172-173`: "(its KEY file, written by build_bot, so a build shipped elsewhere keeps its games in the cache)". 다른 기계(클러스터)에서 지은 빌드도 같은 키로 캐시를 나눈다.
- 다른 팀의 소스 폴더는 `<pkg>-<hash>` 키를 받는다(`:190-199`). 컴파일된 폴더는 KEY 파일이 있으면 그것을, 없으면 `dir-<class 해시>`를 쓴다(`:171-181`).
- 작업 트리는 배제하지 않는다. 오히려 기본 후보다(`tools/sprt:53` `default="wt"`, `:8` "the working tree's bot against HEAD").
- 막는 문제
  - 커밋만 다르고 코드가 같은데 판을 다시 두는 것.
  - 다른 기계에서 둔 판이 키가 달라 버려지는 것.
  - 옛 ref를 시험하려고 작업 트리를 바꿔야 하는 것.

### 3.8 결과 JSON이 곧 진단 자료다 [코드]

- `engine/src/game/world.hpp:143`: "Damage statistics by source (no effect on the game): hp kings lost, kings and baby rats killed."
- `engine/src/game/world.cpp:258`: "Statistics only (what hurt and what killed each team's robots); no effect on the game."
- 결과 JSON에 `kingDamage`/`kingKilledBy`/`ratKilledBy`가 원인별로 들어간다(`engine/src/main.cpp:156-158`). 원인은 bite, scratch, pounce, crush, eaten, throwHit, thrown, trap, starve, fuse, other다(`world.hpp:146-147`).
- 캐시는 결과 JSON을 통째로 저장한다(`tools/fishlib.py:284`). 그래서 캐시된 모든 판이 사망 원인 집계를 지닌다.
- 스냅숏 도구 중 이 필드를 읽는 것은 없다(grep). 분석 도구는 스냅숏 밖에 있었을 것이다(추론).
- README의 "our baby rats' survival ..., not the king's own deaths"는 `ratKilledBy` 대 `kingKilledBy`의 꼴과 맞는다(추론).
- `"pinned"`(`main.cpp:148`)는 고립 모드에서 yield하지 못한 멈춤의 수다(`engine/java/fish/Sandbox.java:42` "Pauses that could not yield (inside a static initialiser in isolated mode): they run on into the turn."). 어떤 도구도 읽지 않는다(grep).
- timeline은 판 키에 없다. 주석은 "not cached"라고 한다(`tools/fishlib.py:239`). sprt는 timeline을 켜지 않고 run은 캐시를 쓰지 않으니, 이 말은 쓰임새 덕에 성립한다.
- 막는 문제: 진 판의 원인을 보려고 판을 다시 돌리는 것, 그리고 집계가 게임을 바꾸는 것.

### 3.9 props: 다시 컴파일하지 않는 조율 [코드]

- `engine/java/fish/Host.java:121-123`: "The game's bc.testing properties ("A.f_dmg=12;B.x=1"), which bots read with System.getProperty (Battlecode copies bc.testing.* into the sandbox): tuning a constant needs no recompile. A previous game's keys are blanked, and bots treat an empty value as unset."
- props의 해시가 판 키에 들어간다(`tools/fishlib.py:245`).
- 스냅숏의 두 봇 모두 `getProperty`가 0건이고(grep), props를 넘기는 도구도 없다. 이것이 66규칙 ablation의 스위치였을 수 있으나 미확인이다(추론).
- 막는 문제: 상수 하나마다 다시 컴파일하고 키가 바뀌는 것, 그리고 따뜻한 워커에서 앞 판의 값이 다음 판으로 새는 것.

### 3.10 지도: jitter와 gen의 결정성 [README + 코드]

- `tools/mapgen:12-14`: "jitter: moves the mines, kings and cat patrols of a pool map a little and reshapes some walls and dirt, so a bot is tested on the same kind of game without the exact map." 그리고 `:16` "Output is deterministic in --seed."
- 사본마다 난수를 따로 둔다
  - `tools/mapgen:598` `rng = random.Random(zlib.crc32(f"{name}/{k}/{args.seed}".encode()))`
  - fresh는 `random.Random(args.seed * 1000003 + i)`를 쓴다(`:582`).
  - 사본 k는 (지도 이름, k, 시드)에만 달려 있다. 풀에 지도를 더하거나 빼도 다른 사본은 바이트 하나 안 바뀐다. 그래서 지도 해시를 키로 쓰는 캐시가 살아남는다(추론, 원문에 동기는 없음).
- `tools/mapgen:500`: "Each mirrored pair moves a few cells; the last attempt keeps it where it was." 시도 예산은 80번이다(`:457`).
- 고양이 거울 확인: `:391-392` "The mirrored cat starts at its first waypoint, like the original does." 놀 수 있음의 문턱은 연결 성분이 열린 칸의 0.93이다(`:401`).
- 스냅숏 셈
  - `testmaps/jitter` 166장 = 원본 82장 × 사본 2(`_j0`, `_j1`) + 원본 2장 × 사본 1. 도구 기본값은 `--copies 4`다(`:567`).
  - pool 99(`maps/` 103 − SKIP 4) + gen 80 + jitter 166 = 345. README의 345와 맞는다.
- 막는 문제: 정확한 풀 지도에 과적합하는 것, 지도를 다시 만들 때 캐시가 무너지는 것, 그리고 옮길 자리가 없어 지도를 못 만드는 것.

### 3.11 엔진 충실성: "봇이 관측할 수 있는 것은 바뀌지 않는다"와 물러서기 [engine/README + 코드]

- 목표: `engine/README.md:3-4` "it must play move for move like the official engine, so a result on fish is a result on the real game."
- 같은 불변식이 세 곳에 나온다
  - `engine/README.md:51-52`: "Bytecode counts are compiled in before the rewrite, so nothing a bot can observe changes."
  - `engine/java/fish/Outliner.java:20`: "The call to the helper and the code around it are not instrumented, so nothing a bot can observe changes."
  - `SharedLoader.java:45`: "Bytecode counts are compiled into the instrumented code before this rewrite, so they do not change."
- 이상한 점도 일부러 따른다: `engine/src/game/world.cpp:1-3` "Method order and side-effect order follow the Java sources on purpose: several official quirks (...) change outcomes, and matching them is the point."
- 확신이 없으면 느리지만 정확한 길로 물러선다
  - `engine/java/fish/SharedSafety.java:17-18`: "Enum.valueOf, EnumMap and EnumSet would then hand one robot another robot's constants. A bot that uses them runs isolated."
  - `Outliner.java:58`: "A method the analysis cannot handle stays as it is." try/catch가 있는 메서드는 아예 자르지 않는다(`:54`).
  - `Spill.java:4-6`: "...with no instrumented code in between, so no robot can pause and let another robot overwrite a value."
  - 캐시 읽기 오류는 그냥 미스로 친다(`tools/fishlib.py:275`).
- 알려진 차이는 적어 둔다
  - 동전 던지기를 게임 시드에서 뽑는다(`engine/README.md:32-33`, `world.cpp:59` `arbitraryRand_(seed ^ 0x5eed)`).
  - 고양이 난수는 판마다 새로 시작한다: "static in the official engine, so fresh per game when one game runs per JVM"(`engine/README.md:29-30`).
  - 고립 모드의 pinned 멈춤(3.8).
- 확인: `engine/README.md:72` "Run it after any change here."
- 막는 문제: 속도를 위한 재작성이 결과를 바꾸는 것, 분석이 실패해도 결과가 바뀌는 것, 그리고 차이를 모른 채 쓰는 것.

### 3.12 통계 세부 [코드]

- 무승부가 없다: `tools/sprtmath.py:3-4` "Battlecode games always have a winner, so there are no draws to model."
- 최소 짝: `MIN_PAIRS = 20`(`tools/sprtmath.py:37`), `tools/sprt:170`.
- 분산 평활: `tools/sprtmath.py:43-44` "The variance is estimated with one extra pair of each outcome, so a short run where every pair went the same way cannot look certain." 평균에는 평활을 하지 않고 분산에만 한다(`:45-46`). `--ref`도 같다(`:83`).
- 내 재계산(`minpairs_llr.py`, 기본 0 대 10)
  - 20짝이 모두 2–0이어도 LLR은 2.831로 상한 2.944보다 낮다. 21짝에서 3.091이 된다. 그러니 가장 이른 STRONGER는 21짝(42판)이다.
  - 평활을 빼면 분산이 0이라 LLR이 무한대가 된다.
- README 재현 명령의 381/386(추론, 숫자는 뒷받침용)
  - 내 재계산(`readme_llr*.py`)으로 1195패와 README 구간 [+389.1, +410.8]에 맞는 짝 분포를 넣으면, 6560짝의 LLR이 2.944–2.954로 상한 2.944 바로 위아래다.
  - 그러니 그 가설값은 재현이 6560짝 무렵에 멈추도록 고른 것으로 보인다. 짝 분포는 README에 없다.

## 4. 확인 요청 항목의 답 (의뢰 3번)

| 질문 | 답 | 근거 |
|---|---|---|
| 후보를 어떻게 짓나, 작업 트리는 배제하나 | `wt`는 그 자리에서 해시·컴파일한다. ref는 `git archive {ref} src/awubot`를 트리 id 폴더에 풀어 짓는다. 작업 트리는 배제하지 않고 오히려 기본 후보다. ref에서 가져오는 것은 `src/awubot`뿐이다 | `tools/fishlib.py:200-217`, `tools/sprt:53` |
| 캐시 키 | `{A키}_{B키}[_xray..][_p<props sha256 앞10>]/{지도이름}_{지도 바이트 sha256 앞10}_{시드}`, 폴더는 `.fish/games/<engine_key>`. engine_key는 `engine/src/**` 모든 파일과 `engine/java/**.java`의 바이트를 sha256한 앞 12자. 자리 순서가 키에 든다. 오류는 캐시하지 않는다. same-play 키 폴더도 읽는다 | `tools/fishlib.py:243-256`, `:265`, `:280`, `:300-310` |
| 키에 없는 것 | JDK 판, 공식 엔진 판(`engine_version.txt` 1.2.6, `build.gradle:65`), Makefile 플래그, timeline | `tools/fishlib.py:305-310` |
| 지도 jitter | 사본마다 `Random(crc32("이름/k/시드"))`. 벽을 밀고, 흙을 바꾸고, 광산·왕은 ±3, 고양이 경유점은 ±2이고, 모두 검사를 통과해야 한다. 쓰는 까닭은 "the same kind of game without the exact map" | `tools/mapgen:12-14`, `:455-537`, `:598` |
| `--ref` | 후보와 기준이 같은 상대를 같은 오프닝에서 둔다. 오프닝별 점수 차 d로 펜타노미얼 GSPRT를 돌린다. 가설은 기준의 점수 자리에서 잰 "기준 위 Elo"이고 기본은 0/5다. 기준의 판은 캐시에서 온다. flips를 출력한다 | `tools/sprt:13-19`, `:72-73`, `:98`, `:131-136`; `tools/sprtmath.py:55-86` |
| 종료 코드 | 0 강함, 1 아님, 2 못 가름(최대 짝, 더 둘 판 없음, 중단), 3 깨짐(엔진 오류는 판정을 덮어씀, `--strict` 예외, 실행 불가 `die`) | `tools/sprt:24-25`, `:177-178`, `:212-213`, `:223-225`, `:240-247`; `tools/fishlib.py:33` |
| MIN_PAIRS와 분산 보정 | 20짝 전에는 판정하지 않는다. 분산에만 결과마다 +1 | `tools/sprtmath.py:37`, `:43-48`; `tools/sprt:170` |
| oracle 구현 | 따로 지은 빌드가 아니라 판마다 넘기는 `xray` 인자다. C++ `World::sees`가 후보 쪽 감지만 넓히고 행동은 진짜 원뿔로 둔다. 키에 들어가고 후보 자리에만 켠다. x-ray 말고 다른 oracle은 스냅숏에 없다 | 3.6 |
| ablation 도구 | 스냅숏에 없다. 흔적은 `README.md:40-41`과 `KingTraps.java:14`의 "ablation kt-ringcat"뿐이다. 끄는 방식(코드 고침인지 props인지)은 미확인이다 | 1절 5위, 3.9 |

## 5. 여러 결정을 꿰는 생각

아래 다섯 줄의 묶음은 내 종합이라 추론이다. 각 줄의 근거는 원문 인용이다.

1. **판정은 봇 코드, 지도 내용, 시드, 엔진 소스만의 함수다.** 가장 가까운 원문 두 개:
   - "the verdict depends on the code and the openings, never on which game finished first"(`tools/sprt:21-22`)
   - "games are deterministic in map, seed and bot code"(`README.md:14`)

   이를 받치는 장치:
   - 내용 키(`tools/fishlib.py:216`, `:243-246`)와 엔진 소스 해시(`:305-310`)
   - 결정적 오프닝 순서(`tools/sprt:41`)
   - 시드에서 뽑는 동전(`engine/README.md:32-33`), 판마다 새로 시작하는 고양이 난수(`:29-30`), 판마다 비우는 props(`Host.java:122-123`)
   - 지도 사본별 crc32 시드(`tools/mapgen:598`)
2. **결과는 기본으로 버리고, 증거가 있을 때만 다시 쓴다.**
   - 엔진이 바뀌면 캐시가 빈다(`tools/fishlib.py:260`).
   - 재생 증거가 있는 키만 장부에 들어간다(`engine/same-play.txt:2`).
   - 오류는 캐시하지 않는다(`:280`). 읽기 오류는 미스로 친다(`:275`).
3. **실패, 중단, 불확실은 "아니오"가 아니다.** BROKEN=3이 판정을 덮어쓰고(`tools/sprt:240-242`), 중단은 2다(`:223-225`).
4. **기계는 여럿이 나눠 쓴다.** 기계별 slot, 오케스트레이터 몫, 교착 방지, 클러스터로 내보내기(1절 2위).
5. **빠르게 하되, 확신이 없으면 느리고 정확한 길로 간다.** SharedSafety, Outliner, 읽기 전용 캐시, `FISH_ISOLATED`(3.11).

에이전트에게 무엇을 허락하고 무엇을 막는지 적은 파일(AGENTS.md, CLAUDE.md, 노트)은 스냅숏에 없다(`git ls-files`). 편집하는 쪽을 향한 규칙 문장은 둘뿐이다. 하나는 `engine/same-play.txt:2`("Add a key only when ...; keep the keys already listed.")이고, 다른 하나는 `engine/README.md:72`("Run it after any change here.")다. 에이전트를 위한 규칙이었는지는 추론이다.

## 6. 미묘한 버그와 경계 사례 (확신도 표시)

1. **`wt` 빌드의 경쟁 상태.** 기전에 대한 확신은 높고, 실제로 일어날 가능성은 중간–낮음이다. 다만 에이전트를 백그라운드로 돌리면 가능성이 커진다.
   - 키는 작업 트리를 그 자리에서 해시해 정한다(`tools/fishlib.py:217`).
   - 컴파일은 파일 목록을 뽑고(`:153`) slot을 기다린 뒤(`:154`) javac가 그때의 파일을 읽는다(`:155-156`).
   - slot은 기계 전체가 나눠 쓴다. 다른 시험이 slot을 다 쥐고 있으면 기다림이 길다.
   - 그 사이 `src/awubot`을 고치면 새 코드가 옛 키 `.fish/bots/K` 아래 컴파일되고 KEY 파일도 K로 적힌다(`:222`).
   - 뒤에 내용이 K인 ref를 시험하면 이 빌드를 다시 쓴다(`:219`, `:216` "a ref with the same code share a build and their games"). 그 판들도 K 아래 캐시된다.
   - ref는 바뀌지 않는 폴더로 먼저 옮겨 놓으므로 안전하다(`:207-215`).
   - 고치는 길: `wt`도 ref처럼 임시 폴더로 복사한 뒤 해시하고 컴파일한다. 첫 DM 재료는 아니다.
2. **게임 캐시 키에 JDK 판이 없다.** 빠진 것은 확실하고, 영향은 낮거나 미확인이다.
   - `engine/README.md:17-19`는 바이트코드 비용이 "come from the running JDK"라고 한다. 클래스 캐시 키는 `java.version`을 넣는다(`SharedLoader.java:102`, `:112`).
   - 그런데 게임 캐시의 engine_key는 엔진 소스만 해시한다(`tools/fishlib.py:305-310`). `tools/setup:9`는 `latest/21/ga`를 받는다(판을 고정하지 않음).
   - 공식 엔진 jar 판(`engine_version.txt`)과 Makefile 플래그도 키 밖이다.
   - "a build shipped elsewhere keeps its games in the cache"(`:172-173`)처럼 다른 기계의 결과를 합치는 쓰임이 있다면, JDK 판이 섞일 수 있다(추론).
3. **고립 모드의 pinned 멈춤을 세기만 하고 보여 주지 않는다.** 확신은 중간, 영향은 낮다.
   - 공식 엔진과 다른 동작으로 알려진 것이다(`Sandbox.java:42-43`).
   - `"pinned"`로 세지만(`main.cpp:148`) sprt와 run은 출력하지 않는다(grep).
   - awubot은 enum 캐시를 쓰지 않아 공유 모드라 영향이 없다. enum을 쓰는 남의 봇이면 고립 모드로 간다(`SharedSafety.java:17-18`).
4. **벽시계로 재는 규칙이 하나 있다.** 확신은 높고, 영향은 아주 낮다(추론).
   - 팀 봇 시간이 1200초를 넘으면 기권한다(`engine/src/host/jvm.cpp:449`, `engine/src/game/types.hpp:158`).
   - 그 시간은 `System.nanoTime()`의 경과로 잰다(`Sandbox.java:153-157`). 그래서 기계가 과부하되면 이론상 결정성을 깨는 유일한 지점이다.
   - slot 상한(코어−1)이 그 지점을 멀리 둔다.
5. 사소한 것
   - README의 "a hash of the whole game state"(`README.md:119`)는 단순화다. 해시는 함정, 공유 배열, 바이트코드를 넣지 않는다(`world.cpp:1555-1583`; `engine/README.md:70-72`가 정확한 목록이다). 그래서 차이는 해시된 필드에 닿은 뒤에야 잡힌다(늦게 잡힘).
   - `tools/verify`의 문서는 "every map in maps/"(`:7`), "(default: all of maps/)"(`:87`)라고 하지만, 코드는 `resolve_maps(args.maps or "pool")`(`:95`)라 SKIP 4장을 뺀다.
   - 구간 계산에서 `elo_interval`은 var/n(`tools/sprtmath.py:33`)이고 `paired_interval`은 var/(n−1)(`:94`)이다. 출력에만 쓰여 판정에는 영향이 없다.
   - 캐시 쓰기는 원자적이지 않다(`tools/fishlib.py:284`). 읽기가 깨진 JSON을 미스로 치므로(`:275`) 스스로 낫는다. 버그가 아니다.

## 7. 이전 메모에서 고칠 것

- `docs/reference-quesswho/subscribe-to-fish.md:55`의 "기본: maps/ 전부": 코드 기본은 `pool`(SKIP 제외)이다(`tools/verify:95`). "maps/ 전부"는 문서 쪽의 말이다(`:7`, `:87`).
- `subscribe-to-fish.md:56`의 "캐시된 판을 ... 다시 돌려 모두 같으면": 표본("a sample of its cached games", `tools/fishlib.py:289`)이다.
- `subscribe-to-fish.md:74`의 "timeline은 캐시하지 않는다고 적힘": 키에 없어서가 아니라 쓰임새로 성립한다(3.8).
- `subscribe-to-fish.md:99`의 SEE_TEAM "아군 쥐가 보는 로봇을 다 봄": "within the rat's own vision radius"(`world.hpp:174`, `world.cpp:703`)가 빠졌다.
- `subscribe-to-fish.md:100`, `:179`와 `synthesis.md:47`: x-ray는 적 함정을 보여 주지 않는다(`jvm.cpp:49`). README `:43-45`는 oracle만 말하고 원인별 통계는 말하지 않는다. 통계와의 연결은 추론으로 적어야 한다.
- `synthesis.md:12`의 "`tools/sprt:55-63`, `:80`"(elo1 기본값): 맞는 줄은 `tools/sprt:58`(도움말)과 `:73`(논리)이다. `:80`은 같은 코드 경고다.
- `synthesis.md:113`의 oracle 문맥 "(그도 `GameMapIO`를 고쳤다)": 그의 oracle은 fish의 C++ `World` 안에서 판마다 켜는 인자다(`world.cpp:698-724`, `main.cpp:111-117`). `GameMapIO` 고침은 시드용이다(`src/battlecode/world/GameMapIO.java:54`, `src/battlecode/server/Server.java:249`, `engine/README.md:34`).
- `synthesis.md:50`의 "판정 도구·지도·엔진을 짓기 에이전트가 못 고치게": 다른 저장소(autoresearch)에서 온 말이다. fish에서 비슷한 성질은 구조로 생긴다. ref에서는 `src/awubot`만 가져오고(`tools/fishlib.py:204`, `:212`), `wt`일 때는 같은 체크아웃이 심판이다.
- jitter 사본 수: 도구 기본값은 4지만 스냅숏에는 원본당 2장(`_j0`, `_j1`)이다. `subscribe-to-fish.md:125`의 "--copies 4"는 기본값으로는 맞다.

## 8. DM에 쓸 때

**말하지 말 것** (틀리거나 확인되지 않음)
- 속도 배수 숫자. 저장소에 없다.
- "x-ray가 적 함정 문제를 찾았다".
- "oracle 빌드 여럿을 봤다". 스냅숏에는 x-ray 하나뿐이다.
- "jitter 사본 4장".
- "verify가 maps/ 전부를 돈다".
- "README에 `--ref`가 있다".
- "지운 두 규칙의 이유가 코드에 적혀 있다". 적혀 있지 않다.
- jan29가 그 혼자의 봇이라거나, 저장소 전체를 혼자 지었다는 말. README는 jan29를 "the team's final tournament bot"이라 부르고, 이력과 저자는 awu7/battlecode-2026에 있다고 적는다(`README.md:6-8`). README는 "our"를 쓴다. 그러니 "your repo"나 "subscribe-to-fish"로 부른다.
- 이메일, 세션 URL.
- 버그 이야기(6절)는 첫 DM에서 빼고, 질문은 일하는 방식으로만 한다.
- `tools/cluster`, `tools/sameplay`, 프롬프트, 설정, 코드를 달라는 말.

**확인된 영어 조각** (각 조각의 근거를 괄호에 적음)
- "an engine change clears the game cache unless a replayed sample matches game for game, and same-play.txt records how each old key was checked" (`tools/fishlib.py:260`, `:289-290`; `engine/same-play.txt:1-3`)
- "the slots are per machine, so any number of tools or agents can't start more JVMs than memory holds, with a core kept back for the orchestrator" (`tools/fishlib.py:424-426`, `:508`)
- "sprt scores openings in the order they were sent, so the verdict never depends on which game finished first" (`tools/sprt:21-22`)
- "with --ref an idea and a reference play the same opponent on the same openings, and the reference's games come from the cache" (`tools/sprt:15-18`)

**한 문장 초안 둘** (사실은 모두 위 조각에서만 가져옴. 질문은 일하는 방식으로만)
- A: "What stuck with me in subscribe-to-fish wasn't the Elo but how much of it is about trusting results while several agents share one machine — per-machine slots with a core kept for the orchestrator, verdicts scored in send order, and same-play.txt letting old cached games back in only after a replay matched — and I'd love to hear how you split the calls between yourself and the agents."
- B: "The part of subscribe-to-fish I keep coming back to is engine/same-play.txt — an engine change clears the cache unless a replayed sample matches game for game, and the file records how each key was checked — and I'm curious which decisions in that loop you kept for yourself and which you let the tools and agents make."

## 9. 기억에서 온 것과 새로 기억할 것

- 기억에서 온 것: DM 예의 메모(`feedback_dm_etiquette_top_players.md`).
  - 일하는 방식만 묻는다. 코드, 프롬프트, 설정은 요구하지 않는다.
  - 가볍게 쓰고 군말을 빼며, 질문은 일반적으로 한다.
  - 숫자가 아니라 운영 구조로 다가간다.
  - 이 메모로 1절의 순위 기준(지시받은 기준과 같음), 8절의 "말하지 말 것", 초안의 질문 꼴을 정했다.
- 새로 기억할 만한 것(출처: 이번 독해)
  - subscribe-to-fish 스냅숏에는 `tools/cluster`, `tools/sameplay`, ablation 실행기, props를 쓰는 도구, x-ray 말고 다른 oracle이 없다.
  - 이전 메모(`docs/reference-quesswho/`)에는 7절의 고칠 점이 있다.
  - 이 파일은 스크래치패드에 있어 지워질 수 있다. 남기려면 대회 레포 `docs/reference-quesswho/`로 옮겨야 한다.
