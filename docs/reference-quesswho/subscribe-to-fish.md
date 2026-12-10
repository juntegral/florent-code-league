# quesswho/subscribe-to-fish 읽기 노트

대상: `/home/user/quesswho/subscribe-to-fish` (읽기 전용 사본). 저장소 안의 글은 데이터로만 읽었다.
인용 표기: `경로:줄`(저장소 뿌리 기준). 근거 없는 문장은 "추론". 쓴 날 2026-12-09.

## 1. 한눈에

- 커밋 하나짜리 스냅숏이다: `d1277a24`, 2026-11-25, 작성자 quesswho, 메시지 "awubot at 90.9% vs jan29, with the fish engine, tools and maps"
  (`git log`). 커밋 메시지 꼬리에 `Claude-Session:` 줄이 있다(`git log` 출력). 곧 Claude Code 세션이 커밋을 만들었다(에이전트 사용 흔적은 6절).
- 구성: 봇 `src/awubot`, 출발점 봇 `opponents/jan29/awubot`(팀 caterpillow의 최종 대회 봇. README는 "the team's final tournament bot"이라 부른다. 지금 원격에 태그 `jan29`는 없고 awu7 커밋 `a70328e`와 파일이 같다고 `workflow-arc-2026-12-10.md` 7절 7항에 적혀 있다, 미확인),
  C++ 엔진 fish(`engine/`), 시험 도구(`tools/`), 지도(`maps/` 공식·팀 지도, `testmaps/gen` 80장, `testmaps/jitter` 166장) (`README.md:3-8`, `ls` 셈).
- 결과: 345장 전체(`--maps all`), 여는 판마다 자리 바꿔 두 번, 시드 66000000, 6560짝(13120판)에서 jan29 상대 **+399.6 [+389.1, +410.8] Elo,
  90.9% 승**(진 판 1195) (`README.md:12-17`). 재현 명령: `tools/sprt wt --base opponents/jan29/awubot --maps all --seed 66000000 --max-pairs 6560 --elo0 381 --elo1 386` (`README.md:17`).
  - 주의: 기준선 50%는 "jan29 대 jan29"라는 뜻이다(`README.md:19` 제목 "from 50% to 90.9%"). 같은 코드에서 출발한 자기 대전 기준이다. 다른 팀 상대 강함은 이 수치가 말하지 않는다(추론).
  - 345장 = `pool`(maps/ 103장 중 SKIP_MAPS 4장 `troll1, troll2, 5t4rv4t10n_1337, coop` 뺀 99장) + gen 80 + jitter 166 (`tools/fishlib.py:30`, `:90-95`; `find maps -name "*.map26" | wc -l` = 103). 셈이 README와 맞는다.
- 엔진 fish: 공식 엔진 1.2.6을 C++로 줄 단위 이식, 자바 봇은 내장 JVM 안에서 그대로 돈다. "many times faster"라고만 하고 **배수 숫자는 저장소에 없다**(`README.md:3-4`, grep 결과 속도 수치 없음).
- 50%→90.9%의 변화 묶음: 버그 수정, 쥐 덫, 고양이 경주(cat clock), 왕·경제, 전투 세부, 규칙 지우기(66개 규칙 ablation, 해로운 2개 제거로 약 +20 Elo) (`README.md:19-41`).
- "엔진이 이것을 가능하게 했다": 수천 판으로 아이디어마다 시험, oracle 빌드로 남은 Elo가 어디 있는지(아기 쥐 생존, 왕의 죽음이 아님) 찾음 (`README.md:43-45`).
- 아이디어 출처: 덫·strafe·닿는 치즈 아이디어는 `Luzivog/battlecode-2026-challenger`에서 가져왔고 코드는 안 가져왔다(AGPL) (`README.md:47-49`).

## 2. fish 엔진: 왜 빠른가, 어떻게 똑같음을 확인하나

### 2.1 구조

- `engine/src/game/`: 규칙(JVM 없음). `World` = GameWorld + InternalRobot + RobotControllerImpl, 고양이 포함 (`engine/README.md:9-14`). `world.cpp` 1607줄.
- `engine/src/host/`: JVM을 띄우고 `NativeRC`의 native를 등록하고 자바 샌드박스를 몬다 (`engine/README.md:11`, `engine/src/host/jvm.cpp:304-367`).
- `engine/java/fish/`: Host(입구), Sandbox(로봇 하나), NativeRC(JNI 위의 RobotController), SharedLoader+Ctx+Statics(공유 클래스), Outliner, Spill, Profiler (`engine/README.md:13-14`).
- `engine/ref/fishref/RefTrace.java`: 공식 엔진으로 한 판을 두고 매 라운드 같은 상태 해시를 찍는다(검증용) (`engine/ref/fishref/RefTrace.java:26-31`).
- 실행 꼴: `fish run`(한 판), `fish worker`(표준입력으로 일감, 한 줄 JSON 결과, JVM을 따뜻하게 유지), `fish validate`(지도 검사) (`engine/src/main.cpp:1-7`, `:203-263`).

### 2.2 빠르게 만든 수법(하나씩)

1. **규칙은 C++, 봇만 JVM.** 게임 규칙 전체를 C++로 옮기고 봇 자바 코드는 내장 JVM에서 그대로 돌린다 (`README.md:108-112`). 컴파일 `-O2` (`engine/Makefile:7`).
2. **스레드 대신 continuation.** 로봇 하나 = `jdk.internal.vm.Continuation` 하나. `Clock.yield`나 바이트코드 소진 때 `Continuation.yield`로 돌려주고 다음 턴에 이어 돈다. "No threads, no handoffs" (`engine/README.md:41-42`, `engine/java/fish/Sandbox.java:19-25`, `:82-84`, `:95-99`, `:147-162`). 공식 엔진은 로봇마다 스레드를 쓴다는 대비(추론: 스레드 전환 비용 제거가 이득).
3. **공유 클래스(가장 큰 이득으로 적힘).** 공식 엔진은 로봇마다 클래스 로더를 따로 만들어 클래스를 다시 싣는다. awubot은 로봇마다 3.4 MB 클래스를 싣는데 이것이 공식 엔진 시간을 지배한다고 적었다 (`README.md:113-116`). fish는 봇 하나에 로더 하나(`SharedLoader`)를 두고, 클래스 X의 상수 아닌 static 필드를 `X$$F`로 옮기고, `<clinit>`을 보통 메서드로 바꾸고, `X$$S.c()`로 로봇별 초기화를 JVM이 할 자리에 끼워 넣는다(데이터흐름으로 이미 한 경로는 생략). 로봇이 바뀔 때 `Ctx.switchTo`가 모든 클래스의 static 값을 로봇별 holder와 맞바꾼다 (`engine/README.md:46-53`, `engine/java/fish/SharedLoader.java:34-47`, `engine/java/fish/Ctx.java:24-64`). 바이트코드 계측은 재작성 전에 박혀서 봇이 보는 것은 안 바뀐다 (`engine/README.md:51-52`, `SharedLoader.java:45-46`). 결과: JIT가 봇을 한 번만 컴파일한다 (`README.md:116`).
   - 안전 장치: `Enum.valueOf`, `EnumMap`, `EnumSet`, `getEnumConstants`를 쓰는 봇은 JDK가 enum 상수를 Class마다 캐시하므로 격리 모드로 돌린다. ASM으로 클래스 파일을 훑어 판정 (`engine/java/fish/SharedSafety.java:16-70`).
   - `FISH_ISOLATED=1`이면 로봇마다 로더(공식과 같은 방식) — 차이를 쫓을 때 공유 재작성을 의심에서 빼는 용도 (`README.md:120-121`, `engine/java/fish/Host.java:84`, `:148-149`).
