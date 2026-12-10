# quesswho/BattleCode2026 개발 시간표 — "작은 팀이 어떻게 빨리 많이 적용했나"

작성 2026-12-09. 대상: `/home/user/quesswho/BattleCode2026`(읽기 전용 클론, 164커밋, 2025-12-08 → 2026-02-08). 레포 안의 글은 데이터로만 읽었다.
앞 노트 `other-game-repos.md` 1절(구조, 시험 도구, 바이트코드 일반)은 되풀이하지 않고, 여기서는 **시간 순서와 속도**를 본다.
근거 표기: 커밋 해시, `경로:줄`(HEAD 기준, 다른 커밋이면 `해시:경로`), "명령" = 아래 명령 출력. 근거 없는 판단은 **추론**.

쓴 명령(모두 `git -C /home/user/quesswho/BattleCode2026` 아래):
- 전 커밋: `git log --reverse --format='%h %ad %an %s' --date=iso --stat`
- 소스만의 diff 크기: `git show --shortstat --format= <h> -- templates generator tester Makefile clone.sh TODO.md postmortems` (생성된 `java/src/*` 는 빼고 셈. 커밋 크기 표기 "+추가 −삭제"는 이 값)
- 스냅숏 폴더 생김: `git show --name-status --diff-filter=A <h> -- java/src` 의 셋째 경로 성분
- 시간대: 모든 커밋이 `+0100`(명령: `git log --format=%ad --date=iso | awk '{print $3}' | uniq -c` → 164개 모두 +0100). 아래 시각은 모두 CET.
- 커밋 본문: 164개 모두 비어 있음(명령: `git log --format='%h|%b' | awk -F'|' '$2!=""'` 출력 없음). 승률·판단은 **제목 한 줄**에만 있다.

## 1. 대회 이정표 (커밋으로 읽은 것)

| 이정표 | 근거 커밋 | 날짜(CET) | 확실성 |
|---|---|---|---|
| 준비 시작(게임 공개 전) | `5aea443` "Added some framework" | 2025-12-08 18:08 | 사실 |
| 게임 공개 → 저장소에 BC2026 들임 | `de3194e` "Added BC2026"(examplefuncsplayer 지우고 `templates/Baby.java.j2` 생성) | 2026-01-06 03:09 | 공개 시각은 **추론**(이 커밋 직전) |
| 첫 순위 제출 | `cdbf9c9` "firstSubmit" | 01-11 09:23 | 사실 |
| Sprint 1 | `cf6832f`가 `sprint1` 스냅숏 폴더를 만듦 | 01-13 21:21 | 대회 날짜는 **추론**(01-11 제출 ~ 01-13 사이) |
| Sprint 2 제출 | `2f34486` "Submitted sprint2 bot" | 01-19 03:06 | 사실 |
| Sprint 2 경기 뒤 고침 | `8a11de2` "fixing some stuff I saw on sprint2 matches" | 01-20 04:41 | 사실 → 경기는 01-19 03:06 ~ 01-20 04:41 사이(**추론**) |
| Quals 최종 제출 | `bac1d3b` "Final submit for quals :pray:" (+`fb2027f` "Quick fix before submit" 7분 뒤) | 01-24 02:20 | 사실 |
| 결선 진출 확인 | `2ae8549` "We got into finals, now lets rewrite vision" | 01-25 03:49 | 사실 |
| 결선 제출 마감 | 마지막 작업 커밋 `7d13d81` 01-29 16:14 뒤 9일 공백. 다른 팀 caterpillow의 "final tournament bot"이 태그 `jan29` (`subscribe-to-fish/README.md:6-7`) | ≈ 01-29 | **추론**(두 신호가 같은 날을 가리킴) |
| 정리 | `f72d798` "forgot to commit"(bot1–bot11 폴더 삭제, −706,708줄), `df7e6e1` 머지 | 02-07 ~ 02-08 | 사실 |

`java/engine_version.txt`를 건드린 커밋은 21개(12월 준비 2개 포함). 2026-01-06 이후 19개 가운데 시즌 중 판 올림은 17번(독립 검토 정정: 첫 가져오기 `de3194e`와 시즌 뒤 `f72d798` 제외)(`java/engine_version.txt`: 1.0.2 `de3194e` → 1.2.6 `f72d798`; 명령 `git log -- java/engine_version.txt`). 규칙·균형 변경을 자주 따라갔다(`Makefile:79-80` `update` 목표). 예: `9b8fdc0` "Balance changes"가 1.1.5로 올림.

## 2. 커밋별 시간표

구분 코드: **F** 기능·거시 전략, **M** 마이크로(전투), **B** 버그 고침, **P** 바이트코드·성능, **T** 도구·빌드, **S** 스냅숏 폴더 생김, **R** 순위 제출, **W** 제목에 승률, **D** 문서·TODO, **V** 엔진 판만, **X** 머지·정리·빈 커밋.
크기 = 소스(템플릿·생성기·시험기·Makefile·TODO) diff. "—"는 소스 변경 없음(생성된 자바나 바이너리만).

### 2.0 준비기 (2025-12-08 → 2026-01-05, 게임 공개 전, 지난해 BC2025 API로 짬)

| 시각 | 커밋 | 구분 | 크기 | 내용 |
|---|---|---|---|---|
| 12-08 18:08 | `5aea443` | T D | +64 | Om Nom(BC2025)의 Makefile·clone.sh·jinja.py 가져옴, 포스트모템 PDF 2개, `postmortems/notes.txt` |
| 12-10 09:59 | `28c0a54` | D | +7 −1 | 준비 노트 |
| 12-11 14:58 | `2596cc7` | T | +393 | 시험기(local+Modal) 일체, `tester/maps.txt` 4장, BC2025 `Soldier`/`Tower` 템플릿 |
| 12-11 17:59 | `307b203` | T | +45 −42 | Makefile 정리 |
| 12-12 11:31 | `b3f42f2` | T F | +597 −70 | 시야 칸 펼치기 코드 생성(`generator/`, `VisionManager.java.j2`) |
| 12-18 12:38–13:08 | `de0e244` `bc01c08` `38cc03f` `de1713f` `eb0ba77` | X | +79 | 빌드, 빠진 파일, README |
| 12-19 03:21 | `a5fadbb` | F | +518 −21 | 경로찾기·탐색·Debug·난수표 템플릿 |
| 12-20 02:08 | `bffb80b` | P | +58 −43 | 지역 비트맵, 경로 ~100 바이트코드 |
| 12-25 15:45 | `c321cd9` | D | — | README(팀원용) |
| 01-04 07:50 | `6ad1fdf` | F | +148 −4 | 통신 비트 포장(절반) |
| 01-04 23:54 | `e5aba5b` | F | +79 −28 | 통신 |
| 01-06 01:43 | `debcfa7` | F D | +18 −11 | 공유 배열 원소별 비트 폭 가변, `TODO.md` 첫 거시 아이디어 |

