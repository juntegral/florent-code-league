# .replay26 필드표

`.replay26`은 압축 없는 protobuf다(패키지 `battlecode`). 근거 표기:

- **프로토** = 설치된 시각화 도구가 품고 있는 `.proto` 글: `.venv/lib/python3.13/site-packages/fcode/data/visualiser/assets/app-DAEYO59T.js` 안의 문자열 `syntax = "proto3"; package battlecode;`(바이트 약 1506423부터 8227자). 필드 번호·이름·형은 여기서 옮겼다(`decode.py`의 `S` 표).
- **JS** = 같은 폴더 `main-BlOAWHiz.js`의 상태 적용 코드: 개체 변환 `function Hu`(약 3217바이트), 이벤트 적용 `function qt`(약 6116바이트), 처음 상태 만들기(약 14908바이트: `for(const v of s.cores||[])`로 코어를 헤더에서 체력 500으로 만들고, 티타늄 `Ir=500`으로 시작).
- **시험 T1** = `bots/_probe/decode_probe.py`(정해진 라운드에 정해진 건물을 정해진 방향으로 짓는다) 리플레이를 해독한 이벤트가 봇이 스스로 찍은 기록(id, 종류, 칸, 방향, 라운드)과 같다. **T2** = `bots/_probe/resign_probe.py`(라운드 2에 stdout 한 줄, 라운드 5에 항복 글). **G** = 56판에서 해독기가 다시 계산한 마지막 상태가 `fcode run --json`과 같음. **H** = 리플레이 머리가 지도 파일(`Map` 메시지)과 같음. **S** = 서버 경기 둘(`fcode match info`의 승자 쪽·승리 조건·라운드·포탑 수와 같음). 모두 `tools/replay/test_decode.py`가 하고 결과는 `experiments/2026-11-19-replay/decode_check.txt`.
- 상태: **확인**(시험으로 맞춤) / **JS**(프로토·JS만 근거, 값의 뜻은 시험으로 못 맞춤) / **미확인**.

규칙 하나: proto3라서 값이 0인 숫자·열거형은 아예 안 실린다(읽는 쪽이 0으로 본다). `Barrier`·`Spike`·`Mine`은 빈 메시지이고 **있다는 것**이 곧 종류다.

## 최상위 `Replay`

| 번호 | 이름 | 뜻 | 상태 | 근거 |
|---|---|---|---|---|
| 1 | map | 맵 머리 | 확인 | H |
| 3 | turns (반복) | 라운드마다 한 `Turn`. 라운드 r = 목록의 r번째(0부터). 해독기의 "라운드 r의 상태" = r번째 `Turn`까지 적용한 뒤 | 확인 | G: 개수 = 결과 `turns`. JS: 시각화 상태 0 = 처음 상태, 상태 k = `turns[k-1]`까지 적용(`p=[[]]`+turns) |
| 4 | winner | 0 = A, 1 = B. 실려 있지 않으면 승자 없음(JS `hasOwnProperty`). 무승부 판은 한 번도 못 봄 | 확인(0/1), 없음의 뜻은 JS | G, S |
| 5 | resign_message | 항복 글 | 확인 | T2: 결과 JSON의 `resign_message`와 같음 |
| 6 | win_condition | `core_destroyed`, `titanium_collected`, `harvesters`, `titanium_stored`, `resigned`(그 밖의 값은 못 봄) | 확인 | G, T2, S |

## 맵 `Map`, `Pit`, `TileRow`, `CorePosition`, `Pos`