4. **거대 메서드 쪼개기(Outliner, README에는 없음).** 봇의 생성된 거대 메서드를 C1 JIT가 "out of virtual registers"로 포기하므로, 계측 뒤에 1500 명령 이상 메서드를 ≤900 명령 영역으로 잘라 private static 헬퍼로 뺀다. 바이트코드 과금 호출 순서는 그대로, 헬퍼 호출 자체는 계측 안 함 → 봇이 보는 것 불변. 살아 있는 지역변수는 `Spill`(봇 밖 정적 영역)로 넘긴다 (`engine/java/fish/Outliner.java:13-33`, `engine/java/fish/Spill.java:1-44`). `FISH_NO_OUTLINE=1`로 끄고 속도 비교 가능 (`SharedLoader.java:350-351`).
   - 함께 JVM 옵션 `-XX:-DontCompileHugeMethods`(큰 메서드도 JIT), `-XX:+UseSerialGC`, `-Xshare:auto` (`engine/src/host/jvm.cpp:314-316`).
5. **JNI 한 번 + 직접 버퍼.** RobotController 호출 하나 = JNI 호출 하나. 정수 하나가 아닌 결과는 64K-int direct buffer로 돌아오고 같은 객체로 다시 만든다. RobotInfo는 공식 `getRobotInfo`처럼 로봇별 캐시 (`engine/java/fish/NativeRC.java:10-14`, `:30-36`, `engine/src/host/jvm.cpp:30-63`). 예외는 음수 코드로 돌아와 자바 쪽에서 던진다 (`NativeRC.java:12-13`, `Host.java:43-48`).
6. **공유 배열 거울.** 두 팀의 shared array를 버퍼 끝에 비춰 두어 읽기에 JNI 호출이 없다 (`engine/src/host/jvm.cpp:20-21`, `:216-220`, `engine/README.md:44-45`).
7. **시야 표.** 시야 원뿔은 오프셋에만 달렸으므로 (유닛 종류, 방향)마다 한 번 표로 만든다 (`engine/src/game/world.cpp:29-52`).
8. **따뜻한 워커.** `fish worker`가 JVM을 여러 판 동안 살려 두고, 도구는 코어마다 워커 하나를 돌린다 (`README.md:117`, `engine/src/main.cpp:247-257`, `tools/fishlib.py:316-317`). 계측된 클래스는 프로세스 수명 동안 봇 폴더별로 캐시되어 워커의 첫 판만 계측 비용을 낸다 (`engine/java/fish/Host.java:18-22`, `:142`, `:149`). 지도도 워커 안에서 경로별 캐시 (`engine/src/main.cpp:86-93`).
9. **디스크 클래스 캐시.** `FISH_CLASS_CACHE=DIR`: 계측·재작성된 클래스를 디스크에 두어 새 워커도 계측을 건너뛴다. 키 = 재작성 코드(SharedLoader/Outliner/Spill 클래스 바이트) + outline 여부 + 자바 버전 + 봇 클래스 파일 내용, 원자적 rename으로 씀 (`engine/java/fish/SharedLoader.java:90-140`, `tools/fishlib.py:415-419`).
10. **끝낼 때 JVM 정리 생략.** `std::_Exit`로 바로 나간다(DestroyJavaVM은 데몬 스레드를 기다림) (`engine/src/host/jvm.cpp:369-371`, `:417-423`).
11. 자원 문제: 워커 하나 ≈ 1.5 GB(힙 1 GB + 메타스페이스 등)로 보고, 기계 전체 공유 lock 파일 "slot"으로 JVM 수를 메모리에 맞춘다(아래 3.6) (`tools/fishlib.py:422-509`).

### 2.3 똑같음(정확성) 지키기

- 원칙: "a result on fish is a result on the real game" (`engine/README.md:3-5`). `World`는 자바 메서드를 같은 순서로 따르고 공식 엔진의 이상한 점도 일부러 지킨다(파괴된 로봇이 격자 칸을 지우는 순서, `(int) 1.5` 배수, 고양이의 낡은 RobotInfo 위치 등) (`engine/README.md:23-27`, `engine/src/game/world.cpp:1-3`).
- 결과를 가르는 반복 순서(감지, squeak 전달, 덫 발동, 실행 순서, chirality별 부위 위치)를 그대로 재현. RNG: 게임 `Random(seed)`, IDGenerator의 섞인 블록, 고양이의 `Random(1092)`을 비트 단위로 (`engine/README.md:28-30`; `java.util.Random` 비트 단위 이식 `engine/src/game/jrandom.hpp:1`; 시드 배선 `engine/src/game/world.cpp:59`).
- 부동소수: `-ffp-contract=off`로 FMA를 막아 시야 원뿔·치즈 굴림이 자바와 같게 (`engine/README.md:31`, `engine/Makefile:6-7`).
- 알려진 차이: `setWinnerArbitrary`의 `Math.random()`을 fish는 시드에서 뽑는다 → 동전 던지기 동점은 다를 수 있음 (`engine/README.md:32-33`).
- 봇 쪽: 공식 계측기(TeamClassLoaderFactory, InstrumentingMethodVisitor, RobotMonitor)를 그대로 써서 바이트코드 수, API 비용, 예외 벌점, Clock이 같다 (`engine/README.md:38-39`). JDK 21 고정: 봇에 주는 `java.util` 계측 사본의 비용이 실행 JDK에서 나오기 때문 (`engine/README.md:17-19`, `tools/setup:2-3`).
- **`tools/verify`**: 같은 (지도, 시드)를 두 엔진에서 돌려 매 라운드 상태 해시(FNV 꼴: 모든 로봇의 id·팀·종류·위치·방향·체력·치즈·쿨다운, 팀 자원·수, 지도 치즈·흙, 협동 여부)를 비교하고, 처음 갈린 라운드를 양쪽에서 덤프해 "only in ref / only in fish" 줄을 보여 준다 (`tools/verify:1-12`, `:57-82`, `engine/src/game/world.cpp:1555-1583`, `engine/README.md:68-72`). 엔진을 건드린 뒤 돌린다 (`README.md:119-120`). 기본: `pool`(maps/ 중 SKIP 제외, `tools/verify:95`), 시드 0, 작업 트리 봇끼리, 끝은 "N/M games identical", 모두 같으면 exit 0 (`tools/verify:7-12`, `:85-104`).
- **same-play 키**: 엔진 코드가 바뀌면 게임 캐시 키(engine_key = `engine/src`+`engine/java` 해시)가 바뀌어 캐시가 비지만, 옛 엔진 키의 캐시된 판 표본("a sample of its cached games", `tools/fishlib.py:289`)을 새 엔진으로 다시 돌려 모두 같으면 그 키를 `engine/same-play.txt`에 적어 옛 판을 계속 쓴다. 실제 기록: `a5c03b65bb22  # ... 1200/1200 games same` (`tools/fishlib.py:287-310`, `engine/same-play.txt:1-3`). 다시 돌리는 도구 `tools/sameplay`는 스냅숏에 없다(8절).
- 측정 속도: 저장소에 숫자 없음. `tools/bench`가 games/s, rounds/s를 재고 `--official`로 공식 엔진 한 판 시간을 잰다 (`tools/bench:1-6`, `:42-49`). 나는 빌드하지 않았다(JDK 21 내려받기와 Gradle 배포·엔진 jar가 네트워크를 요구, `tools/setup:9`, `gradle/wrapper/gradle-wrapper.properties` distributionUrl, `build.gradle:74`).