준비기 소스 합 약 2.2천 줄(명령: 소스 diff 합, 10커밋). 게임 공개 시점의 소스 목록(`debcfa7`): `generator/jinja.py` 316줄, `templates/Pathing.java.j2` 309, `Explore` 72, `VisionManager` 67, `Comms` 67, `Debug` 53, `FastMath` 39, `tester/local_tester.py` 193, `modal_tester.py` 161(명령: `git ls-tree` + `wc -l`). 곧 **게임과 무관한 부품(생성기·시험기·경로·탐색·통신 포장·디버그)을 공개 전에 다 갖춰 두었다.**

### 2.1 공개 → 첫 제출 (01-06 → 01-11 09:23, 5.3일, 41커밋)

| 시각 | 커밋 | 구분 | 크기 | 내용 |
|---|---|---|---|---|
| 01-06 03:09 | `de3194e` | F V | +68 −51 | BC2026 들임, `Baby` 템플릿 |
| 01-06 06:55 | `2764cc2` | F | +185 −86 | "Something works now" — 들인 지 **3시간 46분** 만에 동작 |
| 01-06 08:54 | `0b9ba5a` | F | +115 −43 | 경로 파일을 King/Baby 공용으로(템플릿 하나 → 두 클래스) |
| 01-06 16:06 | `9bc24d4` | V | +1 −1 | 엔진 1.0.3 |
| 01-06 20:06 | `74acc29` | F | +219 −127 | 재정리, 경로 WIP |
| 01-06 23:56 | `ff83d8e` | F | +127 −55 | 전역 시야 동작 |
| 01-07 03:53 | `845818e` | F | +176 −30 | 경로("Super buggy… much better") |
| 01-07 07:49 | `1bc3674` | F | +137 −158 | 기본 거시 |
| 01-08 00:43 | `269c528` | F | +425 −107 | BFS 동작, `CatManager` |
| 01-08 00:56 | `5693e38` | B | +2 −3 | 경로 버그 |
| 01-08 04:37 | `5761db9` | B | +132 −118 | 경로 고침, 상대로 `lectureplayer` 폴더 추가 |
| 01-08 06:13 | `518b296` | B | +61 −26 | 시야 버그 |
| 01-08 06:45 | `fb40ee0` | F | +13 −7 | 경로 |
| 01-08 17:44 | `c9790c5` | D | — | 팀원 Olle Lapidus의 치즈 조사 노트북(유일한 팀원 커밋) |
| 01-08 19:16 | `be473a5` | F | +39 −13 | 경로 |
| 01-08 19:44 | `bf7b3c9` | T | — | 자작 지도 2장(`coop`, `path`) |
| 01-09 02:05 | `ccc5f12` | M | +299 −41 | `BabyMicro` 시작 |
| 01-09 02:48 | `2e8b263` | B | +7 −11 | 시야 오버플로 버그 |
| 01-09 06:13 | `cbe3ed6` | B | +62 −37 | 시야 큰 버그 |
| 01-09 07:51 | `fcfeeb5` | F | +69 −52 | 거시 다시 씀, `Constants` 생김 |
| 01-09 09:00 | `342d57b` | M | +83 −50 | 왕 마이크로 |
| 01-09 09:20 | `c7a8b9c` | F | +15 −6 | "Alzheimer's king" |
| 01-09 20:44 | `f0e77b1` | F | +39 −2 | 치즈 흐름을 경제에 반영, `Globals` |
| 01-10 00:25 | `11c26a8` | B | +216 −17 | 경로·목표 진동 |
| 01-10 05:22 | `62f9808` | F | +218 −13 | 적 왕 추적 `EnemyTracker` |
| 01-10 05:35 | `cc0b927` | F | +16 −10 | EnemySet("haven't tested it yet") |
| 01-10 06:15 | `269afbf` | F | +31 | `CheeseMineTracker` |
| 01-10 07:09 | `54c729b` | F S | +10 −2 | 아군 아기쥐 수 셈, **첫 스냅숏 `bot1`** |
| 01-10 08:18 | `19d36a8` | M | +53 | ratnap 마이크로 |
| 01-10 21:14 | `7115bf8` | F W | +171 −18 | **"91% winrate against previous"**: 스폰 직후 적 왕 위치 예측(대칭 + "Enemy king ID is always one val away"), 던지기, `SymmetryManager` |
| 01-11 01:51 | `a4e094a` | F | +165 −62 | 덫 감지, 덫 마이크로 |
| 01-11 02:39 | `8f5b27e` | F | +13 −15 | "Testing rush strat" |
| 01-11 02:47 | `f43acb0` | P | −4 | 200 바이트코드 |
| 01-11 03:07 | `6cd9692` | B | +7 −7 | 흙 인접 계산 |
| 01-11 06:09 | `2a03625` | M S | +250 −62 | "MOAR MICRO", `KingMicro`, 변형 폴더 `rushbot` |
| 01-11 09:23 | `cdbf9c9` | R | +109 −48 | **firstSubmit** (엔진 1.0.8) |

### 2.2 첫 제출 → Sprint 2 제출 (01-11 → 01-19 03:06, 7.7일)

