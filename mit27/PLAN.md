# mit27: MIT Battlecode 2027 게임과 무관한 봇 부품 (작년 BC2026 API로 미리 짓기)

판단 노드 트리 `CLAUDE.md`의 "MIT 기간 규칙"(2026-12-10 사용자 결정)과 `MIT-PREP.md` A17을 따른다: 게임 공개 전에 게임과 무관한 봇 부품을 작년 API로 미리 짓는다. MIT 레포가 아직 없어서 이 레포 `mit27/`에 둔다. 레포가 생기면 `src/m27/`, `test/m27/`, `tools/`를 그대로 옮긴다.

## 0. 사실 (2026-12-10 확인)

| 무엇 | 값 | 출처(그대로 옮김) |
|---|---|---|
| 2027 게임 공개 | 2027-01-04 19:00 EST(01-05 09:00 KST) | `https://api.battlecode.org/api/episode/e/bc27/?format=json`: `"game_release":"2027-01-04T19:00:00-05:00"` |
| 2027 시즌 끝 | 2027-02-02 19:00 EST | 같은 곳: `"game_archive":"2027-02-02T19:00:00-05:00"` |
| 2027 scaffold·언어 | `battlecode27-scaffold`, java21 | 같은 곳: `"scaffold":"https://github.com/battlecode/battlecode27-scaffold"`, `"language":"java21"` |
| 참가 자격 | 스프린트는 누구나, 예선·본선은 재학생 | 같은 곳: "Anyone is eligible to submit a bot and compete in Sprints I & II, although only current high school and college students are eligible for the qualifiers and final tournament." / Student: "College students must be studying full-time, or in a transition phase." |
| 2027 대회 일정(스프린트·예선·본선) | **미확인**(API에 2027 대회 목록이 아직 비어 있음) | `https://api.battlecode.org/api/episode/bc27/tournament/?format=json` → 빈 목록 |
| 참고: 2026 일정 | 제출 마감(EST): 스프린트1 01-11, 스프린트2 01-18, 국제 예선 01-23, 미국 예선 01-25, MIT 신입·고교 01-26, 본선 01-29(발표 01-31) | `https://api.battlecode.org/api/episode/bc26/tournament/?format=json`의 `submission_freeze` |
| 국제 학생 길 | 2026 국제 예선은 `eligibility_includes:[1]`(Student), `excludes:[2,3]`(고교, US Student), `require_resume:true`. 본선 `includes:[11,1]` | 같은 곳 |
| 이력서 | 스프린트 밖 대회는 팀원 모두 이력서 업로드 | battlecode.org/about 검색 요약에만 나옴: "Have all members upload a resume, at your personal profile page. (This condition does not apply to the Sprint Tournaments)." **미검증**(battlecode.org가 막혀 원문을 못 읽음) |
| 팀 인원·혼자 참가 | **미확인** | battlecode.org가 막혀 규칙 원문을 못 읽음 |

scaffold가 쓰는 호스트(작년 `scaffold/build.gradle` 기준, 2027은 **미확인**): `api.battlecode.org`(판 확인), `releases.battlecode.org/maven`(엔진·클라이언트), Maven Central(`repo.maven.apache.org`), gradle 래퍼 `services.gradle.org` → `github.com` → `release-assets.githubusercontent.com`, 안내 `play.battlecode.org`.

## 1. 틀

- `SCAFFOLD.lock`: 공식 scaffold 커밋(f69e2ab)과 엔진 1.2.6·클라이언트 1.0.7(API가 알려 준 마지막 공개판).
- `tools/setup.sh`: scaffold를 `scaffold/`에 받고(커밋 안 함) 우리 패키지를 상대 링크로 붙인 뒤 빌드한다.
- `tools/snapshot.sh`: 패키지를 다른 이름으로 복사한다(커밋끼리 비교, 시험 봇). `SCAFFOLD-NOTES.md` 12절의 `snapshot`이다.
- `tools/match.sh`: gradle 없이 한 판(병렬 가능), `tools/scan_log.py`: 판 로그 요약.
- `tools/check_parts.sh`: 부품 시험 전부(아래 각 부품의 "시험").
- 모든 부품은 봇 패키지 안에 둔다(Battlecode는 패키지 이름으로 봇을 불러오므로 snapshot이 통째로 복사한다).