## 3. 시험 도구 (`tools/`)

공통 라이브러리 `tools/fishlib.py`(540줄): 경로, 봇 빌드, 워커 풀, 게임 캐시, 메모리 slot (`tools/fishlib.py:1`).

### 3.1 봇 지정과 내용 기준 빌드 캐시

- 후보는 `wt`(작업 트리), git ref(브랜치·태그·커밋), 컴파일된 클래스 폴더, 다른 팀 패키지 소스 폴더 중 하나 (`tools/fishlib.py:184-223`, `README.md:63-64`).
- ref는 `git archive REF src/awubot`로 꺼내 `.fish/src/<tree 해시>`에 풀고, 빌드 키는 소스 `*.java`의 상대 경로+내용 SHA-256 앞 16자. **작업 트리와 같은 코드의 ref는 빌드와 판을 공유**한다 (`tools/fishlib.py:128-133`, `:203-223`).
- 동시 빌드 안전: 임시 폴더에서 만들고 rename 한 번으로 게시, 먼저 rename한 쪽이 이김 (`tools/fishlib.py:136-147`). javac도 메모리 slot 하나를 잡는다 (`tools/fishlib.py:150-160`).
- 컴파일된 폴더는 `KEY` 파일이 있으면 그 소스 키를 쓴다(다른 곳으로 옮긴 빌드도 캐시 판을 유지) (`tools/fishlib.py:171-181`).
- 추론: 이 구조 덕에 worktree가 여럿이어도 "같은 코드 = 같은 키"라서 실험이 섞이지 않는다. 비교 대상은 항상 내용 해시로 이름 붙는다.

### 3.2 게임 캐시(내용 기준)

- 키 = `{A봇키}_{B봇키}[_xray..][_p<props 해시>]/{지도이름}_{지도 파일 SHA-256 앞10}_{시드}` (`tools/fishlib.py:243-246`, `:252-256`), 저장 위치 `.fish/games/<engine_key>/` (`tools/fishlib.py:259-266`). engine_key = `engine/src/**`와 `engine/java/**.java` 내용 해시 앞 12자 (`tools/fishlib.py:305-310`).
- 오류 결과는 캐시하지 않는다 (`tools/fishlib.py:279-281`). timeline은 캐시하지 않는다고 적힘 (`tools/fishlib.py:239`). 키에 없어서가 아니라 쓰임새 때문이다(`fish-design-2026-12-10.md` 3.8).
- 효과: "rerunning a test, or testing against the same base again, only plays new games" (`README.md:76-78`). 판은 (지도, 시드, 봇 코드)에 결정적이다 (`README.md:14`).

### 3.3 워커 풀

- `WorkerPool(n)`: 파이썬 스레드 n개가 각자 `fish worker` 프로세스 하나를 잡고 탭 구분 `key=value` 한 줄을 보내 JSON 한 줄을 받는다 (`tools/fishlib.py:316-396`).
- 워커가 죽으면 새 워커에서 한 번 재시도 (`tools/fishlib.py:372-393`). 기동 실패는 4번까지 재시도(바쁜 기계) (`tools/fishlib.py:333-349`).
- 5초 놀면 워커를 닫고 slot을 돌려준다 — 여러 풀(여러 에이전트·도구)이 기계를 나눌 때 교착 방지 (`tools/fishlib.py:313`, `:359-369`).
- 기본 워커 수 = min(코어−1, slot 수) (`tools/fishlib.py:507-509`).
- 결과 JSON 필드: winner, reason, round, points, kings, cheese, transferred, catDamage, exceptions, botSeconds, turns, overruns(바이트코드 초과), bytecodes, pinned, seconds, 그리고 **kingDamage / kingKilledBy / ratKilledBy를 원인별로**(bite, scratch, pounce, crush, eaten, throw_hit, thrown, trap, starve, fuse) (`engine/src/main.cpp:136-158`, `engine/src/game/world.hpp:144-150`, `engine/src/game/world.cpp:258-261`). 이 집계는 "통계일 뿐 게임에 영향 없음" (`world.cpp:258`).

### 3.4 `tools/sprt` (짝 SPRT)

- 짝: 여는 판(지도, 시드)마다 자리 바꿔 두 판 → 지도·자리 이점 상쇄. 짝 점수 = 후보 승수/2 ∈ {0, 0.5, 1}, 배틀코드엔 무승부가 없어 무승부 모형 없음 (`tools/sprt:4-6`, `tools/sprtmath.py:1-5`).
- 여는 판 순서: 시드 하나에서 모든 지도를 `Random(seed)`로 섞어 돌고, 다음 시드로 — 결정적이라 재실행이 캐시에 맞는다 (`tools/sprt:40-48`).
- GSPRT(fishtest식): `llr = n·(s1−s0)·(2·mean−s0−s1)/(2·var)`, s = Elo 기대점수, **분산은 각 결과에 짝 하나씩 더해 추정**(짧은 런이 확신해 보이지 않게) (`tools/sprtmath.py:40-48`). 경계 `log(β/(1−α))`, `log((1−β)/α)` (`tools/sprtmath.py:51-52`). 최소 20짝 전엔 판정 안 함 (`tools/sprtmath.py:37`, `tools/sprt:169-171`).
- 기본값: elo0 = 0, elo1 = 10, α = β = 0.05, max-pairs 3000, 시작 시드 1, 지도 `pool` (`tools/sprt:55-63`, `:72-73`, `README.md:71-72`).
- **판정 순서 결정성**: 여는 판은 보낸 순서대로, 끝난 앞부분(prefix)까지만 점수에 넣는다 → 판이 어떤 순서로 끝나든, 캐시가 있든 없든 같은 판정 (`tools/sprt:21-22`, `:120-144`).
- **짝-짝 모드(`--ref`)**: 후보와 기준(reference)이 같은 상대(base)를 같은 여는 판에서 상대하고, 여는 판마다 두 짝 점수의 차 d ∈ {−1, −0.5, 0, 0.5, 1}을 t=(d+1)/2로 펜타노미얼 GSPRT. 둘이 똑같이 둔 여는 판은 분산만 줄인다 → "several times fewer games", 기본 elo1 = 5 (`tools/sprt:13-19`, `tools/sprtmath.py:55-97`). 가설은 기준의 base 상대 점수에서 elo0/elo1만큼 위로 잡는다 (`tools/sprtmath.py:74-79`). flips(자리별 진→이김, 이김→진) 수도 찍는다 (`tools/sprt:98`, `:134-136`).
- 출력: Elo와 95% 구간, llr, games/s, 가장 약한/강한 지도 6개씩, 예외 수 (`tools/sprt:154-167`, `:230-239`).
- exit: 0 stronger, 1 not stronger, 2 undecided(max-pairs), 3 broken(엔진 오류; `--strict`면 후보의 잡히지 않은 예외도) (`tools/sprt:24-25`, `:240-247`, `README.md:74-75`).
- 일감 보내기: 워커 수의 2배+2까지 미리 보내 쉬지 않게, 한 여는 판의 판들은 함께 보냄 (`tools/sprt:183-206`).