| 시각 | 커밋 | 구분 | 크기 | 내용 |
|---|---|---|---|---|
| 01-11 19:20 | `4e7ef6a` | M B S | +88 −33 | 마이크로, 고양이 공격 고침, `bot2` |
| 01-11 20:39 | `104caa0` | P B S | +119 −21 | 최적화, `bot3` |
| 01-11 21:51 | `3192aa4` | F | +60 −14 | 치즈 줍기 효율, **antirush**, 회전 |
| 01-11 23:33 | `1590a09` | M | +64 −60 | **"State machine micro"**(notes.txt:8-9의 chenyx 아이디어) |
| 01-12 18:40 | `74ab8be` | M | +284 −131 | "Better micro. Now we need to optimize" |
| 01-12 18:48 | `fe7140c` | P | +3 −3 | 인라인으로 500 바이트코드 |
| 01-12 22:18 | `8da4db1` | M F | +91 −7 | 마이크로 최적화, **고양이 미끼(bait cat)** |
| 01-12 22:21 | `e9be0b4` | P | +1 −1 | updateVision 100 바이트코드 |
| 01-13 21:21 | `cf6832f` | F S | +207 −74 | "Some stuff", `sprint1` 폴더 |
| 01-14 21:24 | `8bc7b9a` | F S | +115 −19 | **squeak 통신 템플릿**(스키마 → 코드), `bot4` |
| 01-15 02:47 | `8e315aa` | F | +224 −83 | **왕 여러 마리**(`{% for id in range(MAX_RAT_KING) %}`로 왕별 변수 펼침), 러시 방어 목표 |
| 01-15 03:07 | `c2c873f` | F | +2 −2 | "Better econ I think" |
| 01-15 05:13 | `6a9f16b` | F | +84 −49 | 왕·쥐덫 |
| 01-15 15:48 | `9b8fdc0` | F S | +25 −76 | "Balance changes"(엔진 1.1.5), `bot5` |
| 01-15 19:43 | `346d5ab` | B | +16 −10 | 손질 |
| 01-16 06:27 | `49d5633` | F B | +149 −104 | 아기쥐 다시 씀 |
| 01-16 09:23 | `3a4cbca` | B S | +50 −26 | 버그, 변형 폴더 `traps`, `sprint1` 폴더 지움 |
| 01-16 09:32–09:46 | `88da288` `7921f47` `ae3ed06` `24ae1df` | B T | +6 −13 | 버그 셋, "Updated baseline"(덫 호출 주석 처리) |
| 01-16 10:34 | `d13c939` | F | +24 −31 | 덫 호출 주석에 **"These traps give about 65% winrate"**(`d13c939:templates/Baby.java.j2`) |
| 01-16 17:00 | `1f20c9a` | M S | +79 −34 | "different micro", `bot6` |
| 01-17 00:44 | `69bb357` | B S | +24 −12 | BFS 거리 정의 오류 발견, 변형 폴더 `backwardBFS` |
| 01-17 01:03–01:32 | `6fdea6a` `38872d1` | B | +7 −7 | 왕 경로 |
| 01-17 06:02 | `512d555` | F | +94 −57 | 던지기 개선 |
| 01-17 06:14 | `4f4311f` | S D | +3 −2 | "clone and update TODO", `bot7` |
| 01-17 22:23 | `68b5fe3` | M | +80 −29 | 마이크로 |
| 01-17 23:23 | `3e877a6` | F | +18 −20 | "Xsquare exploration suggestion"(탐색 방향 = 현재 바라보는 쪽) |
| 01-17 23:52 | `bc2be31` | W S | +8 −15 | **"77% winrate against bot7"**, 같은 커밋에서 `bot8` |
| 01-18 08:22 | `c500d35` | F B | +112 −41 | 왕 경로, 공격·파기 |
| 01-18 09:02 | `a0ed2a7` | P | +24 −12 | 최적화 |
| 01-18 21:30 | `cfe193c` | F | +158 −35 | 적 통신 |
| 01-18 22:01–22:47 | `cebc1c3` `cf2b8ee` `462b3f6` `b775ec0` | M B F | +42 −39 | 마이크로, 왕 막힘, 가까운 왕 스폰 때 안전하게 |
| 01-18 22:53 | `080e4bf` | S | — | 변형 폴더 `nocatbait` |
| 01-19 00:31–01:04 | `b626a21` `b18e69e` `11d2a11` `8f33983` | B M | +52 −30 | 추적기 버그, 충돌(crash) |
| 01-19 02:00 | `acd2569` | F | +30 −21 | "Let's try now": `BAIT_CAT = false` 상수 추가(미끼 끔), 덫 3개 상한 |
| 01-19 03:06 | `2f34486` | R S | +28 −20 | **Sprint 2 제출**, `sprint2` 폴더 |

### 2.3 Sprint 2 → Quals 제출 (01-19 → 01-24 02:20, 4.9일)

| 시각 | 커밋 | 구분 | 크기 | 내용 |
|---|---|---|---|---|
| 01-19 03:47 | `11ec36f` | X | +6 −6 | |
| 01-19 09:16 | `8064ea0` | T S | +11 −7 | **봇 시드**: `make SEED=n`(`Makefile:36`, `:49`)이 난수 색인에 섞임(`templates/FastMath.java.j2:14`). 변형 폴더 `traptest` |
| 01-19 22:31 | `c3cbc02` | W S | +176 −86 | **"73% winrate against bot8"**, `bot9` |
| 01-20 01:17 | `99a3e5f` | M S | +41 −40 | 마이크로 정리, `bot10` |
| 01-20 01:23 | `330c92d` | M | +17 −5 | 유령(안 보이는 적) 갱신 |
| 01-20 04:41 | `8a11de2` | M B | +37 −17 | **Sprint 2 경기에서 본 것 고침**, 파기 마이크로 |
| 01-20 04:42 | `bc8efcb` | R S | — | "First submission post sprint2", `bot11` |
| 01-20 04:51–05:35 | `5c26966` `71b03ed` | D B | +53 −19 | TODO, 버그 |
| 01-20 20:26 | `daef646` | F | +136 −35 | **"Cheese strat"**: 적 왕이 갇혔고 적 아기쥐가 안 보이면 파내 주지 않음, 덫 떨구기 |
| 01-20 20:40–22:20 | `c06520a` `072ee45` `89c0124` `4a352ce` | T B | +42 −19 | 시드가 바뀌면 다시 생성(`Makefile:26-28` 스탬프), ratnap 감지 |
| 01-21 02:33 | `d498085` | P | +51 −46 | "Performance" |
| 01-21 03:33–05:29 | `0b0ada1` `6433229` `c9cc634` | M P B | +51 −25 | |
| 01-21 11:56 | `19acfd3` | F W | +15 −10 | **"Don't place cat traps too early. 62% winrate"** |
| 01-21 12:14 | `a326b03` | F | +1 −1 | 적과 거리 1에 스폰 안 함 |
| 01-21 20:45 | `edbe747` | B | +7 −8 | 경로의 쓸데없는 strafe |
| 01-22 02:05 | `dae20dd` | F | +213 −91 | 스폰 개선(IvanGeffner BC25 방향 거리 계산 "Blantantly copied", `templates/King.java.j2:197`) |
| 01-22 02:52 | `bfef4c2` | R | +13 −7 | "New submit" |
| 01-22 03:27 | `d61d82f` | M | +6 −1 | |
| 01-22 05:55 | `5db3306` | F S | +79 −35 | "Trap bot, let's see if its okay", `bot12` |
| 01-22 08:29 | `ab94c76` | P F | +178 −133 | 최적화, 유령 보기 |
| 01-22 08:56 | `b75cf65` | F | +4 −7 | 아군이 안 보이면 scan 안 함 |
| 01-22 11:43 | `d4fd58b` | F T S | +125 −42 | 좋은 광산에 왕 짓기, **`tester/allmaps.txt` 50장**, `bot13` |
| 01-23 01:58 | `d913488` | F | +173 −105 | 경로 |
| 01-23 03:45 | `30d18c6` | F | +146 −3 | 덫 위치 엄격하게 |
| 01-23 05:15–05:34 | `a7b0ff7` `60378d0` | B | +30 −25 | 충돌들, "very big bug in BFS"(시야 밖 0 반환) |
| 01-23 09:47 | `3a36e00` | W | +23 −14 | **"running tests gives 52 and 58 winrate"** |
| 01-23 21:51 | `f2fb9bb` | F S | +25 −26 | 비상 스폰, `bot14` |
| 01-24 00:09 | `e48ed90` | B | +51 −29 | 시설 배치 |
| 01-24 02:20 | `bac1d3b` | R | +116 −106 | **Quals 최종 제출** |
| 01-24 02:27–02:55 | `fb2027f` `794c6cf` | B X | +8 −4 | 제출 직전 고침 |