숫자 꼬리표(`MIT-PREP.md` A15): ① 엔진에서 읽은 값, ② 근거 있는 규칙, ③ 손으로 맞춘 값. 이 부품들에는 ③이 없게 짓는다.

## 2. 부품

### 2.1 결정적 RNG (`Rng`, 지음)

- **왜.** 같은 코드·같은 지도면 같은 판이 나와야 리플레이를 다시 돌리고, 커밋 짝 비교에서 차이가 코드에서만 온다. 턴마다 (로봇 ID, 라운드)로 다시 키를 잡으므로, 한 곳에서 뽑기를 더하거나 빼도 다른 턴·다른 결정의 뽑기가 밀리지 않는다(공통 난수). 짝 비교의 분산이 준다. 예제 봇의 `new Random(6147)`은 모든 로봇이 같은 수열을 뽑아 무작위 선택이 서로 묶인다.
- **꼴.** SplitMix64(Steele·Lea·Flood 2014, `SplittableRandom`과 같은 상수 ②). 키는 (ID, 라운드)를 겹치지 않게 64비트에 담아 섞는다(섞기는 일대일이라 다른 쌍은 다른 키). 결정마다 태그를 주는 `pick(tag, n)`은 그 턴의 다른 뽑기 수와 무관하다. 나머지 치우침은 버리기로 없앤다.
- **예측.** (1) 같은 판을 두 번 돌리면 로봇 출력이 한 줄도 다르지 않다. (2) 분포가 고르다(카이제곱, 거짓 경보 0.1%). (3) 큰 범위에서도 치우침이 없다.
- **시험.** `test/m27/RngTest.java` 10개(같은 키 같은 값, (ID, 라운드) 74만여 쌍의 첫 뽑기 충돌 0, 태그 독립, 고름, 치우침, 섞기 6순열 고름), 엔진에서 같은 판 두 번 비교(`check_parts.sh` 4단계).
- **표시.** RNG가 정한 행동은 indicator string에 `rng ...`를 남긴다(시험 봇 `RobotPlayer`).

### 2.2 바이트코드 계측 (`BcMeter`, 지음)

- **왜.** 턴이 바이트코드 한도를 넘으면 엔진이 거기서 끊고 다음 라운드에 이어 돌린다. 로봇은 한 턴을 잃고 낡은 상태로 움직이는데, 엔진은 봇에게 알리지 않는다. 구간별 비용은 BFS·감지 반복을 넣기 전에 무엇을 줄일지 알려 준다.
- **꼴.** 한도는 엔진에서 읽는다(`UnitType.getBytecodeLimit()`, ①: 쥐 17,500, 왕 20,000). 계측 자체 비용은 시작할 때 재서 뺀다(①). 턴 시작 라운드와 끝 라운드가 다르면 넘침이다(`M27OVR`, indicator string). 기록은 사건이 날 때만 남긴다(구간 최대가 새로 커질 때, 남은 바이트코드 최솟값이 새로 작아질 때). n턴에서 새 기록 수의 기댓값이 약 ln n(조화수, ②)이라 출력 간격을 정할 필요가 없다.
- **예측.** (1) 넘침을 놓치지 않고 거짓으로 알리지 않는다. (2) 시험 봇은 예제 봇 상대로 넘침 0, 예외 0.
- **시험.** 양성 대조: 시험 봇 `m27burn`(`fixtures/`)이 정해진 턴에 한도를 넘기고 엔진 예외를 일부러 낸다. 넘김마다 같은 (로봇, 시작 라운드)의 `M27OVR`이 정확히 하나여야 하고, 짝 없는 넘침도 0이어야 한다. 음성 대조: 엔진에 든 지도 43장 × 자리 둘에서 `m27` 넘침 0, 예외 0.

### 2.3 지도 대칭 판별 (계획)