| 번호 | 이름 | 뜻 | 상태 | 근거 |
|---|---|---|---|---|
| Map.1 / .2 | width / height | 칸 수 | 확인 | H. 단 구덩이 지도(예: `oresund`)는 파일에 구덩이 칸이 없으면 엔진이 구덩이 너비만큼 넓혀 읽는다(26→30): H 시험, 프로토 `Pit.at` 주석 |
| Map.3 | rows (반복 `TileRow`) | 행 y의 칸들(x 순) | 확인 | H |
| TileRow.1 | tiles (묶음 반복) | 환경 0 빈 칸, 1 벽, 2 티타늄 광석, 4 볼티움 광석, 5 구덩이 | 값 같음은 확인, 이름은 JS | H(같음), 프로토 enum |
| Map.4 | cores (반복) | 코어 위치 | 확인 | H |
| CorePosition.1 / .2 / .3 | id / team / position | 코어 개체 id, 팀(0 = A, 실리지 않으면 A), **좌상단 칸**. 코어는 2×2: 지도 대칭에서 맞음(예 `dev_open12` 12×12, 코어 (2,2)와 (8,8)은 2×2 좌상단일 때 서로 점대칭) | 확인 | H; 2×2는 `bots/_probe/rush.py` 주석과 JS `tileSpan` 2. 코어는 `PlaceEntity`로 오지 않고 **헤더에서 체력 500으로 생긴다**(JS 14908바이트 근처). 체력 500은 JS 상수이고, 코어가 체력 0에서 빠지는 판 G에서 맞음 |
| Pos.1 / .2 | x / y | 칸 | 확인 | T1, H |
| Map.7 | game_mode | 0 표준, 1 경제(프로토 주석은 "전투 없음"이라고 하지만 **엔진은 전투를 막지 않는다**: game_mode 1에서도 센티넬이 폭 4 구덩이 너머를 쏘고 결과가 game_mode 0과 같았다, `experiments/2026-11-19-rules-replication/verdicts.json` F1, `docs/rules-audit.md` g8) | 값 같음 확인, 뜻은 JS | H(`oresund` = 1), 프로토 주석 |
| Map.8 / Pit.1 / .2 / .3 | pit / axis / at / width | 구덩이. axis 0 = 동서 방향(실리지 않으면 0) | at, width 같음 확인; axis는 JS | H(`oresund`: at 13, width 4), S(서버 `oresund` 30×20) |
| Map.5 | (선언 안 됨) | 지도 파일에만 있는 정수. 파일 이름과 맞음: `gen_rot` 0, `gen_mx` 1, `gen_my` 2 → 대칭 종류로 **추론** | 추론 | 지도 파일 29개 훑기. 리플레이 머리에는 안 실림. 해독기는 안 읽음 |
| Map.6 | (선언 안 됨) | 지도 편집기의 꾸밈 | 미확인 | 프로토 주석에만 있음 |

## 이벤트 `Update` (한 줄에 하나만 실림)

| 번호 | 이름 | 뜻 | 상태 | 근거 |
|---|---|---|---|---|
| 1 | place_entity | 개체 생김 | 확인 | T1, G |
| 2 | move_builder_bot (id, to) | 일꾼 이동 | 확인 | 모든 `builder_build`가 일꾼 칸과 위·아래·옆으로 붙음(test_decode `structure_checks`) |
| 3 | remove_entity (id) | 개체 사라짐 | 확인 | T1(철거한 컨베이어가 철거 라운드에 사라짐), G(코어 파괴 판 마지막 라운드) |
| 4 | distribute_resources (moves: from, to, resource_id) | 라운드 끝 자원 이동. `from`·`to`는 건물 칸. resource_id(3)는 쓰이지 않음 | JS(자원 이동 건수 `flow_*`는 JS 해석을 따름), resource_id 미확인 | JS `qt`. 코어 칸으로 들어가는 이동의 칸 해석은 미확인(JS는 코어 주위 3×3 창을 씀, 우리 자료에서 코어 밖 칸으로도 이동 기록이 있음) |
| 5 | update_hp (id, delta) | 체력 += delta(음수는 피해, 양수는 치유) | 확인 | G(코어 체력이 0이 된 같은 라운드에 코어 사라짐, 승리 조건 `core_destroyed`) |
| 6 | update_players | 팀 수치 | 확인 | G |
| 7 / 8 | set_action_cooldown / set_move_cooldown (id, value) | 쿨다운 값 | JS | 해독기는 쓰지 않음 |
| 9 | bot_output (id, stdout, exec_time_us, tled) | 유닛 하나의 그 라운드 실행 기록 | stdout 확인, 나머지 JS | T2(stdout 글), 실행 시간은 수백 마이크로초로 그럴듯하나 서버 기준과의 대조는 못 함 |
| 10 / 11 | indicator_line / indicator_dot | 봇이 그린 표시. 필드 id(그린 유닛), pos(점) 또는 pos_a·pos_b(선), r, g, b | 점: 로컬 확인(id·칸·색·라운드), 선: JS | `decode.overlays()`가 읽는다(`decode()`는 쓰지 않음). 점의 id·칸·색·턴이 v15 결정 기록의 stdout 줄과 같음(`experiments/2026-11-22-v15-step12`, `tools/replay/dl_decode.py`). 서버 리플레이가 점을 담는지는 미확인 |
| 12 | fire_turret (from, to) | 포탑 발사. 가시 `from` 칸에 포탑이 있음. 스파이크는 `to` = `from`이면 헛침 | from 확인, to JS | G 판들: 모든 발사의 `from` 칸에 포탑이 있었음(`structure_checks`) |
| 13 | builder_attack (id, target) | 일꾼 공격 | JS | 관측은 많음(코어를 치는 일꾼), 값의 뜻은 시험으로 안 맞춤 |
| 14 | core_convert_ammo (team, amount) | 볼티움 → 탄약 | JS | 관측만 |
| 15 | builder_heal (id, target) | 일꾼 치유 | JS | 관측만(v1이 코어를 치유) |
| 16 | builder_build (id, target) | 일꾼 건설 동작. 대상 칸은 건물 칸 | 확인 | T1 |
| 17 | mine_triggered (mine_id, victim_id, pos) | 지뢰 발동 | JS | 서버 판에서 17건 관측, 뜻은 시험 못 함 |
| 18 | bot_fell_into_pit (id, from, to) | 구덩이에 빠짐 | 미확인 | 한 번도 못 봄 |