### 2.4 결선 준비 (01-25 → 01-29, 이후 정리)

| 시각 | 커밋 | 구분 | 크기 | 내용 |
|---|---|---|---|---|
| 01-25 03:49 | `2ae8549` | D | +2 −5 | "We got into finals, now lets rewrite vision" |
| 01-25 13:34 | `69750c6` | V | — | 제목은 "~200 less bytecode"인데 실제 diff는 `engine_version.txt` 한 줄뿐(명령: `git show --stat 69750c6`) |
| 01-26 04:50 | `3438d6f` | M S | +154 −298 | 마이크로 바꿈, `bot15` |
| 01-26 14:30 | `954dfed` | M | +142 −82 | 왕·아기쥐 마이크로 |
| 01-26 15:42 | `c451ec3` | F S | +32 −4 | 지난 quals 제출본을 `quals` 폴더로 복원, 고양이 덫 |
| 01-27 07:11 | `0aaf19d` | W | +276 −223 | **"68% winrate against quals"** |
| 01-27 07:20 | `5efdefe` | S | +1 −1 | 9분 뒤 `bot16` |
| 01-27 09:24 | `b04bd95` | F | +32 −95 | 적 아기쥐 체력 통신 |
| 01-27 13:21 | `5505622` | M | +98 −68 | "New micro but broken" |
| 01-28 02:38 | `cab24f2` | M S | +59 −35 | 아군 정보를 마이크로에, `bot17`·`newmicro` |
| 01-28 02:46–03:23 | `3d845f6` `4f434dc` | M | +101 −77 | 마이크로 코드 생성 |
| 01-28 07:13 | `c7d7fea` | W | +84 −80 | **"Current wins 53% against bot17, wins 45% against bot16. Maybe time to start again at bot16. Could also be performance."** |
| 01-28 10:13 | `10806f8` | P | +44 −16 | ~1000 바이트코드(BFS에서 더 하고, 지도 기록은 턴 끝에 남을 때만) |
| 01-28 15:22 | `143777b` | F | +97 −53 | 고양이 대응("during flight to Porto") |
| 01-29 05:41 | `5415fdc` | F | +156 −184 | "at Ponta Delgado airport" |
| 01-29 09:05 | `a035be7` | P | +64 −103 | **"Faster vision" — 부모가 `5efdefe`(bot16)**: bot16에서 새 가지 시작 |
| 01-29 09:56 | `8986ebd` | S | +22 −26 | `bot18`·`bot19`(옛 가지) |
| 01-29 16:14 | `7d13d81` | B | +1 −1 | 새 가지의 마지막 작업 커밋 |
| 02-07 14:22–02-08 01:27 | `f72d798` `0a0e246` `7fb6ff6` `85c946e` `df7e6e1` | X B | +36 −1,029 | 정리, 머지 |

**가지를 되돌린 기록.** `c7d7fea`가 "start again at bot16"이라 적고, 1일 뒤 `a035be7`이 bot16 커밋(`5efdefe`)을 부모로 새 가지를 연다(명령: `git log -1 --format='%h %s' a035be7^` → `5efdefe Added bot16`). 머지 `df7e6e1`의 부모는 `85c946e`(새 가지)와 `8986ebd`(옛 가지)이고, 머지 결과 트리는 새 가지와 **똑같다**(명령: `git diff --stat 85c946e df7e6e1` 출력 없음). 곧 01-27 ~ 01-29의 "new micro" 줄기(`b04bd95`…`8986ebd`)는 버려졌다. 시험에서 진 줄기를 통째로 버리고 이긴 스냅숏에서 다시 시작한 것이다.
(단, 옛 가지의 변경 일부를 새 가지에 손으로 옮겼는지는 diff만으로 가리지 못했다 — 미확인.)

## 3. 템포 측정

### 3.1 커밋 빈도

- 날짜별 커밋 수(명령: `git log --reverse --format=%ad --date=format:%Y-%m-%d | uniq -c`):
  준비기 12-08 1, 12-10 1, 12-11 2, 12-12 1, 12-18 5, 12-19 1, 12-20 1, 12-25 1, 01-04 2 /
  시즌 01-06 7, 01-07 2, 01-08 8, 01-09 7, 01-10 7, 01-11 10, 01-12 4, 01-13 1, 01-14 1, 01-15 5, 01-16 10, 01-17 9, 01-18 9, 01-19 9, 01-20 **12**, 01-21 7, 01-22 7, 01-23 6, 01-24 4, 01-25 2, 01-26 3, 01-27 4, 01-28 6, 01-29 4 / 정리 02-07 2, 02-08 3.
- 구간별: 준비기 15, 공개~01-11 41, 01-12~01-19 48, 01-20~01-24 36, 01-25 이후 24(명령: 날짜 구간 awk 집계).
- 시즌(01-06 03:09 ~ 01-29 16:14, 약 23.5일) 143커밋 = **하루 약 6커밋**. 한 커밋에 주 구분 하나를 붙여 세면(2절 표의 첫 코드, 분류는 **추론**): F 51, M 23, B 27, P 9, W 5, R 5, T 5, D 4, S 3, V 2, X 9. 곧 **행동을 바꾼 커밋(F+M) 74개 = 하루 약 3.1개**, 버그 고침 하루 약 1.1개.
- 커밋 크기(소스만): 시즌 136개(소스 변경 있는 것) 중앙값 **54줄**, 상위 25% 158줄, 20줄 이하 41개(명령: 소스 shortstat 집계). 작은 단위로 자주 커밋했다.
- 시각: 00–03시 48개(29%), 09시 15개, 10–16시 합 23개(명령: `--date=format:%H` 집계). 밤샘형 작업. 01-28/29는 비행기·공항 커밋(`143777b`, `5415fdc`).

### 3.2 스냅숏(botN 폴더) 주기