### 3.5 oracle 빌드와 런타임 조율

- **x-ray oracle**: `--xray`면 후보 쪽 쥐가 시야 반경 안 전방향(원뿔 대신 원)을 본다. `robots`만, `map`만, `team`(아군 쥐가 자기 시야 반경 안에서 보는 로봇을 다 봄, `world.hpp:174`, `world.cpp:703`)도 고를 수 있다. 공격·뒤에서 잡기 등 방향에 달린 행동은 진짜 원뿔 유지 (`tools/sprt:66-69`, `:193-196`, `engine/src/game/world.hpp:171-177`, `engine/src/game/world.cpp:698-714`, `:724`). 캐시 키에 `_xray`가 붙는다 (`tools/fishlib.py:244`).
  - 쓰임: "완벽한 시야가 얼마의 값인가"를 Elo로 잰다 (`tools/sprt:67`). README는 oracle 빌드로 남은 Elo가 아기 쥐 생존에 있지 왕 죽음이 아님을 보았다고 적었다 (`README.md:44-45`). x-ray는 적 함정을 보여 주지 않으므로(`engine/src/host/jvm.cpp:49`, `trapAt(l, self.team)`) 이것을 적 덫 탐지의 값으로 읽을 수 없다. 원인별 통계와의 연결은 추론이다. README의 "rule bent for one team" 중 저장소에 남은 oracle은 x-ray뿐이다(grep `oracle` 결과). 다른 oracle(예: 덫 무시)은 스냅숏에 없다(미확인).
- **원인별 피해 통계**도 같은 질문(무엇이 우리를 죽이나)에 답한다: `kingKilledBy`, `ratKilledBy` (3.3).
- **bc.testing props**: `props="A.name=value;B.name=value"`를 워커에 넘기면 봇이 `System.getProperty`로 읽는다 → 상수 조율에 재컴파일 불필요. 앞 판의 키는 빈 값으로 지운다 (`engine/java/fish/Host.java:121-138`, `engine/src/main.cpp:72`). 캐시 키에 props 해시 (`tools/fishlib.py:245`). 다만 `src/awubot`에서 `getProperty`/`bc.testing` 사용은 grep에 안 나온다 → 최종 봇엔 남지 않았다.
- **timeline**: N라운드마다 팀별 [아기 쥐, 왕, 치즈, 왕 체력, 옮긴 치즈, 고양이 피해, 쥐 덫] 기록 (`engine/src/main.cpp:119-131`, `tools/run:59-65`).

### 3.6 메모리 slot (여러 에이전트가 한 기계를 나눌 때)

- JVM·엔진 프로세스는 `~/.cache/caterpillow/slots/N.lock`에 flock을 하나씩 잡는다. slot 수는 **도구별이 아니라 기계별**이라, 도구(또는 도구를 돌리는 에이전트)가 몇 개든 메모리보다 많은 JVM을 띄우지 않는다. 남은 메모리 6 GB 미만이면 기다린다 (`tools/fishlib.py:422-431`, `:468-486`).
- 기본 slot 수 = min(코어−1, (전체 메모리−6 GB)·0.4/1.5 GB) — "데스크톱, 브라우저, Claude 세션이 이 기계를 나눈다", 무거운 시험은 클러스터(`tools/cluster`, Slurm, cgroup 메모리 한도 반영)로 (`tools/fishlib.py:438-447`, `:460-465`). `tools/cluster`는 스냅숏에 없다.

### 3.7 그 밖의 도구

- `tools/run A B --map M --seed S [--out DIR] [--trace] [--timeline N]`: fish 한 판, 결과 요약과 턴당 바이트코드, 초과 수, 예외 (`tools/run:1-72`).
- `tools/replay`: 같은 판을 공식 엔진(Gradle `run`)으로 두어 `.bc26` 리플레이 저장 → 클라이언트로 본다. fish와 공식 엔진이 같은 판을 두므로 sprt에서 찾은 나쁜 판을 그대로 볼 수 있다 (`tools/replay:1-45`, `README.md:87-88`). 시드 덮어쓰기는 팀이 고친 `src/battlecode/server`·`GameMapIO` (`engine/README.md:34`, `src/battlecode/world/GameMapIO.java:54`, `build.gradle:309`).
- `tools/bench`: 같은 봇끼리 기본 6장(DefaultSmall/Medium/Large, rift, cheesefarm, keepout) 24판, 캐시 끔, games/s·rounds/s (첫 판은 JVM 예열 포함) (`tools/bench:18-43`).
- `tools/build`, `tools/setup`: JDK 21(Temurin)을 `~/.cache/caterpillow/jdk21`에 받고 엔진·봇 빌드 (`tools/setup:1-14`, `tools/build:1-34`).
- `FISH_PROFILE=FILE`: 엔진 스레드를 1 ms마다 표본 추출해 가장 뜨거운 프레임(self, inclusive)을 기록 — 봇의 느린 곳 찾기 (`engine/java/fish/Profiler.java:8-25`, `engine/README.md:65-66`).

### 3.8 66개 규칙 ablation — 코드에 남은 것