`PlaceEntity.entity` = `Entity`.

## `Entity`

| 번호 | 이름 | 뜻 | 상태 | 근거 |
|---|---|---|---|---|
| 1 / 2 / 3 / 4 / 5 | id / team / position / hp / max_hp | id(서버 판 포함 32비트 큰 수), 팀(0 = A), 칸, 체력, 최대 체력 | 확인 | T1(id, 칸), G(팀·개수), 체력 값(`gunner` 25, `sentinel` 40, `launcher` 30, `spike` 40, `mine` 5, `barrier` 30, `conveyor`·`splitter` 20, 일꾼 40)은 T1이 읽은 만큼. 규칙 문서 값과의 대조는 안 함(미확인) |
| 10 | builder_bot (action_cooldown, move_cooldown) | 일꾼 | 종류 확인, 두 쿨다운 JS | G(units 개수) |
| 11 | conveyor (direction, stored) | 컨베이어 | 종류·direction 확인, stored JS | T1 |
| 12 | splitter (direction, stored) | 분배기 | 확인 / stored JS | T1 |
| 15 | harvester (cooldown, resource_type) | 하베스터. resource_type 1 티타늄, 4 볼티움 | 종류 확인, 나머지 JS | G(buildings 개수가 하베스터 포함해 맞음) |
| 18 | barrier | 방벽 | 확인 | T1 |
| 20 | core (action_cooldown) | 코어. 실제 리플레이에서는 `PlaceEntity`로 안 옴 | 미확인 | 관측 없음(헤더로 만들어짐) |
| 21 | gunner (direction, ammo_type, ammo_amount) | 총 | 종류·direction 확인, 탄약은 JS | T1 |
| 22 | sentinel (같은 모양) | | 확인 / 탄약 JS | T1 |
| 24 | launcher (ammo_type 2, ammo_amount 3; direction 없음) | | 종류 확인, 탄약 JS | T1, S(서버 포탑 수와 같음) |
| 25 | spike | 스파이크 | 확인 | T1, S |
| 27 | mine | 지뢰 | 확인 | T1(건물 개수에 포함됨) |

방향 값: 0 중앙, 1 북, 2 북동, 3 동, 4 남동, 5 남, 6 남서, 7 서, 8 북서(T1: EAST → 3, WEST → 7, NORTHWEST → 8, SOUTH → 5). 북은 y가 줄어드는 쪽(규칙 문서의 방향 설명).

## `Player` (`UpdatePlayers.players.a` / `.b`)

| 번호 | 이름 | 뜻 | 상태 | 근거 |
|---|---|---|---|---|
| 1 | titanium | 쌓인 티타늄 | 확인 | G |
| 3 | resources_collected | 모은 자원 전체(티타늄 `titanium_collected`보다 크거나 같음) | JS | 관측만(결과 JSON에 없음) |
| 4 | titanium_collected | 코어에 모인 티타늄 | 확인 | G |
| 6 | communication (반복) | 팀 저장소 16칸 | 확인 | G: 쓸어 보는 봇(rush)이 슬롯 0, 1에 코어 좌표+1을 쓴 값과 같음 |
| 7 / 8 / 9 | ammo / voltium / voltium_collected | 탄약, 쌓인 볼티움, 모은 볼티움 | JS | 0이 아닌 값이 나옴. 결과 JSON에 없어 대조 못 함 |

## 해독기의 센 규칙(규칙 문서와 다른 점)

`fcode run --json`의 `a_units`·`a_buildings`는 규칙 문서(`docs/florent-docs.md:854-862`)의 정의와 **다르다**. 비교로 찾은 규칙(T1 + 56판):
- units = 일꾼 + 포탑(코어 빼고). buildings = 코어 + 컨베이어·분배기·하베스터·방벽·지뢰(포탑 빼고).
- 시험 T1(일꾼 1 + 포탑 4, 코어·분배기·지뢰·방벽): a_units = 5, a_buildings = 4와 맞음.

## 개수 (프로토에 선언된 필드 127개, 여러 곳에 쓰이는 메시지는 쓰인 곳마다 센다)

- 확인 63, JS(프로토·JS 근거만) 56, 미확인 8(`bot_fell_into_pit`와 그 안의 3개, `ResourceMove.resource_id`, `BotOutput.tled`, `Entity.core`, `Core.action_cooldown`).
- 선언되지 않은 지도 파일 필드 2개: `Map.5` 추론(대칭 종류), `Map.6` 미확인.
- 서버 판 둘(`ladder_innovex_g1`, `top_g1`)에서도 해독기가 모르는 필드(`_unknown`)는 0개였다.