- 스냅숏은 `make clone BASELINE=<이름>`(`Makefile:70-71`)이 `java/src/current`(생성된 자바)를 새 패키지로 복사한다(`clone.sh:34-43`).
- 시즌 중 생긴 자기 봇 폴더 28개(명령: `--diff-filter=A` 폴더 집계): 번호판 `bot1`–`bot19` 19개(01-10 07:09 → 01-29 09:56, **19일에 19개 ≈ 하루 1개**), 대회 제출본 3개(`sprint1` 01-13, `sprint2` 01-19, `quals` 01-26 복원), 전략 변형 6개(`rushbot` 01-11, `traps` 01-16, `backwardBFS` 01-17, `nocatbait` 01-18, `traptest` 01-19, `newmicro` 01-28). 그 밖에 상대용 `lectureplayer`(01-08), `examplefuncsplayer`.
- **"이기면 그 자리에서 다음 기준판"**: `bc2be31` "77% winrate against bot7"이 같은 커밋에서 `bot8`을 만듦, `c3cbc02` "73% against bot8"이 같은 커밋에서 `bot9`, `0aaf19d` "68% against quals" 9분 뒤 `5efdefe` `bot16`. 사다리식으로 직전 스냅숏을 넘으면 새 스냅숏이 기준이 된다.
- 시험 상대로 이름이 나온 것: previous, bot7, bot8, quals, bot16, bot17(커밋 제목). 모두 **자기 옛 판**이다. 저장소의 상대 폴더도 자기 판 + `examplefuncsplayer` + `lectureplayer`뿐(명령: `git ls-files java/src` 상위 폴더). 다른 팀 봇을 내려받아 로컬에서 겨룬 흔적은 없다. 외부 신호는 순위 제출 5번(R)과 sprint 2 경기 관찰(`8a11de2`)뿐이다.

### 3.3 한 번 시험의 판 수

- `make test`의 기본 지도 파일은 `maps.txt`(`Makefile:51`), 시험기는 지도마다 자리 바꿔 두 번(`tester/local_tester.py:137-142`). 판 수 = 지도 수 × 2.
- `tester/maps.txt` 줄 수 변화(명령: `git log -- tester/maps.txt` + `grep -c .`): `2596cc7` 4장 → `2764cc2`(01-06) **3장** → `8e315aa`(01-15 02:47) **24장**. `tester/allmaps.txt` 50장은 `d4fd58b`(01-22 11:43)에 생김.
- 따라서 01-15 전 기본 시험은 6판이었다. 그러면 `7115bf8`(01-10)의 "91%"는 6판으로 나올 수 없다(5/6=83%, 6/6=100%) → 다른 지도 파일(`MAP_FILE=` 덮어쓰기, `Makefile:51`)을 썼다(**추론**; 어떤 파일인지 미확인).
- 승률 숫자와 분모 맞추기(**추론**, 시험기는 소수 둘째 자리까지 찍음 `tester/local_tester.py:193-194`): 77%=37/48, 73%≈35/48, 62%≈30/48, 65%(코드 주석)≈31/48 → 24장×2. `c7d7fea`의 53%는 48판으로 안 나온다(25/48=52.1, 26/48=54.2) → 100판과 맞는다(53/100, 45/100, **추론**). 52/58, 68은 48판·100판 둘 다 가능.
- 엔진에는 시드 인자를 넘기지 않는다(`tester/local_tester.py:68-78`의 gradle 인자에 seed 없음). 같은 코드·같은 지도면 같은 판이 되므로(**추론**: 판이 결정적이라는 진술은 같은 게임의 `subscribe-to-fish/README.md:14`), `8064ea0`이 봇 쪽 시드를 생성기 상수로 넣었다(`Makefile:36`, `:49`, `templates/FastMath.java.j2:14`). 커밋된 생성 코드의 시드 값이 3→2→3→11→3→5→7→2→3으로 바뀐다(명령: 각 커밋의 `java/src/current/FastMath.java`에서 `^ (n *` 추출). `3a36e00` "52 and 58"은 시드를 5→7로 바꾼 커밋이라 **두 시드의 결과**로 보인다(**추론**).
- 오차: 48판에서 p≈0.7이면 2SE≈±13%p, 100판 p≈0.5면 ±10%p(**추론**, 이항 근사). "53% vs bot17, 45% vs bot16"은 잡음 안이고, 본인도 "Could also be performance"라 적었다(`c7d7fea`).

### 3.4 아이디어 → 반영까지 걸린 시간 (사례)

| 아이디어 | 처음 | 시험·변형 | 결정 | 걸린 시간 |
|---|---|---|---|---|
| 게임 공개 → 동작하는 봇 | `de3194e` 01-06 03:09 | | `2764cc2` "Something works now" 06:55 | 3시간 46분 |
| 게임 공개 → 첫 순위 제출 | `de3194e` | | `cdbf9c9` 01-11 09:23 | 5.3일 |
| 러시 | `8f5b27e` "Testing rush strat" 01-11 02:39 | `rushbot` 폴더 06:09 | `3192aa4` "antirush" 21:51 | 19시간(러시 봇을 상대로 만들고 방어를 넣음, **추론**) |
| 고양이 미끼 | `8da4db1` 01-12 22:18 | `nocatbait` 폴더 01-18 22:53 | `acd2569` `BAIT_CAT = false` 01-19 02:00 | 6일, 변형→끄기 3시간. 코드는 남기고 상수로 끔(`templates/Constants.java.j2:39`) |
| 쥐덫 | `a4e094a` 01-11 01:51 | `traps` 01-16, "65% winrate" 주석 01-16, `traptest` 01-19, `bot12` "Trap bot" 01-22 | quals 판 `USE_TRAPS = true`(`bac1d3b:templates/Constants.java.j2`) | 약 12일, 변형 3개 |
| 고양이 덫 시점 | | | `19acfd3` "Don't place cat traps too early. 62%" 01-21 | |
| 왕 여러 마리 | `debcfa7:TODO.md` 01-06 "Spawn new rat king when rat king under attack" | | `8e315aa` 01-15 | 9일 |
| 상태기계 마이크로 | `postmortems/notes.txt:8-9`(12-10 이전) | | `1590a09` 01-11 | 준비 노트 → 공개 5일 |
| 봇 시드 | `postmortems/notes.txt:20-21` "Using Jinja we can change the seed" | | `8064ea0` 01-19 | 공개 13일 |
| 새 마이크로(결선용) | `5505622` 01-27 "New micro but broken" | `newmicro`/`bot17` 01-28 | `c7d7fea` 53%/45% → bot16에서 새 가지 `a035be7` 01-29 | 2일 만에 버림 |

## 4. 이정표별 전략

함수 목록은 `git show <h>:templates/{King,Baby,BabyMicro}.java.j2 | grep static | grep "("`로 뽑았다.