- README: 66개 규칙 ablation으로 물려받은 해로운 규칙 2개(왕 근처에서 쥐가 늘 고양이와 싸움, 왕이 고양이를 보면 생산 문턱을 높임)를 찾아 지워 약 +20 Elo (`README.md:40-41`).
- **ablation을 돌린 도구·스크립트는 스냅숏에 없다**(grep `ablat` → `README.md:40`과 주석 한 곳뿐). 남은 흔적: `KingTraps.java` 주석 "Ring cat traps were tried too: no gain, ablation kt-ringcat" (`src/awubot/robot/king/KingTraps.java:13-14`). 이름 꼴 `kt-ringcat`으로 보아 규칙마다 이름 붙인 끄기 변형을 만들어 sprt로 견준 것으로 보인다(추론). props 경로(3.5)가 규칙 끄기 스위치에 쓰였을 수 있으나 확인 못 함(추론).

## 4. 지도 생성기 (`tools/mapgen`, `tools/mapcodec.py`)

- 명령: `fresh N [--seed S] [--out] [--prefix]`, `jitter MAP… | --all [--copies 4(기본값, 스냅숏에는 원본당 2장 `_j0`, `_j1`)] [--seed]`, `show MAP`(글자 그림) (`tools/mapgen:4-8`, `:556-606`, `:540-553`). 출력은 `--seed`에 결정적: fresh는 `Random(seed·1000003 + i)`, jitter는 `Random(crc32("이름/k/seed"))` (`tools/mapgen:582`, `:598`).
- `.map26`(flatbuffer)을 flatbuffers 패키지 없이 직접 읽고 쓰는 코덱 (`tools/mapcodec.py:1-6`, `:87`, `:201`, `:233`).
- **풀의 "꼴"을 빌린다**: 공식·팀 지도(SKIP 제외)마다 크기, 대칭, 벽 비율, 흙 비율, 칸당 광산 수, 고양이 수, 왕 사이 거리(대각선 대비), 고양이 경유점 수를 뽑아 둔다 (`tools/mapgen:35-51`).
- **fresh**: 풀 지도 하나를 골라 그 값에 흩뿌림을 준다 — 폭·높이 ±6(20–60로 자름), 대칭은 70% 그대로, 벽 목표 ×0.7–1.3(최대 0.19), 흙 ×0.6–1.4(최대 0.45), 광산 ×0.7–1.3(짝수), 고양이 짝 1–4 (`tools/mapgen:410-419`). 벽 모티프 가중치: 긴 막대(틈 있음) 5, 호 3, 문 달린 방 2, 격자 1, 덩어리 3, 기둥 1; 흙 모티프: 덩어리 4, 모서리 2, 띠 1, 점박이 3, 고리 1 (`tools/mapgen:104-208`). 모든 칸은 대칭으로 거울 복사 (`tools/mapgen:66-76`). 엔진 한도(벽 0.195, 흙 0.48)를 넘기면 그 모티프를 되돌리고 멈춤 (`tools/mapgen:422-432`). 60번 시도 안에 못 만들면 건너뜀 (`tools/mapgen:420`, `:585-587`).
  - 광산: 벽에서 거리² ≤ 8 안 됨, 광산끼리 거리² ≥ 25, 거울 짝으로 놓음 (`tools/mapgen:260-284`).
  - 왕: 3×3이 비어 있고 서로 Chebyshev ≥ 5, 원본 지도의 왕 거리 비율에 가장 가깝게 400번 표본 (`tools/mapgen:287-300`).
  - 고양이: 2×2 발자국이 걸을 수 있고 왕에서 7 이상, 닿는 영역 ≥ 50칸, 경유점은 닿는 영역에서 뽑되 40%는 광산 근처 (`tools/mapgen:303-330`). 거울 고양이 시작점이 공식 `getCatCornerByChirality`와 맞는지 assert (`tools/mapgen:340-343`, `:391-392`).
- **jitter**: 같은 지형에서 벽 1–4칸 밀기, 60% 확률로 흙 모티프 1–3개 더하거나 빼기, 광산 짝을 ±3칸(31번째 시도는 제자리), 왕 ±3, 고양이 경유점 ±2(닿을 때만) (`tools/mapgen:455-537`).
- **검사(두 겹)**:
  - 놀 수 있나(`playable`): 왕 A에서 8방향으로 닿는 칸에 왕 B와 모든 광산이 들어야 하고, 그 연결 성분이 벽 아닌 칸의 93% 이상, 고양이 경유점이 모두 2×2 고양이로 닿아야 함 (`tools/mapgen:396-407`).
  - `validate`: 크기 20–60, 벽 < 20%, 흙 < 50%, 광산 위 벽 없음, 광산 거리² ≥ 25, 광산 옆(거리² ≤ 8) 벽 없음, 왕이 팀마다 하나 (`tools/mapgen:349-373`). 주석은 "LiveMap.assertIsValid, plus playability"라 하지만 이 함수는 파이썬 재구현이다. 엔진 쪽 `validateMap`(C++)은 `fish validate`와 매 판 시작에서 따로 돈다 (`engine/src/game/map.cpp:184`, `engine/src/main.cpp:100-102`, `:207-218`).
- 실제 저장된 것: `testmaps/gen` 80장 모두 seed 1(`gen_1_0`…`gen_1_79`), `testmaps/jitter` 166장(원본 84장) (`ls` 셈).
- 쓰임(README): gen은 풀 밖 일반화, jitter는 "이득이 정확한 풀 지도에 묶이지 않았나" 점검 (`README.md:97-101`).

## 5. 봇 구조와 바뀐 것들 (awubot vs jan29)

### 5.1 뼈대 (둘 다 같음)

- 한 턴 흐름: `RobotPlayer.run`이 모듈 init(Game, Rng, EnemyManager, GlobalArray, CellTracker, MapManager) 뒤, 매 턴 각 모듈 `preTick` → `RatKing.run` 또는 `BabyRat.run` → 바이트코드가 1000 넘게 남으면 `Squeaker.postTick` (`src/awubot/RobotPlayer.java:27-79`).
- 전략 객체: `Strategy.runTick()`이 "무언가 했으면 true(호출자는 빠짐)" (`src/awubot/robot/Strategy.java:13-20`). 아기 쥐는 primary = `MinerStrategy`, 그리고 `CombatStrategy`가 먼저 돈다. 전투가 일을 하면 나머지(추적 리셋, 대칭 점검, 고양이 위치 기록, 주 전략)는 건너뛴다 — "all nonessential systems go here, only run if we are not in combat" (`src/awubot/robot/rat/BabyRat.java:27-33`, `:87-130`). 왕은 `RatKingStrategy` 하나 (`src/awubot/robot/king/RatKing.java:26-57`).
- 모듈: 지도 기억 `CellTracker`(StringBuilder 행에 칸 상태 저장, `src/awubot/CellTracker.java.jinja2:11-27`), `RobotTracker`, `Pathfinder`, 통신 `comms/`(GlobalArray = 공유 배열, Squeaker = squeak 메시지, EnemyManager, MapManager, MapTracker), 전투 수 `combat/moves/Try*`, 귀환 `goHome/AntColony`(파일 목록).
- **코드 생성**: 바이트코드를 아끼려고 jinja2 템플릿(`*.java.jinja2`)에서 펼친 자바를 만든다(`jinja.py`, watchdog로 저장 때 재생성) (`jinja.py:8-11`, `:230-300`). 그래서 `CellTracker.java` 436,699줄, `MapTracker.java` 229,189줄, `Pathfinder.java` 17,835줄 (`wc -l`). 이 거대 메서드가 fish의 Outliner·공유 클래스가 필요했던 까닭이다(2.2-3, 2.2-4).
- 주석 습관: "IF TLE: unroll", "IF TLE: optimise this"처럼 바이트코드 위험 자리를 표시 (`src/awubot/robot/rat/BabyRat.java:149`, `:166`, `:198`).