- **왜.** Battlecode 지도는 회전·반사 대칭으로 만든다(작년까지의 관례, 2027은 **미확인**). 대칭을 알면 내 출발점에서 적 출발점과 보지 못한 칸을 추론한다. 사용자 패착 3(대칭 확정이 늦음, `SCAFFOLD-NOTES.md` 6절)을 막는다.
- **꼴.** 후보 셋(180° 회전, 좌우 반사, 상하 반사)을 3비트로 들고, 본 칸과 그 대칭 칸이 둘 다 알려졌고 지형이 다르면 그 후보를 지운다. 지울 때만 표시(`SYM -flipX`)하고 3비트를 통신 배열로 나눈다. 한 후보만 남으면 확정, 여럿이면 남은 것 모두를 쓴다.
- **예측.** 참 대칭은 한 번도 지워지지 않는다(거짓 제거 0이 절대 조건). 확정까지의 라운드는 지도 크기와 정찰량에 따라 준다.
- **시험.** 엔진 없는 단위 시험: 세 대칭으로 만든 생성 지도와 무작위 부분 관측에서 거짓 제거 0, 확정률. 엔진: 공식 지도 43장(대칭을 정답표로)에서 거짓 제거 0.

### 2.4 통신 배열 압축 부호화 (계획)

- **왜.** 공유 배열은 작다(BC2026: 64칸, 칸마다 0–1023, `GameConstants.SHARED_ARRAY_SIZE`, `COMM_ARRAY_MAX_VALUE`). 손으로 비트를 나누면 고칠 때마다 틀린다. quesswho는 스키마로 통신 코드를 생성했다(대회 레포 `docs/reference-quesswho/synthesis.md` R1).
- **꼴.** 필드마다 값의 범위만 적은 스키마 → 비트 폭은 ceil(log2(범위))로 계산(②) → 읽기·쓰기 Java 코드를 생성한다. 칸 크기·칸 수는 엔진 상수에서 읽는다(①).
- **예측.** 모든 필드 값이 왕복에서 그대로 돌아오고, 읽기·쓰기 비용이 필드당 일정하다.
- **시험.** 생성 코드의 전수·무작위 왕복 시험, 엔진에서 바이트코드 비용 측정(BcMeter 구간), 쓸 때 표시.

### 2.5 길찾기: bug-nav + 바이트코드 안의 BFS (계획)

- **왜.** 이동은 모든 게임에 있고 막힘은 매 판 생긴다. bug 계열은 싸고, 정적 지도에서 닿을 수 있는 목표에 끝내 닿는다(Lumelsky·Stepanov 1987의 Bug2 완전성, 원문 대조 전 **미확인**). BFS는 아는 칸 안에서 더 짧은 길을 주지만 비싸다.
- **꼴.** Bug2(벽 따라가기 방향 둘, 멈춤 감지 뒤 방향 바꿈) + 남은 바이트코드로 크기를 정하는 BFS(BcMeter의 남은 양, ①. 고정 깊이 상수를 두지 않는다). BFS가 시간 안에 끝나지 않으면 bug로 돌아간다.
- **예측.** 닿을 수 있는 목표의 도달률 100%(정적 지도), BFS 경로 길이 ≤ bug 경로 길이, 넘침 0.
- **시험.** 엔진 없는 격자 모의(미로·생성 지도, 최단 거리 대비 걸음 수), 엔진에서 넘침 0·멈춤 표시 수.

## 3. 상태

| 부품 | 상태 | 근거 |
|---|---|---|
| RNG | 지음, 시험 통과: 단위 시험 10/10, 같은 판 두 번 로봇 출력 339/339줄 같음 | `results/check_parts.jsonl`, `tools/check_parts.sh` |
| 바이트코드 계측 | 지음, 시험 통과: 양성 대조 3판에서 일부러 낸 넘침 78건 = 잡은 넘침 78건(짝 없는 것 0), 일부러 낸 예외 39 = 잡은 예외 39. 음성 대조 129판(지도 43 × 예제 상대 두 자리 + 거울판)에서 넘침 0, 예외 0. 구간 최대 894(한도 17,500), 끝 여유 최소 17,121, 계측 자체 비용 5 | 같은 곳 |
| 대칭, 통신, 길찾기 | 계획 | 위 2.3–2.5 |

공식 지도만으로 시험한 것은 한계다. 시험 봇은 전략이 아니라 판이 짧다(중앙값 155라운드, 로봇 중앙값 42), 그래서 음성 대조의 부하는 실제 봇보다 가볍다. 무거운 부품(BFS)을 넣은 뒤 다시 돌린다. 생성 지도 시험은 대칭 부품(2.3)과 지도 생성기를 지은 뒤에 한다.