- **첫 제출 `cdbf9c9` (01-11).** King 171줄: `trySpawn`, `tryDigDirt`, `tryBlockCat`(고양이 막기), `getTarget`. Baby 184줄: 순서대로 치즈 넘기기 → 적 왕 공격 → 적 공격 → 쥐덫 → `BabyMicro.tryMicro` → 고양이 공격 → 치즈 줍기 → 목표로 경로(`cdbf9c9:templates/Baby.java.j2` loop). `PredictEnemyKing`(대칭 + ID 짝수/홀수로 적 왕 ID 추정, `7115bf8`). BabyMicro 246줄: `tryRatNap`, `tryThrowRat`. 상수 9개(치즈 귀환 문턱 20, 적 기억 10라운드 등).
- **Sprint 2 `2f34486` (01-19).** King 279, Baby 465, BabyMicro 475줄. 더해진 것: 왕 여러 마리와 새 왕 짓기(`shouldBuildKing`, `NEW_RAT_KING_HEALTH`), 러시 방어(`DEFEND_RUSH_DISTANCE`), 아군 강화(`tryBoostAlly`), 왕 업그레이드, 고양이 미끼(`tryBaitCat`, 단 `BAIT_CAT = false`), 왕 호위 스위치(`RAT_KING_ESCORT = false`), 남은 바이트코드 4000 미만이면 마이크로 중단(`MICRO_MIN_BYTECODE_REMAINING`). 상수 22개.
- **Quals `bac1d3b` (01-24).** King 397, Baby 542, BabyMicro 689줄. 더해진 것: 비상 스폰(`emergencySpawn`), 방향별 벽까지 거리로 스폰 방향 고르기(`computeDirDists`, IvanGeffner BC25에서 복사, `templates/King.java.j2:197`), `tryScan`, 덫 켬(`USE_TRAPS`), 아기쥐 목표 수 16/12, 치즈 100에서 업그레이드, 4,200자 문자열 상수(바이트코드 싼 배열 대용, `bac1d3b:templates/Constants.java.j2`). Baby 루프는 마이크로를 먼저 하고, 마이크로가 안 하면 ratnap→던지기→공격→줍기→강화→경로, 그 뒤 덫·고양이 미끼·고양이 덫(`bac1d3b:templates/Baby.java.j2` loop).
- **결선(HEAD `df7e6e1`, 새 가지).** King 444, Baby 548, BabyMicro 675줄. 더해진 것: 왕의 쥐덫(`tryPlaceRatTrap`), 아기쥐 고양이 덫(`tryDropCatTrap`, `USE_CAT_TRAPS`), 빠른 시야(`a035be7`). 상수 목록은 quals와 거의 같음(명령: 네 커밋의 `Constants.java.j2` 비교) — **결선 전 마지막 주는 규칙 추가보다 시야·마이크로 재작성과 바이트코드에 썼다.**

### 4.1 빌린 것과 자기 것

빌렸다고 레포에 적힌 것(사실):
- Om Nom(BC2025): Makefile(`Makefile:1-4`), `clone.sh:2-5`, Jinja 파서(`generator/jinja.py:1-4`). 모두 첫 커밋 `5aea443`(12-08).
- IvanGeffner(XSquare) BC25: 나선 표(`generator/jinja.py:218`), 스폰 방향 거리 "Blantantly copied"(`templates/King.java.j2:197`, `dae20dd` 01-22), 탐색 "Copy of XSquares exploration"(`templates/Explore.java.j2:5`; 이 주석은 정리 커밋 `7fb6ff6`에서야 붙음, 명령 `git show <h>:templates/Explore.java.j2`), `3e877a6` "Xsquare exploration suggestion".
- 준비 노트에서 온 것(`postmortems/notes.txt`): chenyx 상태기계 마이크로(`:8-9` → `1590a09`), 러시 시험(`:23-25` → `8f5b27e`/`rushbot`), Om Nom식 경로 "버그 시뮬 → BFS 보정 → 탐욕"(`:59-65` → `templates/Pathing.java.j2:30`, `:83`, `:114`), 시드(`:20-21` → `8064ea0`), 숨은 전역 수 세기(`:35-37` → `54c729b` "Computing number of ally babyrats", **추론** 연결).
- 공식 엔진 소스를 읽고 규칙을 확인(`templates/Pathing.java.j2:382`, `:450`, `templates/Utils.java.j2:131`의 battlecode26 커밋 링크).

노트에 있으나 안 쓴 것: 란체스터(`notes.txt:13-14`), `setTimelineMarker`(`:75-76`), 스폰 큐(`:39-47`) — templates에서 grep 0건(명령: `grep -rn "setTimelineMarker\|anchester\|spawnPlan\|buildPlan\|queue" templates`).

자기 것(레포에 출처 표기 없음, **추론**으로 독자적): 적 왕 ID 짝/홀 예측(`7115bf8`), 치즈 전략(갇힌 적 왕을 파내 주지 않음, `daef646`), 유령 적(안 보이는 적을 기억해 마이크로에 넣음, `330c92d`, `templates/BabyMicro.java.j2:431`), ratnap 가능 판정의 거리별 펼침, 고양이 미끼, 비상 스폰.

## 5. 속도를 만든 공학 장치

1. **준비기에 끝낸 게임 무관 부품.** 공개 시점에 생성기·시험기·경로·탐색·통신 비트 포장·디버그가 이미 있었다(2.0절 목록). 그래서 공개 후 첫 커밋들이 "부품 이식"이 아니라 "게임 연결"이었다: `de3194e` +68줄, `2764cc2` +185줄로 동작.
2. **한 명령 루프.** `make test BASELINE=botN`은 먼저 바뀐 템플릿만 다시 생성하고(`Makefile:46-49` 패턴 규칙, 의존 `$(DEPS)` = 생성기) 곧바로 대전(`Makefile:61-62`). `make clone BASELINE=botN`이 스냅숏(`Makefile:70-71`). `make zip`이 prod 모드로 제출본(`Makefile:73-76`). `make update`가 엔진 판 올림(`Makefile:79-80`) — 시즌 중 19번 올렸다(1절).
3. **템플릿 하나 → 여러 클래스.** `Pathing`/`Vision` 템플릿은 왕용 `Papa…`와 아기용 `Baby…` 두 클래스로 각각 생성된다(`generator/jinja.py:566`, `:592`). 왕 N마리 변수·처리를 루프로 펼침(`templates/BaseRobot.java.j2:22`, `:181`, `templates/King.java.j2:147`, 도입 `8e315aa`). 보이는 적과 유령 적에 같은 마이크로 코드를 펼침(`templates/BabyMicro.java.j2:431` `{% for type in ['Baby', 'Ghost'] %}`). 통신은 스키마 한 곳(`generator/jinja.py:48-101`)을 고치면 읽기·쓰기 코드가 생성된다(`templates/Comms.java.j2:62`, `:67`, `:91-92`). 기능 하나를 넣는 손이 한 곳이라 커밋이 작아진다(**추론**; 3.1절 중앙값 54줄과 맞음).
4. **디버그 빌드의 즉시 실패.** 예외 → 기권(`templates/RobotPlayer.java.j2:31-37`), 바이트코드 한도 초과 → 기권(`templates/Debug.java.j2:19-24`), `Debug.fail`은 디버그에서만 예외(`:46-50`). 시험기는 기권을 크게 찍고 그 판 로그 전체를 출력(`tester/local_tester.py:98-103`). 버그가 시험 승률에서 진 판으로 바로 보이고 로그가 붙어 나온다. 결과로 "Fix crash"류 커밋이 짧다(`8f33983` +1 −1, `a7b0ff7`, `85c946e` +1 −1). prod(`make zip`)에서는 이 장치가 모두 빠진다(`{% if not prod %}`).
5. **바이트코드 계측이 상시 켜져 있음.** 구간 측정 `Debug.addBytecodeMeasure`(`templates/Debug.java.j2:29-37`)를 루프 곳곳에 14군데(명령: `grep -n addBytecodeMeasure templates/*.j2 | wc -l`), 결과는 indicator string으로 판에서 바로 보임(`:15-17`). 남은 바이트코드로 마이크로를 끊음(`templates/BabyMicro.java.j2:117`, `:143`). "N bytecode" 제목 커밋 6개(`bffb80b`, `f43acb0`, `fe7140c`, `e9be0b4`, `69750c6`, `10806f8`)가 모두 숫자를 단다.
6. **스냅숏 사다리와 변형 폴더.** 3.2절. 전략 하나를 상수 스위치(`templates/Constants.java.j2:13-14`, `:32`, `:39`)로 끄고 켜, 변형을 폴더로 굳혀 현재 판과 겨룬다.
7. **로컬 병렬.** 코어 절반을 쓰고 자리별로 지도를 나눠 동시에 돈다(`tester/local_tester.py:16-21`, `:139-142`), 지도별로 "양 자리 모두 이김/짐/갈림"을 출력(`:168-191`). Modal 클라우드 시험기도 있으나 마지막 수정이 12-12(`b3f42f2`, 명령 `git log -- tester/modal_tester.py` → 2커밋)라 시즌 중 얼마나 썼는지는 모른다.