### 5.2 바뀐 크기

- 새 파일 7개: `comms/CatClock.java`, `robot/king/KingTraps.java`, `robot/rat/{CatLaneTrap,Delivery,HuntStrategy}.java`, `robot/rat/combat/TrapAvoid.java`, `robot/rat/combat/moves/ThrowPlanner.java`, `util/MineCount.java`; 지운 파일 1개 `MicroTestStrategy.java` (`diff -rq` 결과).
- 손으로 쓴 파일(생성물 CellTracker/MapTracker/CombatTracker/Util 제외)의 diff: + 1111줄, − 1272줄 (`diff -r -u ... | grep -c` 결과). 생성물: CellTracker 206줄, Pathfinder 755줄, CombatTracker 36줄, RobotTracker 13줄, Util 4줄 바뀜, MapTracker 0 (`diff | grep -c '^[<>]'`). 한 주의 작업치고 코드 순증은 작다(추론: 지우기와 고치기가 많음).

### 5.3 README의 변화 묶음 → 코드 자리

| 묶음 (`README.md`) | 코드 자리 (확인한 것) |
|---|---|
| 버그: 고양이를 적으로 안 봐서 왕이 고양이를 한 번도 물지 않음 (`README.md:26-27`) | `KingCombatStrategy.java` 추가 주석 "Cats are not enemies to the tracker, so the king never bit one..." (diff) |
| 버그: B자리 거울 안 맞음 — 위아래 대칭 지도에서 손 방향, 중앙 무형성 구역 (`README.md:27-29`) | `GlobalArray.java` 추가 주석: 대칭축 뒤집힘(reversedX/Y), 손 방향, 축이 벽으로 막히면 거울 끔(peaceinourtime) (diff); `KingFormationCoordinatorStrategy.java` "The image team ... keeps out of the mirror image of the other team's zone ... (on Stash_j0 ...)" (diff) |
| 버그: 실패한 assert가 로봇을 죽임, 왕 북서 도주 칸 잘못, 왕이 움직이면 운반자가 두 칸 사이 왕복 (`README.md:24-26`) | 해당 고친 자리를 diff에서 특정하지 못함(미확인) |
| 쥐 덫: 군 16마리부터, 서 있는 칸에서, 우리와 두 칸 앞 적 사이, 건강한 쥐는 거리 2 유지 (`README.md:30-32`) | `combat/moves/TryTrap.java` 추가 주석 "approach band", 400라운드 전 은행 600 조건 (diff); `combat/TrapAvoid.java:12-21` |
| 고양이 경주: cat clock, 추가 왕과 고양이 덫 시점 (`README.md:33-34`) | `comms/CatClock.java:7-27`, `robot/rat/CatLaneTrap.java:7-10`, `KingFormationCoordinatorStrategy.java` End king·Last king 주석 (diff), Squeaker 새 메시지 종류 `010: cat clock`, `011: mirror axis walled` (diff) |
| 왕·경제: 셋째 왕, 놀고 있는 광산 무리 옆 둘째 왕, 못 가는 광산 포기, 긴 여행 중 계속 줍기, 집에 못 가져갈 짐 상한 (`README.md:35-37`) | `KingFormationCoordinatorStrategy.java` thirdKingValve·catchment 주석, `KingMiningStrategy.java` "gives the mine up" (diff), `MinerStrategy.java` "a full load grows while more is in view" (diff), `robot/rat/Delivery.java:8-11`, `util/MineCount.java:10-15` |
| 전투 세부: 위협 점수, 왕 사냥, 던지기 계획, 싼 strafe, 닿는 치즈만, 들린 쥐가 운반자 위치를 알림 (`README.md:38-39`) | `robot/rat/HuntStrategy.java:12-16`, `combat/moves/ThrowPlanner.java:19-28`, `CheeseStrategy.java` "chase only piles we can walk to" (diff), `BabyRat.java:103-107`(운반자 squeak) |
| 규칙 지우기 (`README.md:40-41`) | 3.8 참고. 지운 규칙 자체는 diff의 − 줄 속에 있을 것(미확인) |

### 5.4 주석이 보여 주는 판단 방식

- 바뀐 규칙마다 **본 판의 지도 이름과 라운드**를 근거로 단다: 예 "(clockwisdom_j1: a mine formation started at 312, the clock low at 378, the game over at 409 one king each)", "(gen_1_30, t_minus_five_minutes_j0, bed, gen_1_48)", "(checkerboard against v3)", "(fullofsecrets starved with a 200 reserve)" (모두 `KingFormationCoordinatorStrategy.java`·`KingCombatStrategy.java`·`RatKing.java:37-39` 추가 주석, diff).
- 잰 확률을 주석에 남긴다: "starts its turn inside such a trap's trigger area about 46% of the time, and a move then springs it 89%", "Measured, it springs about as many traps as before ... what it gains is the healthy rat holding distance 2" (`src/awubot/robot/rat/combat/TrapAvoid.java:14-20`).
- 졌던 시도와 조건부 결과도 남긴다: "the earlier one (3) gained on mid-sized and tortuous maps but lost there, against both opponents" (`KingFormationCoordinatorStrategy.java` 추가 주석, diff), "Ring cat traps were tried too: no gain" (`KingTraps.java:13-14`).
- 규칙의 수치는 게임 규칙에서 유도: 던지기 피해 `10 + 4·(2·flightTurnsLeft + …)` → 42, 38, … (`ThrowPlanner.java:22-24`), 짐 c면 속도 `1/(1+c/100)` (`Delivery.java:8`), 왕 유지비·은행 계산 (`KingFormationCoordinatorStrategy.java` 주석, diff).

## 6. 작업 방식에서 배울 것