반대 증거(속도의 값): 시험 없이 올린 커밋이 있다("I haven't tested anything yet" `e5aba5b`, "haven't tested it yet" `cc0b927`, "Let's try now" `acd2569`), 제목과 diff가 안 맞는 커밋(`69750c6`), 시험기 진행 표시의 분모 오류(`tester/local_tester.py:109` `len(maps) * NUM_CORES_PER_SIDE`, `d913488`에서 바꿈), 48–100판 승률로 판정(3.3절). 빠르게 고치는 대신 판정의 정밀도를 낮췄다.

## 6. subscribe-to-fish(2026-11)와 비교: 방법이 어떻게 바뀌었나

subscribe-to-fish 자세한 내용은 `subscribe-to-fish.md`에 있다. 여기는 방법 비교만.

| 축 | BattleCode2026 (2026-01) | subscribe-to-fish (2026-11-25, 커밋 1개 `d1277a2`) |
|---|---|---|
| 출발점 | 빈 틀 + 준비기 부품 | 팀 caterpillow의 최종 대회 봇 `jan29`(`subscribe-to-fish/README.md:6-8`) |
| 엔진 | 공식 gradle 엔진(`tester/local_tester.py:68-78`) | C++ 재구현 fish, 공식과 매 라운드 상태 해시 대조(`README.md:3-4`, `:119-121`) |
| 판 단위 | 지도 × 자리 2 = 48 또는 100판(3.3절) | 짝(여는 판 하나를 자리 바꿔 두 번)(`README.md:70-72`) |
| 판정 | 커밋 제목의 승률 한 줄, 정해진 문턱 없음 | GSPRT, Elo 0 대 10, α=β=0.05, 종료 코드 0/1/2/3(`README.md:70-77`) |
| 최종 근거 크기 | 최대 100판 | 6,560짝 = 13,120판, Elo와 95% 구간(`README.md:12-14`) |
| 기준판 | 손으로 복사한 `botN` 폴더 | git ref에서 빌드해 내용으로 캐시, 끝난 판도 캐시(`README.md:63-64`, `:76-77`) |
| 지도 | 공식 + 자작 24 → 50장 | pool + 생성 + 흔든 지도 345장(`README.md:12`, `:92-104`) |
| 받아들이는 규칙 | "이기면 다음 botN" | "새 시드에서 이기고 다른 곳에서 지지 않을 때만"(`README.md:21-22`) |
| 진단 | 경기 보고 고침(`8a11de2`) | oracle 빌드(한 팀만 규칙을 굽힘)로 남은 Elo 위치 찾기(`README.md:43-45`), 규칙 66개 ablation(`:40-41`) |
| 아이디어 출처 | 지난해 포스트모템 노트, 코드 복사 표기 | 같은 jan29에서 자란 다른 봇의 아이디어만, 코드는 안 가져옴(AGPL)(`README.md:47-49`) |
| AI 사용 | 흔적 없음(`other-game-repos.md` 1절) | 커밋 본문 끝 `Claude-Session:` 줄(명령: `git -C subscribe-to-fish log -1 --format=%B`) |
| 기록 | 커밋 제목 한 줄, 본문 없음 | README에 결과와 재현 명령(`README.md:16-17`) |

변하지 않은 것: Jinja 코드 생성(두 레포의 `DebugExtension`이 같은 꼴, `BattleCode2026/generator/jinja.py:19-45` ↔ `subscribe-to-fish/jinja.py:18-41`; fish의 `jinja.py`는 awu7 팀의 `jinja.py`와 바이트까지 같아(블롭 `e67566f`) 그가 1월 도구를 가져간 근거는 아니다. 둘 다 Om Nom 계열로 보임 **추론**), 자리 바꿔 두 번 두기. 바뀐 것의 요지: **"빨리 바꾸고 작은 시험으로 고르기" → "엔진을 빠르게 만들어 큰 짝 SPRT로 고르기, 에이전트가 돌림"**. 중간 단계로 2026-08 milesChess에서 SPRT·자리 바꾼 오프닝을 먼저 갖췄다(`other-game-repos.md` 4절).

관계 주의: subscribe-to-fish 커밋의 작성자 메일은 BattleCode2026 커밋 44개의 작성자 메일과 같다(명령: 두 레포 `%ae`의 md5 비교, 값은 적지 않음). 그러나 BattleCode2026 레포에는 caterpillow·awu7 언급이 0건(명령: `grep -rIil "caterpillow\|awu7" BattleCode2026` 출력 없음)이라, quesswho가 1월에 caterpillow 팀원이었는지, 이 레포가 그 팀의 다른 봇인지는 미확인이다.

## 7. 빠르게 많이 적용한 이유 (근거 강한 순)