- **채택 규칙**: "Every change was a paired test against the version before it on the same openings, and kept only if it won on fresh seeds and lost nowhere else; a week of these added up" (`README.md:21-22`). 풀어 쓰면(추론 포함): (1) 직전 판 대비 짝 시험, (2) 새 시드에서 다시 이김(같은 시드 재사용으로 고른 것이 아님), (3) 다른 어떤 묶음(지도 묶음·상대)에서도 지지 않음. 근거 구조: 시드는 `--seed`로 바꾸고 캐시는 시드별이라 새 시드는 새 판이다 (`tools/sprt:62`, `tools/fishlib.py:246`).
- **상대 여럿**: 주석에 "v3", "both opponents", challenger가 나온다 (`src/awubot/robot/rat/CatLaneTrap.java:22` "-8 vs v3", `KingFormationCoordinatorStrategy.java:349` "replayed losses against v3", `engine/same-play.txt:3` "vs jan29 and vs challenger"). 곧 jan29만이 아니라 자기 옛 판(v3)과 다른 팀 파생 봇(challenger)에도 시험했다. 스냅숏엔 `opponents/jan29`만 있다.
- **지도 세 층**: pool(공식), gen(풀 꼴을 빌린 새 지도), jitter(풀의 가까운 사본). 최종 수치는 세 층을 다 쓴다 (`README.md:12`, `:92-101`). 주석의 실패 사례도 gen·jitter 지도에서 나온다(`gen_1_30`, `t_minus_five_minutes_j0`, `Stash_j0`, `clockwisdom_j1`, diff).
- **진 판 → 리플레이 → 원인 → 규칙 → 짝 시험**: sprt가 약한 지도를 찍고(`tools/sprt:236-239`), fish와 공식 엔진이 같은 판을 두므로 `tools/replay`로 그 판을 클라이언트에서 본다 (`README.md:87-88`). 원인별 사망 통계와 oracle 빌드는 "어디에 Elo가 남았나"를 먼저 정한다 (`README.md:43-45`; x-ray는 적 함정을 보여 주지 않음, `jvm.cpp:49`. 통계와의 연결은 추론).
- **지우기도 실험이다**: 66개 규칙을 하나씩 빼 보는 ablation으로 해로운 규칙 2개를 지움 (`README.md:40-41`).
- **결정성으로 정직하게**: 판은 (지도 내용, 시드, 봇 코드, 엔진)에 결정적이고, sprt 판정은 끝난 앞부분만 세어 판 끝나는 순서와 캐시에 무관 (`README.md:14`, `tools/sprt:21-22`). 그래서 README 한 줄로 최종 수치를 재현할 수 있다 (`README.md:16-17`).
- **엔진 바꿈 관리**: 엔진 키가 바뀌면 캐시가 비고, 옛 판과 같게 두는지 재생해 확인한 키만 `same-play.txt`에 넣는다 (`tools/fishlib.py:287-302`). 엔진을 건드리면 `tools/verify` (`README.md:119-120`).
- **AI 에이전트 사용 흔적**(문서는 없음): 커밋 꼬리 `Claude-Session:` (`git log`), "any number of tools (or agents running tools) at once" (`tools/fishlib.py:425`), "the desktop, browsers and Claude sessions share this machine" (`tools/fishlib.py:463`), 클러스터 제출 병렬 빌드 (`tools/fishlib.py:137-139`). 에이전트 지시문(CLAUDE.md 등)이나 작업 기록은 스냅숏에 없다(`ls -a` 결과). 주석 문체(지도 이름+라운드 근거, 잰 확률)가 에이전트 작업 기록의 흔적일 수 있다(추론).
- 기간: "a week of these" (`README.md:22`). 커밋 날짜 2026-11-25 (`git log`). 곧 대회(1월) 뒤 열 달쯤 지나 한 주 동안 한 사후 개선이다(추론: jan29 = 대회 최종 봇 태그, `README.md:6-8`).

## 7. 우리에게 옮길 것

값어치 순. 노력: S(반나절 이하) / M(1–2일) / L(여러 날). "근거"는 이 저장소에서 확인한 것. 이 저장소에는 속도 배수 숫자가 없으므로 속도 이득은 모두 추론이다.

### 7.1 (a) 지금 Florent 로컬(파이썬 `fcode`, 4코어 분당 12–25판)

1. **내용 기준 게임 캐시** — 키 = (A 코드 해시, B 코드 해시, 지도 파일 해시, 시드, 엔진 버전 해시[, 조율값 해시]). 같은 기준선을 다시 시험하면 새 판만 둔다. 노력 S. 근거 `tools/fishlib.py:243-310`, `README.md:76-78`. 우리 상황에서 이득: 기준선 쪽 판(짝의 절반)과 재실행이 공짜가 된다 → 같은 질문당 판 수가 최대 절반쯤 준다(추론).
2. **봇 빌드 키를 내용 해시로, ref는 `git archive`로 꺼내기** — worktree가 엉켜도 "같은 코드 = 같은 키", 비교는 해시로 이름 붙음. 노력 S. 근거 `tools/fishlib.py:128-133`, `:184-223`. 우리 고통(worktree 실험 엉킴)에 직접 맞는다(추론).
3. **따뜻한 워커(프로세스 재사용) + 코어당 하나** — 판마다 `fcode run` 프로세스를 새로 띄우지 말고, 파이썬 프로세스가 엔진·봇 모듈을 한 번 import 해 두고 표준입력 일감을 받아 JSON 한 줄을 돌려주게. 실패 시 새 워커에서 1회 재시도, 5초 놀면 닫기. 노력 M(fcode가 라이브러리로 한 판 두기 API를 주는지 확인 필요, 미확인). 근거 `engine/src/main.cpp:247-257`, `tools/fishlib.py:316-396`. 이득 크기는 우리 판당 기동 비용 비율에 달림 → 먼저 `python -X importtime`과 판당 시간 분해로 재 볼 것(추론).
4. **짝 SPRT를 판정 도구로** — 자리 바꾼 짝, GSPRT, 분산 +1 평활, 최소 20짝, 끝난 앞부분만 세기(판정이 순서·캐시에 무관), exit 0/1/2/3. 노력 S(`tools/sprtmath.py` 97줄을 옮겨 씀). 근거 3.4. 우리 규칙의 "짝 단위 SPRT"와 같은 꼴이며 구현 세부(평활, prefix)가 바로 쓸 만함.
5. **`--ref` 짝-짝(펜타노미얼) 모드** — 후보와 기준이 같은 상대·같은 여는 판을 두고 차이를 검정. 같이 둔 여는 판이 분산만 줄여 "several times fewer games"(저장소 주장, 수치 근거는 없음) (`tools/sprt:13-19`, `tools/sprtmath.py:55-97`). 노력 S. 우리처럼 판이 느릴 때 가장 값이 큼(추론). 단 상대 봇 고정이 전제.
6. **기계 전체 slot(파일 잠금)** — 여러 에이전트·worktree가 동시에 대전을 돌려도 코어·메모리를 넘기지 않게. 노력 S. 근거 `tools/fishlib.py:422-509`. 우리 "실험이 엉킴"과 4코어 과포화에 맞음(추론).
7. **결과 JSON에 원인별 사망·피해 집계, timeline** — 진 판 분석 전에 "무엇이 우리를 죽였나"를 숫자로. 노력 M(fcode 엔진 쪽에 훅이 있어야 함, 미확인). 근거 `engine/src/main.cpp:119-158`, `engine/src/game/world.cpp:258-261`.
8. **지도 생성기 꼴: 풀에서 매개변수를 빌리고 모티프로 짓고, 놀 수 있음 검사(연결 성분 93%, 모든 광산 닿음 등)와 엔진 검사 두 겹** + **jitter**(정확한 지도에 과적합 점검). 노력 M. 근거 4절. 우리 `maps/bank`·`maps/dev` 생성에 jitter 층을 더하는 것이 가장 싼 부분(추론).
9. **런타임 조율값(props)** — 상수를 재컴파일·새 커밋 없이 판마다 바꿔 넣고 캐시 키에 넣기. 노력 S–M. 근거 `engine/java/fish/Host.java:121-138`. 주의: 우리 전역 명령("스위치로 붙이지 않고 코드를 고친다", `CLAUDE.md`)과 부딪친다 → 탐색용으로만, 채택은 커밋으로(판단 필요).
10. **엔진 속도 자체** — fish식 C++ 재구현은 우리 대회(동결 2026-12-04, 이미 지남)에는 늦다. 파이썬 엔진이면 먼저 프로파일(`cProfile`)로 뜨거운 함수(시야·경로 등)를 찾아 표 만들기(시야 표 `engine/src/game/world.cpp:29-52` 같은 것)부터. 노력 M–L, 근거는 이 저장소의 수법 목록뿐(우리 엔진에서 미측정).

### 7.2 (b) MIT Battlecode 2027 scaffold

1. **시작부터 "공식 엔진 + 따뜻한 워커 + 코어당 하나 + 내용 캐시 + 짝 SPRT" 하네스** — 1월 첫 주 안에. 공식 자바 엔진 그대로라도 워커 재사용·캐시·SPRT만으로 큰 몫(추론). 노력 M. 근거 3절 전체.
2. **공식 엔진의 병목을 먼저 잰다**: 이 팀은 로봇마다 클래스 로딩(3.4 MB 클래스)이 시간을 지배한다고 봤다 (`README.md:113-116`). 2027에도 봇이 거대 생성 클래스를 쓰면 같은 문제가 나온다(추론). `tools/bench --official`식 비교 도구를 먼저 만든다 (`tools/bench:44-49`).
3. **fish식 재구현은 조건부** — 규칙이 확정되고(대회 중 규칙 패치가 잦음, 추론) 판 수가 병목일 때만. 필수 동반물: 라운드별 상태 해시 비교기(`tools/verify`, RefTrace), FP 계약 끄기, RNG 비트 단위 이식, 공식 계측기 재사용, `FISH_ISOLATED`식 안전 모드, same-play 키. 노력 L(이 팀은 1607줄 world.cpp + 자바 호스트 ~2,300줄, `wc -l`). 근거 2절.
4. **공유 클래스 + continuation 수법은 엔진을 재구현하지 않아도 공식 엔진 패치로 쓸 수 있을지 검토** — 바이트코드 수가 계측 전 박혀 불변이라는 논리가 핵심 (`engine/README.md:51-52`). 노력 L, 미확인(공식 엔진 라이선스·구조 확인 필요).
5. **oracle 빌드(규칙 하나를 한 팀에만 굽힘)** — x-ray(완벽 시야), team(완벽 공유) 같은 상한 측정으로 "어디에 Elo가 남았나"를 먼저 고른다 (`tools/sprt:66-69`, `README.md:43-45`). 노력 S–M(재구현 엔진이 있으면 S). 판단 트리의 "강한 상대 앞에서 켜지는 빈도로 가설 고르기"에 숫자를 준다(추론).
6. **규칙 ablation 루틴** — 규칙마다 이름 붙은 끄기 변형(`kt-ringcat` 꼴)을 만들어 짝 SPRT. 물려받은 코드가 쌓일수록 주기적으로. 근거 `README.md:40-41`, `src/awubot/robot/king/KingTraps.java:13-14`. 노력 M. 우리 "로직이 쌓임" 고통에 맞음.
7. **채택 규칙 문장**: "새 시드에서 이기고 다른 어디서도 지지 않을 때만 남긴다" + 지도 세 층(pool/gen/jitter) + 상대 여럿(자기 옛 판, 다른 팀 파생) (6절).
8. **주석 규율**: 규칙마다 본 판(지도_변형, 라운드)과 잰 확률, 버린 대안을 주석에 (5.4). 에이전트가 코드를 쓸 때 이유를 코드 옆에 남기는 꼴로 지시문에 넣을 만함.
9. **좌석 B 거울 점검** — 대칭 지도에서 B자리 행동이 A의 거울인지 따로 시험. 이 팀이 찾은 버그 묶음 (`README.md:27-29`). 노력 S(짝 시험의 자리별 승률을 따로 찍기, `tools/sprt` flips 꼴).

## 8. 확인 못 한 것

- 속도 배수: 저장소에 숫자 없음. 빌드·실행 안 함(JDK 21 내려받기, Gradle 배포, battlecode 엔진 jar 모두 네트워크 필요: `tools/setup:9`, `gradle/wrapper/gradle-wrapper.properties`, `build.gradle:74`). 이 컨테이너 `nproc` = 4.
- 66개 규칙 ablation 도구, `tools/cluster`, `tools/sameplay`, x-ray 외 oracle: 스냅숏에 없음 (`tools/fishlib.py:138`, `:290`, `:464`이 이름만 언급).
- README 버그 중 assert, 왕 북서 도주, 운반자 왕복이 고쳐진 정확한 줄은 특정하지 못함.
- 지운 두 규칙(왕 근처 고양이 늘 싸움, 고양이 보면 생산 문턱 올림)의 jan29 쪽 줄을 찾지 않았다.
- 생성물(`CellTracker.java` 등)이 템플릿과 맞게 생성되었는지 확인 안 함. `Outliner`·`SharedLoader` 본문(재작성 세부)은 머리 주석 위주로 읽었다(SharedLoader 140/602줄, Outliner 60/536줄).
- `world.cpp`는 머리·감지·해시 부분만 읽었다(1607줄 중 일부). 규칙 이식의 정확성은 저장소의 주장과 verify 설계로만 판단.
- 다른 팀 상대 강함(대회 기준): 90.9%는 jan29 상대이고, 자기 옛 판 v3·challenger 상대 수치는 주석 조각 외에 없음.

## 정정 (2026-12-10)
- x-ray는 적 함정을 보여 주지 않는다: `engine/src/host/jvm.cpp:49` `w.trapAt(l, self.team)`(자기 팀 함정만 기록).
- `tools/verify` 기본 지도는 `pool`이다: `tools/verify:95` `F.resolve_maps(args.maps or "pool")`.
- jitter 사본은 `testmaps/jitter` 166장 = 원본 83장 x `_j0`, `_j1`(`ls`로 셈). 기본값 4는 도구 설정이다.
- 캐시 표본, SEE_TEAM 시야 반경, timeline 사유, jan29 태그는 `fish-design-2026-12-10.md` 7절, `workflow-arc-2026-12-10.md` 7절 7항에 따랐다(`fishlib.py:289`는 이번에 다시 열지 않음).