1. **공개 전 4주에 게임 무관 부품을 다 만들어 둠** — 근거 강함. 12-08 ~ 01-04 15커밋·소스 약 2.2천 줄(2.0절), 공개 3시간 46분 만에 동작, 5.3일에 첫 제출(1절·3.4절). 시즌의 시간이 거의 전부 게임 규칙에 들어갔다.
2. **"고치기 → make test → 이기면 make clone" 한 명령 루프와 스냅숏 사다리** — 근거 강함. 19일에 번호판 19개(하루 1개), 승률 커밋과 같은 커밋·9분 뒤 스냅숏(3.2절), `Makefile:61-71`.
3. **작은 커밋을 하루 6개, 그중 행동 변경 3개** — 근거 강함(수는 명령, 분류는 추론). 소스 diff 중앙값 54줄(3.1절).
4. **코드 생성으로 "한 곳 고치면 여러 곳 반영"** — 근거 중간. 템플릿 하나 → 왕/아기 두 클래스, 왕 N마리·유령 적·통신 스키마 펼침(5절 3). 속도 효과는 추론.
5. **디버그 빌드의 기권 장치와 상시 바이트코드 계측** — 근거 중간. 버그·한도 초과가 시험에서 진 판 + 로그로 즉시 드러남(5절 4–5). 크래시 고침 커밋이 1–2줄.
6. **지난해 상위 팀 포스트모템을 부품별 노트로 미리 정리** — 근거 중간. 노트 항목 중 4–5개(경로, 상태기계 마이크로, 러시, 시드, 그리고 추론 연결인 전역 수 세기)가 공개 13일 안에 구현됨(4.1절). 무엇을 지을지 고민하는 시간이 줄었다(추론).
7. **전략을 변형 폴더·상수 스위치로 겨루고, 진 것은 과감히 버림** — 근거 중간. 변형 6개(3.2절), 미끼는 6일 뒤 끔, 새 마이크로 줄기는 2일 뒤 버리고 bot16에서 다시 시작(2.4절).
8. **혼자 함(조율 비용 0)과 몰입 시간** — 근거 약함. 164커밋 중 162가 한 사람(`other-game-repos.md` 1절), 커밋 29%가 자정–새벽 3시, 이동 중에도 커밋(3.1절). 속도와의 인과는 추론.

반대편 비용: 판정이 48–100판이라 ±10–13%p 잡음 안의 결정이 섞였다(3.3절). 결선 직전 일주일의 새 마이크로가 기준판을 못 넘었다(53%/45%).

## 8. 우리에게 옮길 것

다음 대회(MIT Battlecode 2027 scaffold)와 우리 규칙(커밋끼리 비교, 짝 SPRT, 예외 0) 기준.

1. **공개 전 준비기의 산출물 목록을 scaffold에 고정**: 코드 생성기(스키마→통신 코드, 시야·BFS 펼치기, prod/debug 두 모드), 시험기(자리 바꾼 짝, 병렬), 디버그 기권 장치, 바이트코드 구간 계측, 경로(버그+BFS), 탐색. 근거 2.0절·5절. 게임과 무관한 것만이라 판단 노드 트리 scaffold 정의("대회 진행 방식의 개괄")에 맞는다(**추론**).
2. **사다리를 폴더 대신 git 태그로**: "후보 커밋 vs 최신 태그 → 통과하면 태그" 한 명령. 그의 `make test`/`make clone` 두 단계(`Makefile:61-71`)를 우리 커밋 비교 규칙에 맞게 바꾼 것. subscribe-to-fish도 ref를 내용으로 캐시한다(`README.md:63-64`).
3. **디버그 빌드: 예외·연산 한도 초과 = 즉시 기권 + 시험기가 그 판 로그를 통째로 출력**(`templates/RobotPlayer.java.j2:31-37`, `templates/Debug.java.j2:19-24`, `tester/local_tester.py:98-103`). 우리 "예외 0·시간 초과 0" 관문을 따로 검사하지 않고 대전 결과로 강제한다.
4. **두 단계 시험**: 그의 48판 시험은 판정 근거로는 모자라지만(우리 규칙: 판 수 모자란 승률 금지) 몇 분짜리 **연기 시험(smoke)**으로는 쓸모 있다. 48판에서 크게 지면 버리고, 통과한 것만 짝 SPRT로(**추론**, 3.3절).
5. **진 줄기를 버리는 규칙을 명시**: "후보 줄기가 N번 연속 기준을 못 넘으면 마지막 통과 태그에서 새 가지"(`c7d7fea` → `a035be7` 사례). 우리 "버린 시도는 되돌린다"와 같은 방향.
6. **대회 제출본마다 고정 태그**(sprint1/sprint2/quals)를 두고 다음 판의 상대로 쓴다("68% against quals" `0aaf19d`). 그리고 공식 경기를 보고 바로 고치는 커밋(`8a11de2`)을 루프의 한 단계로.
7. **커밋 제목에 결과 숫자 한 줄**(그는 승률, 바이트코드 절감량) — 우리는 SPRT 결과(Elo·구간·짝 수)를 커밋 본문에. subscribe-to-fish가 실제로 그렇게 했다(`d1277a2` 본문).
8. 옮기지 않을 것: 상수 스위치로 전략 끄기(`BAIT_CAT` 등) — 우리 전역 명령(스위치 금지, 코드를 고침)과 충돌. 변형은 커밋·가지로 둔다.

## 9. 확인 못 한 것

- 대회 공식 일정(sprint 1 날짜, 결선 제출 마감·결선 날짜): 커밋으로 추론만 했다(1절). 웹은 확인하지 않음.
- `7115bf8` "91%"의 지도 파일·판 수와 "previous"가 `bot1`인지: 당시 `maps.txt`는 3장이라 다른 파일을 썼다는 것까지만.
- `3a36e00` "52 and 58"이 두 시드의 결과인지(추론), 각 승률 커밋이 48판인지 100판인지(분모 맞추기로만 추정).
- Modal 시험기를 시즌 중 실제로 썼는지, 한 번 시험에 걸린 시간(기록 없음).
- `tester/` 코드의 원저자: Makefile·clone.sh·jinja.py만 Om Nom 출처를 적었고 시험기에는 표기가 없다.
- 결선 성적·팀 이름, quesswho와 caterpillow(awu7) 팀의 관계(6절 끝).
- 새 가지 머지 때 옛 가지 변경을 손으로 옮겼는지, 결선 제출본이 어느 커밋인지.
- 커밋 분류(F/M/B/P…)는 제목과 diff를 보고 내가 붙인 것이라 주관이 섞였다(추론). 커밋 수·크기·시각은 명령 출력이다.

## 정정 (2026-12-10)
- `:295`의 "118개"는 44개다. 세는 법: 두 레포에서 `git log --format=%ae | sort | uniq -c`로 메일별 커밋 수를 세고 메일의 md5 앞 8자만 비교했다. BattleCode2026은 `ba885223` 44개, `459e77af` 118개, 그 외 1개씩 둘(합 164). subscribe-to-fish의 단 하나인 메일은 `ba885223`이다. 즉 같은 쪽은 44개다.
- `:293`의 Jinja: `git rev-parse HEAD:jinja.py` (subscribe-to-fish) = `e67566f...`. awu7 쪽 일치는 `workflow-arc-2026-12-10.md` 7절 3항을 따랐고 이번에 다시 열지 않았다.
- `:222`의 48판: `workflow-arc-2026-12-10.md` 7절 6항을 따랐다(추론). `7115bf8`의 91%는 다시 계산하지 않았다.
