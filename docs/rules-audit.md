# 규칙 감사: 설계·코드의 규칙 주장을 규칙 문서와 엔진에 대 본 결과

작성 2026-11-19(UTC 17:40 무렵의 저장소 상태). 대상 엔진·CLI: fcode 2.6.0(`.venv/bin/fcode --version`). 규칙 문서: `docs/florent-docs.md`(1,878줄, sha256 앞 16자 `f07696514683202c`).
독립 감사다. 이 문서와 스크래치 폴더 말고는 아무것도 고치지 않았고 커밋하지 않았다.

**물음(사용자).** "룰북의 자료에서 모든 상호작용을 고려한 판단을 하는지가 중요해 보인다. 오래 작업하면 할루시네이션이 생길 수 있다. 그런 가능성이 있나? 걱정이 지나친가? 모든 상호작용을 고려한 판단이 가능하긴 한가?"

근거 표기:
- `doc:N` = `docs/florent-docs.md`의 N번째 줄.
- `gK` = 이 감사가 돌린 탐침 판(부록 A). 출력은 `SCR/out/<파일>:줄`. `SCR` = `/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/rules-audit`.
- `op:` = 운영자(봇을 만드는 에이전트)가 레포에 남긴 실험 출력. 이 감사가 다시 돌리지 않은 것은 그렇게 적었다.
- 근거가 없는 문장은 **추론** 또는 **가설**이라고 적었다. "탐침 안 함"은 엔진에서 확인하지 않은 것이다.
- 스크래치 폴더는 지워질 수 있다. 그래서 결정에 닿는 출력 줄은 이 문서에 옮겨 적었다.

---

## 0. 답

**Q1. 위험은 실제로 있나, 얼마나 큰가.** 있다. 다만 걱정한 꼴(규칙 숫자를 지어냄, cambc의 규칙이 섞임)은 **재 본 범위에서 0건**이고, 다른 꼴로 있다.

| 잰 것 | 값 | 근거 |
|---|---|---|
| 규칙에 기대는 주장(문서 7개 + 코드 3곳) | 168개(문서 127, 코드 41) | 2절, `count.py claims` |
| 규칙 문서와 맞음 | 114개(67.9%) | 같음 |
| **틀림**(규칙 문서와 어긋남 8 + 엔진이 뒤집음 2) | **10개(6.0%)** | 2-1, 2-2절에 전부 |
| 근거 없음(문서에 없고 엔진으로도 못 가림) | 5개(3.0%) | 2-3절에 전부 |
| **규칙 문서만으로는 가릴 수 없어 엔진이 필요했던 것** | **41개(24.4%)**: 엔진이 맞다고 한 것 39, 틀리다고 한 것 2 | 부록 B |
| 틀림·근거 없음 15개 가운데 지금의 결정에 닿는 것 | 5개 | 2절 표의 "무게 H" |
| 규칙 문서 자체가 엔진·맵 풀·리플레이와 다르거나 스스로 어긋나는 곳 | 19곳 | 3절 |
| 규칙 문서에 있는 상수(기본 비용, 체력, 사거리 r², 피해, 재장전)를 틀리게 적은 것 | 0개 | `D26`, `S06`, `V07`(부록 B와 `claims.py`) |
| cambc에만 있는 장치(다리, 마커, 파운드리 등)가 Florent의 규칙처럼 쓰인 곳 | 0곳 | 2-6절의 grep |

무게 H인 다섯(`R01`, `R02`, `D64`, `S04`, `V05`)을 묶으면 아래 1–3이고, 4는 규칙 문서가 틀려서 난 일이다(자세한 것은 2절과 3절).
1. **심판의 건강 점검이 "모은 티타늄 0" 또는 "건물 3 미만"이면 후보를 기각한다**(`loop/referee.py:302-305`). 코어를 부숴 이기는 봇은 둘 다에 걸린다. 레포 안에 반례가 있다: `experiments/2026-11-19-env/m6_rush.txt:7`(코어 파괴 승, 모은 티타늄 0, 건물 1). 그래서 공격만 하는 후보(`docs/design-v0.md:383`의 `core_rush` 축, `bots/_probe/rush.py` 꼴)는 **이겨도 건강 점검에서 떨어진다.** v2.0 명세는 하베스터를 먼저 짓기 때문에(`docs/strategy-v2.md:329-331`) 명세대로면 걸리지 않을 것이다(추론).
2. **"넓은 구덩이 맵(경제 맵)은 전투가 없다"**(`docs/strategy-v2.md:20,42,180`, `tools/replay/schema.md:32`)는 로컬 엔진에서 틀리다. 경제 모드·폭 4 구덩이 맵에서 센티넬이 구덩이 건너 건물을 2발에 부쉈다(g8). 경제 모드 표시(`game_mode` = 1)는 로컬 엔진에서 공격·포탑 건설·던지기를 하나도 막지 않는다(g5). v2는 그 맵에서 전투 코드(고치기 포함)를 모두 끄려 한다(`docs/strategy-v2.md:367`).
3. **진입 파일을 `Player = make_player(...)`로 둔 설계**(`docs/design-v0.md:262-263`)는 `doc:115`와 어긋났고, 서버가 업로드를 거절하고서야 드러났다(`docs/decisions.md:33`). 규칙 문서에 적혀 있던 것을 설계가 놓친 예다.
4. **규칙 문서의 맵 크기(30×30)를 믿고 좌표를 5비트로 싼 일**(`docs/decisions.md:23-24`)은 이미 한 맵의 한 자리에서 일꾼을 모두 멈추게 했다(모은 티타늄 0, `loop/mistakes.md:7`). 틀린 쪽은 규칙 문서다(3절 R1). 운영자가 찾아 고쳤고, 이 감사가 새로 찾은 것은 아니다.

**Q2. "모든 상호작용을 고려한 판단"은 가능한가.** 쌍(요소 둘 사이)까지는 가능하다. 다만 **머릿속으로는 아니고, 규칙 문서만으로도 아니다.**
- 규칙 요소 44개, 가능한 쌍 990개 가운데 규칙이 걸리는 쌍은 234개(23.6%), 전략에 닿는 쌍은 182개다(4절, `count.py pairs`).
- 그 234쌍 가운데 55쌍(23.5%)은 규칙 문서에 없거나(38) 문서가 모호하다(17). 전략에 닿는 182쌍 가운데 32쌍이 그렇다. 이 쌍들은 문서를 아무리 잘 읽어도 답이 안 나오고 엔진을 돌려야 나온다. 이 감사와 운영자의 실험을 합쳐 46개 관계를 엔진에서 봤고 9개가 남았다.
- 셋 이상의 조합(발사대 + 상대 빌더 + 내 지뢰 = 즉사, 하베스터 + 철거 + 동률 규칙 = 헐고 짓기)은 다 셀 수 없다(셋의 조합만 13,244가지). 지금까지 쓸모 있던 조합은 세어서가 아니라 **상위 팀의 기보를 해독해서** 찾았다(`docs/strategy-v2.md:19-20`).
- 그래서 판단을 붙잡아 두는 것은 기억이 아니라 장치다. 가장 싼 묶음은 5절에 있다: (1) 규칙 사실을 자료 파일 하나로(이 감사의 표가 씨앗), (2) 탐침 판을 회귀 시험으로 두고 엔진 판·규칙 문서가 바뀌면 다시 돌리기, (3) 설계 문서의 규칙 주장이 근거를 달았는지 보는 검사, (4) 건강 점검 고치기.

**걱정이 지나친가.** 반은 그렇고 반은 아니다. 운영자의 문서는 근거를 줄 번호로 달고 모르는 것을 "미확인"으로 적는 버릇이 잡혀 있어서, 지어낸 숫자는 나오지 않았다. 반대로 (가) 규칙 문서가 틀린 곳, (나) 옳은 사실에서 한 걸음 더 나간 일반화와 산수, (다) 한 파일이 아는 것을 다른 파일이 모르는 것에서는 실제로 틀렸고, 이 셋은 "더 조심해서 읽기"로는 안 줄어든다.

---

## 1. 방법

**범위(요청받은 것).** `docs/design-v0.md`, `docs/operations-v1.md`, `docs/decisions.md`, `README.md`, `tools/replay/schema.md`, `loop/mistakes.md`, `docs/strategy-v2.md`(다른 작업자가 쓰는 중이라 읽기만 했다. 498줄이던 시점), `bots/v1/`(11개 파일), `tools/replay/dissect.py`, `loop/referee.py`의 건강 점검.

**주장을 뽑은 규칙.** 표본이 아니라 위 파일을 처음부터 끝까지 읽고 뽑았다. 주장 하나 = 게임이나 플랫폼의 규칙이 이러이러하다고 말하거나(문서), 그렇다고 치고 짠(코드) 표의 한 줄·문장·코드 자리다.
- 넣은 것: 규칙 값, 규칙의 귀결로 적은 산수, 코드가 기대는 엔진 동작.
- 뺀 것: 측정 결과(승률, 시간), 설계 선택(손잡이 값), 가설이라고만 적고 규칙을 새로 말하지 않는 문장, 같은 말의 되풀이(한 번만 셌다. `loop/mistakes.md`의 세 항목은 `docs/decisions.md`와 겹쳐 따로 세지 않았다).
- 한계: 뽑는 일은 손으로 했다. 놓친 주장이 있을 수 있다. 아래 수는 "뽑은 168개 가운데"다. 목록 전체는 `SCR/claims.py`에 있고 틀림·근거 없음·엔진 필요는 이 문서에 전부 옮겼다.

**분류.**
- **맞음(C)**: 규칙 문서의 줄과 맞다.
- **틀림(X)**: 규칙 문서의 줄, 또는 그 줄에서 나오는 산수, 또는 레포 안의 다른 근거와 어긋난다.
- **근거 없음(U)**: 규칙 문서가 말하지 않거나 모호하고, 엔진으로도 가리지 못했다.
- **엔진 필요**: 규칙 문서가 말하지 않거나 모호하거나 엔진과 달라서 엔진이 판정한다. 결과를 둘로 나눴다: **엔진이 맞다고 함(EC)**, **엔진이 틀리다고 함(EX)**.
- 무게: H = 지금의 봇·심판 결정에 닿음, M = 뒤의 축에 닿음, L = 거의 안 닿음. 무게는 감사자의 판단이다(추론).

**엔진 확인.** 탐침 판 16판(허용 30판). 모두 `.venv/bin/fcode run <봇> <봇> <맵> --seed 1 --tle 10 --json`이고, 맵은 스크래치에서 만든 16×10 맵 8개다(`SCR/mkmaps.py`, 레포의 `tools/mapgen/mapcodec.py`를 읽기 전용으로 불러 씀). 봉한 채점용 맵 다섯은 열지도 돌리지도 않았다. 스크래치의 `ext/`는 열지 않았다. 명령과 결과는 부록 A.

**세는 스크립트.** `python3 -I -B SCR/count.py claims`, `… pairs`, `… lattice`. 출력은 부록 C.

---

## 2. Q1의 결과

### 2-0. 수

```
$ python3 -I -B count.py claims
total claims: 168
  consistent                 114
  contradicted                 8
  unsupported                  5
  needs engine: confirmed     39
  needs engine: refuted        2
per source (C X U EC EX | total):
  docs/design-v0.md           58   3   1  17   0 | 79
  docs/operations-v1.md       10   0   1   0   0 | 11
  docs/decisions.md            2   0   1   2   0 | 5
  README.md                    2   0   0   0   0 | 2
  tools/replay/schema.md       4   0   0   3   1 | 8
  bots/v1/                    17   1   2   9   0 | 29
  tools/replay/dissect.py      4   1   0   2   0 | 7
  loop/referee.py              3   2   0   0   0 | 5
  docs/strategy-v2.md         14   1   0   6   1 | 22
code claims: 41  doc claims: 127
relevance H among X/U/EX: 5 of 15
EC re-run by an audit probe (evidence names g<N>): 23 of 39
```

읽는 법: 열은 차례로 맞음, 틀림, 근거 없음, 엔진 맞음, 엔진 틀림.

### 2-1. 틀림 8개 (전부)

| id | 곳 | 무게 | 주장 | 근거 |
|---|---|---|---|---|
| D58 | `docs/design-v0.md:160,380` | M | H4 볼티움 칸을 배리어로 막으면 상대 Gunner·Sentinel이 '평생' 못 쏜다 | doc:1261('An enemy can destroy a barrier'); 같은 문서 docs/design-v0.md:149(30 Ti·15 봇-라운드로 치움). 가설 표시는 있음 |
| D64 | `docs/design-v0.md:262-263,272-273` | H | 진입 파일은 `Player = make_player(DEFAULT)` | doc:115('main.py must define a top-level class Player'). 서버가 거절함(docs/decisions.md:33). 코드는 고쳐졌고(bots/v1/main.py:7) 설계 문서의 줄은 그대로 |
| D77 | `docs/design-v0.md:384` | M | Sentinel 하나(9/라운드)는 '고치는 봇 둘이면 막힌다' | doc:1028(봇 하나 4/라운드 → 둘이면 8) < doc:1090(18/2라운드 = 9). 셋이어야 막힌다(산수) |
| B11 | `bots/v1/nav.py:28-33` | L | 길 찾기에서 컨베이어·스플리터가 아닌 건물은 모두 막힌다(자기 지뢰 포함) | doc:1276('bots of both teams can walk over it'); g2(r=18 자기 지뢰 위로 이동). v1은 지뢰를 안 지어 지금은 드러나지 않는다 |
| T03 | `tools/replay/dissect.py:303` | M | '컨베이어가 무엇을 받는지(앞·옆·뒤 규칙)는 규칙 문서에 없다' | doc:1167(세 쪽에서 받음), doc:1179(스플리터는 뒤에서만), doc:1701-1702. 같은 레포의 docs/design-v0.md:87은 이 줄을 인용한다 |
| R01 | `loop/referee.py:302-303` | H | 건강 점검: 모은 티타늄 0이면 결함으로 기각 | doc:811(코어를 부수면 이긴다: 티타늄 배달은 조건이 아님). 반례가 레포에 있다: experiments/2026-11-19-env/m6_rush.txt:7(A가 core_destroyed로 이김, a_titanium_collected 0) |
| R02 | `loop/referee.py:304-305` | H | 건강 점검: 건물 3 미만이면 결함으로 기각 | 결과 JSON의 buildings는 포탑을 뺀다(tools/replay/schema.md:92; g4). 같은 반례(m6_rush.txt:7, a_buildings 1, 승) |
| V08 | `docs/strategy-v2.md:138` | L | 발사대가 던질 수 있는 칸 82개 | r² ≤ 26인 칸은 맵에 안 잘리면 88개다(count.py lattice). 82는 그 시험의 자리에서 맵에 잘린 수(op: rules_probe_mine.stderr.txt:13); g4에서는 78 |

덧붙임.
- `R01`·`R02`가 가장 무겁다(루프가 받아들일 수 있는 후보의 범위를 조용히 좁힌다). 점검은 "일꾼이 멈춘 봇"을 잡으려고 만든 것이고(`loop/mistakes.md:7`) 그 목적에는 맞는다. 틀린 것은 그 조건이 "이긴 판"을 가리지 않는다는 점이다(`loop/backends.py:144-147`은 승자를 읽지 않는다).
- `D64`는 코드가 이미 고쳐졌다. 남은 것은 설계 문서의 낡은 줄이다(2-5절).
- `D58`은 원문이 가설로 표시했다. `V08`은 결정에 안 닿는다.
- `T03`은 같은 레포의 `docs/design-v0.md:87`이 인용하는 줄(`doc:1167`)을 다른 파일이 "문서에 없다"고 적은 것이다. 지식이 파일 사이를 못 건넌 예다.

### 2-2. 엔진이 뒤집은 것 2개 (전부)

| id | 곳 | 무게 | 주장 | 근거 |
|---|---|---|---|---|
| S04 | `tools/replay/schema.md:32` | H | game_mode 1 = 경제: 전투 없음 | 규칙 문서에 game mode가 없다(grep 0건). 근거는 시각화 도구 안 proto의 주석뿐 → 엔진: g5(game_mode=1에서 빌더가 상대 코어를 침 500→494, Launcher가 폭 2 구덩이 너머로 던짐, 포탑 can_build True), g8(Sentinel이 폭 4 구덩이 너머 건물을 부숨) |
| V05 | `docs/strategy-v2.md:20,42,180,219,367` | H | 넓은 구덩이 맵(pit_crossable 거짓)은 전투가 없다 → ECO에서는 전투 코드를 모두 끈다 | doc:843(사격은 사거리가 되면 건넌다) + 센티넬 직선 5칸(g3) → g8: 경제 모드·폭 4 구덩이에서 센티넬이 건너편 첫 칸의 건물을 2발에 부숨. 원문도 docs/strategy-v2.md:469에서 '미확인'으로 적었다 |

- 두 주장은 같은 뿌리다. 운영자도 의심은 적어 두었다(`tools/replay/schema.md:32`의 "뜻은 JS", `docs/strategy-v2.md:469`의 "미확인"). 그런데 같은 문서의 요약과 설계 절에서는 사실처럼 썼다(`docs/strategy-v2.md:20,42,180,367`).
- 닿는 범위(산수): 센티넬은 직선 5칸이다(g3, `SCR/out/g3_m3.txt:39`). 구덩이 가에 붙여 지으면 폭 w인 구덩이 건너 (5 − w)칸까지 닿는다. 풀의 `oresund`는 폭 4라서(`tools/replay/schema.md:33`) 건너편 첫 줄 1칸, `inari`는 폭 6이라서(`tools/mapgen/gen_bank.py:17`) 0칸이다. 그러니 뚫리는 곳은 "폭 4 이하인 구덩이의 가장자리 줄"로 좁다. 서버 엔진에서도 같은지는 탐침 안 함(로컬만 봤다).

### 2-3. 근거 없음 5개 (전부)

| id | 곳 | 무게 | 주장 | 근거 |
|---|---|---|---|---|
| D65 | `docs/design-v0.md:278` | L | os.environ·파일 입출력·time은 서버에서 막히거나 얼어 있을 수 있다 | 문서에 없음. 원문도 '미확인' |
| O11 | `docs/operations-v1.md:179` | L | 스케줄러가 도는 때를 래더 경기 시각에서 어림해 그 직후에 바꾸면 후보의 레이팅 경기를 줄일 수 있다 | doc:189는 주기만 말한다. 원문도 '어림, 미확인' |
| K05 | `docs/decisions.md:26` | M | 좌표 6비트(한 변 63까지)면 지금 풀에는 충분하다 | 문서의 상한(doc:817)이 이미 틀렸고 진짜 상한은 어디에도 없다. 원문도 '미해결' |
| B02 | `bots/v1/comms.py:28-31` | M | 좌표 6비트(0..63)면 충분하다 | K05와 같음: 상한의 근거가 없다 |
| B10 | `bots/v1/mapmem.py:51,114-128` | M | 대칭 후보는 회전·좌우 반사·상하 반사 셋뿐 | doc:1668('by reflection or rotation')은 종류를 세지 않는다. 맵 편집기의 대칭 값 셋(tools/mapgen/mapcodec.py:4)은 추론(tools/replay/schema.md:34) |

### 2-4. 엔진이 필요했던 것

39개가 엔진에서 맞다고 나왔다. 23개는 이 감사가 탐침으로 다시 봤고 16개는 운영자의 실험 출력만 근거다(부록 B에 전부). 눈여겨볼 것:
- `B12`: 코드는 "코어에 붙은 하베스터는 컨베이어 없이 배달된다"에 기대는데(`bots/v1/builder.py:283-284,330-331`) 설계 문서는 그것을 "미확인"으로 적어 두었다(`docs/design-v0.md:127`). 엔진에서는 맞았다(g1: 붙으면 모은 티타늄 2500, 대각이면 0. `SCR/out/g1_m1.txt:128`). **확인 안 된 것에 코드가 먼저 기댄** 예다. 결과가 맞았을 뿐이다.
- `K03`: "상대 컨베이어가 우리 하베스터 출력의 절반을 가져간다"는 원문이 추정이라고 적은 것인데 엔진에서 그대로 나왔다(g6: 1230 대 1260, `SCR/out/g6_m1.txt:25`).

**설계 문서가 열어 둔 물음 가운데 이번 탐침으로 가려진 것.**

| 물음 | 답(로컬 fcode 2.6.0) | 근거 |
|---|---|---|
| Sentinel의 선이 선 위의 모든 표적을 맞히나(`docs/design-v0.md:124`, `docs/strategy-v2.md:468`) | 아니다. `fire(t)`로 고른 칸 하나만 맞는다. 앞의 자기 방벽과 뒤의 상대 빌더는 그대로였다 | g3 `SCR/out/g3_m3.txt:48-50` |
| Gunner·Sentinel이 아군을 맞히나(`docs/design-v0.md:125`) | 맞힌다. Gunner의 첫 표적이 자기 컨베이어였고 20→13→6. Sentinel이 자기 방벽을 2발에 없앰 | g3 `:110-112`, g7 `SCR/out/g7_m3.txt:18-20` |
| 붙은 건물이 없을 때 하베스터의 첫 묶음(`docs/design-v0.md:126`) | 기다린다. 라운드 8에 지은 하베스터가 라운드 10에 놓인 컨베이어에 그 라운드 끝에 묶음을 넣었다(4라운드 주기인 12가 아님) | g1 `SCR/out/g1_m1.txt:43,48,50` |
| 하베스터가 코어에 붙으면 바로 배달되나(`docs/design-v0.md:127`) | 동서남북으로 붙으면 된다. 대각은 안 된다 | g1 `:27,29,128` |
| 상대 하베스터 옆 내 컨베이어의 몫(`docs/design-v0.md:128`) | 반씩, 끝까지 | g6 `SCR/out/g6_m1.txt:25` |
| 내 묶음이 든 컨베이어를 허물면 환급되나(`docs/design-v0.md:129`) | 안 된다(376→376). `doc:1204`와 다르다 | g2 `SCR/out/g2_m2.txt:20` |
| 봇이 선 칸에 건물을 지을 수 있나(`docs/design-v0.md:130`) | 컨베이어만 된다. 상대 봇이 선 칸에도 된다. 방벽·지뢰·포탑은 안 된다 | g2 `:29,32` |
| 둘째 동률 규칙이 세는 하베스터(`docs/design-v0.md:173`) | 잇지 않은 것도, 볼티움 것도 센다 | g2 `:47`, g3 `SCR/out/g3_m3.txt:168` |
| `pit_crossable()`이 거짓이면 전투가 없나(`docs/strategy-v2.md:469`) | 아니다(2-2절) | g8 `SCR/out/g8_m3ecopit4.txt:17-19` |
| 상대 빌더를 내 지뢰로 던지면(`docs/strategy-v2.md:472`) | 죽는다 | g4 `SCR/out/g4_m3.txt:81,84` |

**어느 문서에도 없던 엔진 사실(탐침에서 새로 나온 것).**

| 사실 | 근거 | 닿는 곳 |
|---|---|---|
| **코어의 `run()`에서 예외가 새면 그 자리에서 진다**(6라운드에 `core_destroyed`) | g10 `SCR/out/g10_m3.txt:14` | `doc:878`은 "그 유닛을 없앤다"만 말한다. `bots/v1/botcore.py:35-37`의 바깥 `except Exception`이 판 전체를 지킨다. 후보가 이 틀을 건드리면 안 된다 |
| 발사대에 `can_fire()`를 부르면 거짓이 아니라 `GameError`가 난다 | g4 `SCR/out/g4_m3.txt:43` | 포탑 공통 코드가 종류를 안 가리고 `can_fire`를 부르면 발사대가 죽는다(바깥 `except`가 없으면) |
| 센티넬의 `can_fire(t)`는 빈 칸에도 참이고, 쏘면 탄약 10이 그냥 나간다 | g3 `:47,59-61` | v2의 센티넬 턴은 칸에 무엇이 있는지 직접 봐야 한다 |
| 빌더의 공격도 자기 건물을 깎는다(자기 방벽 30→28) | g2 `:44` | 지뢰 탐지용 `can_fire`(`docs/strategy-v2.md:297`)는 `is_tile_empty`와 같이 봐야 한다(원문도 그렇게 적었다) |
| 발사대는 5칸 떨어진 곳에서 빌더를 상대 코어에 붙은 칸(r² 26)에 내려놓고, 매 라운드 던질 수 있다. 던져진 빌더는 차례가 발사대 뒤면 그 라운드에 바로 행동한다 | g4 `:30,53,58,74` | 1위 팀의 개막(`docs/strategy-v2.md:59`)의 바탕 |
| 광석 칸에는 어떤 건물이든 지을 수 있다(컨베이어, 지뢰, 포탑 포함) | g1 `:44` | 광석 막기는 방벽(3 Ti)만이 아니다 |
| 시야는 벽에 안 막힌다(벽 뒤 칸 `is_in_vision` 참, 보이는 칸 48 = 기하로 센 48) | g2 `:12-14` | `doc:819`의 "line-of-sight"는 감지에는 해당이 없다 |
| 리플레이에 예외의 traceback이 없다(`doc:878`은 있다고 한다) | g10(리플레이에서 `RuntimeError` grep 0건) | 서버 판에서 유닛이 예외로 죽었는지는 리플레이로 직접 못 본다 |

### 2-5. 빠진 상호작용과 낡은 문장 (분류 수에는 넣지 않음)

틀린 말은 아니지만 규칙의 한쪽만 본 곳:
- `docs/design-v0.md:151`(S5 "코어 방어는 싸다"): 고치는 봇과 때리는 봇만 센다. 발사대가 어느 팀 빌더든 집어 던진다는 것(`doc:1100-1102`)이 빠졌다. 고치는 빌더는 던져질 수 있고 때리는 빌더는 걷지 않고 온다(g4). 같은 문서의 "도착 10–40라운드" 모형(`docs/design-v0.md:143`)도 걷는 것만 센다.
- `docs/strategy-v2.md:307`: 거너 자리를 "사이에 건물이 없는 칸"으로 고른다. 빌더도 선을 막고 표적이 된다(`doc:1082`). 자기 빌더가 그 줄에 서면 그 빌더가 첫 표적이 된다(g3에서 자기 건물이 그랬다. 자기 빌더는 탐침 안 함).
- `docs/strategy-v2.md:322`: 살아 있는 빌더 수를 `get_unit_count()`에서 포탑 수를 빼서 센다. 그 수에는 코어가 들어 있다(`doc:939`, `doc:1757`). 코어를 안 빼면 하나 많다.

낡은 문장(코드는 바뀌었는데 문서가 그대로이고, 새 문서가 그것을 다시 인용한 곳):
- `docs/design-v0.md:213` "모든 좌표는 5비트" ↔ 지금 코드는 6비트(`bots/v1/comms.py:28-31`). 그런데 `docs/strategy-v2.md:238`이 v1을 "좌표 5비트(0–31)"로 적는다.
- `docs/design-v0.md:262-263`의 진입 파일 꼴 ↔ `bots/v1/main.py:7`.
오래 작업할 때의 위험은 이 꼴로 먼저 나타난다: 지어내는 것이 아니라 **낡은 문장을 옳은 근거처럼 다시 쓰는 것**이다.

### 2-6. cambc 유입

- 감사한 파일에서 cambc에만 있는 장치 낱말을 찾았다.

```
$ grep -n -i -E "axionite|foundry|breach|bridge|armou?red|marker|refined|3x3|3×3|도로|다리|마커|파운드리|장갑" docs/design-v0.md docs/operations-v1.md docs/decisions.md README.md tools/replay/schema.md loop/mistakes.md docs/strategy-v2.md bots/v1/*.py tools/replay/dissect.py loop/referee.py
```
11줄이 걸렸다. 규칙을 말하는 것은 `docs/strategy-v2.md:192` 하나이고("도로 뿌리기, 마커, 다리, 장갑 컨베이어, 파운드리 … 없다"), 그 줄은 "Florent에는 없다"고 옳게 적었다(규칙 문서에 `axionite|foundry|breach|bridge|armou?red|refined`는 0건). `tools/replay/schema.md:44`는 시각화 코드의 3×3 창을 적은 줄이다. 나머지 9줄은 "사다리", "기다리는", "Cambridge"처럼 글자만 겹쳤다.
- 통로는 열려 있다. `docs/strategy-v2.md:182-192`는 cambc 우승 팀의 사후 기록에서 아이디어를 가져오면서 "서는 것/안 서는 것"을 줄마다 갈랐다. 지금은 잘 갈랐다. 그리고 설치된 도구에 조상 게임의 흔적이 남아 있다: 리플레이 패키지 이름이 `battlecode`이고(`tools/replay/schema.md:3`), 시각화 코드는 코어 둘레를 3×3 창으로 본다(`tools/replay/schema.md:44`. 이 게임의 코어는 2×2다, `doc:897`). 도구의 코드나 주석에서 규칙을 읽으면 틀린 것을 들여올 수 있다. 2-2절의 `game_mode` 주석이 바로 그 예다.

---

## 3. 규칙 문서가 엔진·맵 풀·리플레이와 다르거나 스스로 어긋나는 곳

"규칙 문서에 맞는가"만 봐서는 안 되는 까닭이다. 19곳.

| # | 규칙 문서 | 실제 | 근거 |
|---|---|---|---|
| R1 | 맵은 8×8–30×30(`doc:817`, `doc:1384`) | 풀에 44×24가 있다(저장 38×24 + 구덩이 6) | `docs/decisions.md:24`, `tools/mapgen/gen_bank.py:16-17` |
| R2 | 새 빌더는 뽑힌 라운드에 활동한다(`doc:913`) | 다음 라운드에 처음 돈다 | g1 `SCR/out/g1_m1.txt:11,26`; op: `experiments/2026-11-19-env/m13_sandbox.txt:3,8` |
| R3 | 벽은 "line-of-sight"를 막는다(`doc:819`) | 감지 API는 벽 뒤를 본다 | g2 `SCR/out/g2_m2.txt:12-14` |
| R4 | 상대는 지뢰를 "never sense"(`doc:1278`) | `can_fire` 참 + `can_build_*` 거짓으로 드러난다. 공격 3번에 없어진다 | g9 `SCR/out/g9_m2.txt:7-13`; op: `experiments/2026-11-19-top5-anatomy/rules_probe_mine.stderr.txt:15` |
| R5 | 공유 칸은 "any non-negative integer"(`doc:1589`) | u32. 2³²은 `OverflowError` | op: `experiments/2026-11-19-env/m5_rules.txt:409-411`; `fcode/_types.py:713` |
| R6 | 컨베이어를 허물면 싣고 있던 자원이 잔고로 돌아온다(`doc:1204`) | 안 돌아온다 | g2 `:20`; op: `m5_rules.txt:314-316` |
| R7 | `get_scale_percent()`는 아무것도 안 지었을 때 1.0(`doc:1337`). 같은 문서의 다른 줄은 "percentage"(`doc:1755`) | 100.0 | g1 `:2` |
| R8 | 유닛·건물의 정의(`doc:854-862`) | 결과 JSON의 `a_units`는 코어를 빼고 `a_buildings`는 포탑을 뺀다 | `tools/replay/schema.md:91-93`; g1 `:128`, g4 `:84` |
| R9 | 예외가 새면 "그 유닛"을 없앤다(`doc:878`) | 코어면 판이 끝난다(패) | g10 `SCR/out/g10_m3.txt:14` |
| R10 | traceback을 리플레이에 남긴다(`doc:878`) | 리플레이에 없다(stderr에만) | g10 리플레이 grep 0건 |
| R11 | 코어의 뽑는 반경 r² 2(`doc:897`) 대 "action radius sqrt(8)"(`doc:1689`, `doc:1699`) | 거리는 발자국에서 잰다. `get_nearby_tiles(2)`는 4×4의 16칸, `can_spawn`은 둘레 12칸 | g1 `:5,8` |
| R12 | 비용 배율이 "that category"를 지을수록 오른다(`doc:1688`) 대 팀 전체(`doc:1334`) | 팀 전체다(빌더 둘 뒤 하베스터 28 = floor(20 × 1.40)) | g1 `:27` |
| R13 | `build_*`의 반환이 `None`(`doc:1426`) 대 `int`(`doc:1775`) | id를 돌려준다 | g1 `:27`("returned=153334590") |
| R14 | `EntityType` 표에 `MINE`이 없고(`doc:1495`) `Environment` 표에 `VOID`가 없다(`doc:1507`). 아래 목록에는 있다(`doc:1821-1822`) | 둘 다 있다 | `fcode/_types.py:42,131` |
| R15 | 게임 모드라는 말이 없다(grep 0건) | 맵 파일과 리플레이에 `game_mode`가 있고 풀의 구덩이 맵 둘이 1이다. 로컬 엔진은 그 값으로 아무것도 막지 않는다 | `tools/replay/schema.md:32`, `tools/mapgen/gen_bank.py:16`; g5, g8 |
| R16 | `can_*`로 먼저 확인하면 된다(`doc:1825`) | 발사대의 `can_fire`는 `GameError`를 낸다 | g4 `:43` |
| R17 | `can_fire`는 "쏠 수 있는지"(`doc:1430`) | 센티넬은 빈 칸에도 참이고 쏘면 탄약이 나간다 | g3 `:47,59-61` |
| R18 | 첫 동률 규칙이 "titanium collected"(`doc:21`, `doc:813`) 대 "delivered to core"(`doc:1676`) | 배달된 것만 센다. 수동 수입은 안 센다 | g1 `:128`; op: `m5_rules.txt:481` |
| R19 | 네 줄이 `<` 뒤에서 잘려 있다(`doc:921`, `doc:1690`, `doc:1692`, `doc:1751`) | - | `docs/design-v0.md:131`이 먼저 적었다 |

덧: 설치된 형 설명(`fcode/_types.py:369-372`)은 "아군 코어 칸은 지나갈 수 있다"고 적지만 엔진은 거짓을 돌려준다(g1 `:35`). 여기서는 규칙 문서(`doc:982`)가 맞다. 즉 **문서, 형 설명, 엔진 셋이 서로 다를 수 있고 판정은 엔진이 한다.**

R4는 따로 적어 둔다. v2의 지뢰 보기(`docs/strategy-v2.md:297`)는 규칙 문서가 "안 보인다"고 한 것을 엔진이 흘리는 데에 기댄다. 엔진이 고쳐지면 조용히 사라질 수 있는 사실이다(가설). 서버에서도 같다는 근거는 간접뿐이다(`docs/strategy-v2.md:152`).

---

## 4. Q2: 요소와 상호작용 행렬

### 4-1. 요소 44개

| 묶음 | 수 | 요소 |
|---|---|---|
| 개체 | 11 | `CORE`, `BOT`(빌더), `GUN`, `SEN`, `LAU`, `SPK`, `CNV`(컨베이어), `SPL`, `HAR`, `BAR`, `MIN` (`doc:1821`) |
| 지형 | 5 | `T_EMPTY`, `T_WALL`, `T_ORE_TI`, `T_ORE_V`, `T_VOID` (`doc:1822`) |
| 자원 | 4 | `R_TI`(잔고), `R_VOLT`, `R_AMMO`, `R_STACK`(운반 중인 묶음) (`doc:1683-1684`) |
| 행동 | 11 | 이동, 짓기, 때리기, 고치기, 허물기, 자폭, 뽑기, 탄약 변환, 포탑 사격, 돌리기, 던지기 (`doc:1711`, `doc:1430`) |
| 틀·한계 | 13 | 비용 배율, 행동 쿨다운, 이동 쿨다운, 시야·감지, 공유 16칸, 턴 순서, 유닛 상한 50, CPU 10 ms, 새는 예외, 코어 파괴 승, 동률 규칙, 수동 수입, 맵(크기·대칭·구덩이) (`doc:1384`, `doc:1687-1693`) |

알갱이의 크기는 감사자가 정했다(추론). 더 잘게 나누면(예: 포탑 방향 8가지, 자리 A/B) 수가 는다.

### 4-2. 쌍의 수

```
$ python3 -I -B count.py pairs
elements: 44 {'entity': 11, 'terrain': 5, 'resource': 4, 'action': 11, 'system': 13}
possible unordered pairs incl. self-pairs: 990  without self-pairs: 946
relation lines: 147  relations after expansion: 270
  relations S: 215
  relations A: 17
  relations N: 38
non-empty pairs: 234 = 23.6% of 990
  pairs fully stated                             179   strategy-bearing 150
  pairs has an ambiguous aspect                   17   strategy-bearing  14
  pairs has an unstated aspect (none ambiguous)   38   strategy-bearing  18
strategy-bearing pairs: 182  of them not fully stated: 32
pairs per category block: {('action', 'entity'): 12, ('action', 'resource'): 10, ('action', 'system'): 21, ('action', 'terrain'): 2, ('entity', 'entity'): 55, ('entity', 'resource'): 20, ('entity', 'system'): 56, ('entity', 'terrain'): 34, ('resource', 'resource'): 4, ('resource', 'system'): 6, ('system', 'system'): 10, ('system', 'terrain'): 4}
relations A or N: 55  of them with an engine observation (gN or operator): 46  still unprobed: 9
```

- 관계 한 줄 = 두 요소 사이에 규칙이 하나 걸린 것. 목록은 `SCR/pairs.py`(147줄, 묶음을 풀면 270개). 한 쌍에 관계가 여럿일 수 있다.
- 상태: **S** 규칙 문서에 적혀 있다, **A** 문서가 모호하거나 문서끼리 어긋난다, **N** 문서에 없다(엔진에서 봤거나 아직 모른다). 쌍의 상태는 그 쌍의 관계 가운데 가장 나쁜 것이다.
- "전략에 닿는다"는 감사자의 판단이다(추론). 뺀 것은 장부성 관계(예: 포탑은 자원을 안 받는다)와 꾸밈이다.
- 이 표는 규칙 문서에서 손으로 뽑았다. 빠진 관계가 있을 수 있다. 234는 하한으로 읽는다.

### 4-3. 문서에 없거나 모호한 관계 55개 (묶음을 풀기 전 41줄, 전부)

| A | B | 상태 | 문서 줄 | 전략 | 내용 |
|---|---|---|---|---|---|
| CORE | BOT | A | 913 | Y | "active in the same round" vs first run the next round (g1) |
| CORE | CNV | A | 1693 | Y | resources pushed into the opposing core: who is credited is not stated (not probed) |
| CORE | HAR | A | 1223 | Y | harvester beside the core: direct delivery not stated (g1: yes, orthogonal only) |
| CORE | SPL | N | - | N | splitter output into a core (not stated, not probed) |
| BOT | SEN | A | 1092 | Y | "never blocked by units": whether units on the line are hit is not stated (g3: only the target tile) |
| BOT | CNV | N | - | Y | a conveyor (and only a conveyor) can be built under a bot of either team (g2) |
| GUN | CNV | N | - | Y | a gunner damages its own team's building on the line (g3) |
| GUN | MIN | N | - | N | whether a mine blocks or is targetable by a gunner (not stated, not probed) |
| SEN | BAR | N | - | Y | only the target tile is hit; an own building is damaged if targeted (g3, g7) |
| SEN | MIN | N | - | N | sentinel against a mine (not stated, not probed) |
| SPK | MIN | N | - | Y | a spike strike clears enemy mines around it (operator probe) |
| HAR | CNV | A | 1693 | Y | an enemy conveyor beside a harvester receives its stacks; the share is not stated (g6: half) |
| HAR | SPL | A | 1179,1223 | N | a splitter accepts from the back only: a harvester must sit behind it (implied, not probed) |
| HAR | BAR | N | - | N | a non-accepting neighbour does not consume output (operator m5) |
| HAR | HAR | N | - | N | harvester beside harvester (not stated, not probed) |
| {BAR,CNV,MIN} | {T_ORE_TI,T_ORE_V} | N | - | Y | other cheap buildings may occupy an ore tile and deny the harvester (operator m5, g1) |
| {GUN,SEN,LAU,SPK,SPL} | {T_ORE_TI,T_ORE_V} | N | - | N | turrets and splitters may also stand on ore (g1) |
| LAU | T_WALL | N | - | N | throwing over walls (not stated, not probed) |
| S_VISION | T_WALL | A | 819 | Y | "blocks line-of-sight", yet sensing sees through walls (g2) |
| S_VISION | BAR | A | 1259 | N | "Blocks LOS: Yes": effect on sensing undefined (not probed) |
| S_VISION | HAR | A | 1219 | N | "Blocks LOS: No": same (not probed) |
| S_VISION | MIN | A | 1278 | Y | hidden from sensing, but can_fire / can_build_* reveal it (g9) |
| S_VISION | S_EXC | N | - | Y | asking about an unseen tile raises GameError (operator m13) |
| R_VOLT | S_TIEBREAK | N | - | Y | a voltium harvester counts in "most harvesters"; voltium is not "collected" (g3) |
| R_AMMO | A_FIRE | N | - | Y | a sentinel may fire at an empty tile and still spends ammo (g3) |
| R_STACK | A_DESTROY | A | 1204 | Y | "returns resources in transit" vs no refund (g2, operator m5) |
| A_LAUNCH | S_ORDER | N | - | Y | a thrown bot keeps its turn: it acts the same round if it runs after the launcher (g4) |
| A_ATTACK | BAR | N | - | N | a builder attack also damages its own team's building (g2) |
| A_HEAL | CORE | N | - | N | can_heal is false on a full-health core (operator probe) |
| A_FIRE | LAU | N | - | Y | can_fire on a launcher raises GameError instead of returning false (g4) |
| S_SCALE | A_BUILD | A | 1334,1688,1337,1755 | Y | team-wide vs "of that category"; 1.0 vs percentage (g1: team-wide, 100.0) |
| S_SCALE | A_ATTACK | N | - | N | action costs are not scaled (g2: 2 Ti at 162%) |
| S_STORE | S_ORDER | N | - | Y | two writes to one slot in a round: the later unit wins (operator m5) |
| S_STORE | S_EXC | A | 1589 | Y | "any non-negative integer" vs u32: 2^32 raises OverflowError, not GameError (operator m5) |
| S_CPU | S_EXC | N | - | Y | a time cut is not catchable with except Exception (operator m13) |
| S_EXC | CORE | A | 878 | Y | "removes that unit": for the core the game ends as a loss (g10) |
| S_EXC | S_WINCORE | N | - | Y | same: core_destroyed is reported after a core exception (g10) |
| S_TIEBREAK | HAR | A | 813 | Y | "most harvesters": which harvesters count is not stated (g2, g3: all of them) |
| S_TIEBREAK | S_PASSIVE | A | 21,1676 | Y | "collected" vs "delivered to core": passive income is not counted (g1) |
| S_MAP | T_VOID | A | 817,829,1462 | Y | a pit widens the map past the documented 30 (pool: 44 wide; g5 16 -> 18) |
| S_PASSIVE | S_ORDER | N | - | N | passive income arrives at rounds divisible by 4 (g1) |

### 4-4. 판단: 에이전트가 이것을 오래 들고 있을 수 있나

1. **쌍의 수는 작다.** 234쌍, 관계 270개는 파일 하나에 들어가고 스크립트가 센다. "가능한가"의 답은 가능하다.
2. **기억으로는 안 된다는 근거가 이 감사에 있다.**
   - 같은 날, 같은 레포 안에서 한 파일은 `doc:1167`을 인용하고(`docs/design-v0.md:87`) 다른 파일은 그 규칙이 문서에 없다고 적었다(`tools/replay/dissect.py:303`).
   - 레포 안에 반례(`m6_rush.txt:7`)가 있는데 심판의 점검은 그 경우를 기각하게 짜였다(`R01`).
   - 코드는 6비트로 바뀌었는데 새 설계 문서가 5비트라고 적었다(2-5절).
   - 설계 문서가 "미확인"이라고 적은 것에 코드가 기댔다(`B12`).
   넷 다 지어낸 것이 아니라 **아는 것이 제자리에 없었던 것**이다. 작업이 길어지고 작업자가 늘수록(지금도 둘 이상이다) 이 꼴이 는다(가설: 근거는 위 네 건뿐이다).
3. **규칙 문서만으로도 안 된다.** 주장의 24.4%가 엔진이 있어야 가려졌고(2-0절), 쌍의 23.5%가 문서에 없거나 모호하고(4-2절), 문서 자체가 19곳에서 실제와 다르다(3절). "문서를 다 고려한 판단"은 틀린 문서를 충실히 따르는 판단일 수 있다. R1(맵 크기)이 그랬다.
4. **셋 이상의 조합은 세어서 덮을 수 없다.** 덮는 길은 둘이다: 설계가 어떤 조합에 기댈 때 그 조합을 탐침으로 한 판 돌려 보는 것(이 감사의 g4, g8이 그런 판이다), 그리고 잘하는 팀의 기보를 읽는 것(헐고 짓기와 지뢰 보기는 그렇게 찾았다, `docs/strategy-v2.md:19-20`).
5. **운영자의 지금 버릇은 좋은 바탕이다.** 표의 줄마다 `doc:N`이나 실험 파일을 달고, 모르는 것을 "미확인"으로 남긴다. 틀림 10개 가운데 3개(`D58`, `S04`, `V05`)는 원문이 스스로 의심을 적어 두었다. 이 버릇이 있어서 아래 장치가 싸다.

---

## 5. 무엇이 판단을 붙잡아 두나

### 5-1. 장치별 비용과 잡는 실패

비용은 감사자의 어림이다(추론). 판당 시간은 `docs/design-v0.md:112`(한 판 4.6–9.3초)에서 왔다.

| # | 장치 | 한 번 드는 것 | 굴리는 데 드는 것 | 잡는 실패(이 감사의 예) | 못 잡는 것 |
|---|---|---|---|---|---|
| M1 | **규칙 장부**: 규칙 사실 한 줄에 id, `doc:N`, 엔진 상태(탐침 id 또는 "탐침 안 함"), "문서와 엔진이 다름" 표시. 자료 파일(`rules/register.jsonl` 같은 것) 하나 | 1–2시간(씨앗: `SCR/pairs.py` 147줄 + 3절 19줄 + 부록 B) | 새 사실을 쓸 때 한 줄 | 파일끼리 어긋남(`T03`), 미확인에 기댐(`B12`), 문서가 틀린 곳을 다시 믿음(R1, R6) | 장부에 없는 조합 |
| M2 | **탐침을 회귀 시험으로**: `SCR/px/`의 시나리오 10개와 맵 8개를 레포로 옮기고, 부록 A의 결과 줄을 기대값으로 건다 | 반나절(로그를 단언문으로 바꾸는 일) | 16판 ≈ 1–3분. 엔진 판이나 규칙 문서가 바뀔 때, 출시 평가 전 | 엔진이 바뀌어 조용히 달라지는 규칙(R4 지뢰 보기, 헐고 짓기, 코어에 붙은 하베스터, 구덩이 너머 사격) | 서버 엔진이 로컬과 다른 것(M5) |
| M3 | **인용 검사**: 설계 문서의 규칙 표 줄에 `doc:N`·실험 파일·"미확인"·"가설" 가운데 하나가 있는지, `doc:N`의 줄이 있는지, 장부가 "다름"으로 표시한 줄을 인용했는지 보는 스크립트 | 50–100줄 스크립트 | 커밋 전 또는 심판의 첫 단계에서 1초 | 근거 없는 주장, 줄 번호 어긋남(`V14`의 `doc:1074`, `D35`), 틀린 문서 줄을 근거로 씀 | 근거는 달았지만 산수가 틀린 것(`D77`) |
| M4 | **시대 표시**: `fcode --version`과 규칙 문서의 sha256을 루프 상태에 적고, 달라지면 M2를 돌리고 `doc:N` 인용을 다시 본다 | 10줄 | 0 | 규칙 문서가 갱신돼 모든 줄 번호가 밀리는 것, 엔진 갱신 | - |
| M5 | **서버 대조 한 번**: 탐침 봇을 풀의 맵(봉하지 않은 것)에서 `fcode match test`로 돌리고 리플레이의 `stdout`으로 같은 줄을 읽는다(`doc:469-479`, `doc:1815`) | 탐침 봇을 풀 맵 좌표에 맞추는 일 1–2시간 | 시대마다 서버 시험 1번(20분에 5번 가운데) | 서버 엔진 ≠ 로컬(`docs/strategy-v2.md:464`가 모른다고 적은 것) | 서버 시험이 래더와 다른 설정일 경우 |
| M6 | **행렬을 점검표로**: 새 요소를 쓰는 설계(예: 발사대)를 쓸 때 그 요소의 행(많아야 43쌍)을 뽑아 본다. M1에서 스크립트로 나온다 | 0(M1의 부산물) | 설계마다 몇 분 | 빠진 상호작용(2-5절의 S5, 거너 자리, 유닛 수) | 셋 이상의 조합 |
| M7 | **독립 감사**(이 문서 같은 것) | - | 큰 설계 문서 하나에 에이전트 한 번, 탐침 10–20판 | 스스로는 못 보는 것(`R01`·`R02`, `V05`) | 감사자가 놓친 것 |
| M8 | 규칙 전체를 흉내 내는 자체 시뮬레이터, 셋 이상의 조합 행렬 | 며칠 | 엔진이 바뀔 때마다 다시 | - | 권하지 않는다: 엔진이 이미 있고 판당 몇 초다 |

### 5-2. 권고: 가장 싼 묶음

1. **지금 바로(장치가 아니라 고침): 건강 점검.** `loop/referee.py:302-305`의 두 조건을 "그 판을 이겼으면 기각하지 않는다"로 좁힌다(예: `win_condition`이 `core_destroyed`이고 승자가 후보면 통과). 공격만 하는 후보를 축에 올리기 전에 해야 한다. 근거: `R01`, `R02`.
2. **M2 + M4.** 규칙을 "읽은 것"에서 "돌려 본 것"으로 바꾸는 유일한 장치다. 24.4%와 19곳이 이것 없이는 안 잡힌다. v2가 R4(지뢰 보기)와 헐고 짓기에 기대므로 엔진 갱신 때 가장 먼저 깨질 곳이 여기다.
3. **M1(작게).** 따로 긴 문서를 만들지 말고 M2의 기대값 파일과 3절의 표를 자료 파일 하나로 둔다. 규칙을 말할 때는 그 파일의 id를 단다.
4. **M3.** 운영자가 이미 `doc:N`을 다는 버릇이 있어서 거의 공짜다.
5. **M5는 한 번.** v2가 서버에서 처음 뛰기 전에. 지뢰 보기와 경제 맵의 구덩이 너머 사격을 서버에서 확인하는 데 쓴다.
6. **M6·M7은 큰 설계 문서를 확정할 때만.** 매 주기에 돌릴 일이 아니다.

하지 않아도 되는 것: 요소 셋 이상의 행렬, 자체 시뮬레이터, 주기마다의 전체 감사. "규칙을 외우는 프롬프트를 길게 넣기"도 권하지 않는다. 이 감사에서 틀린 10개는 규칙을 몰라서가 아니라 제자리에서 다시 확인하지 않아서 났다(4-4절의 2번).

### 5-3. 이번 탐침이 v2 설계에 바로 주는 것 (사실만, 판단은 운영자의 몫)

- ECO 판정(`pit_crossable()` 거짓)인 맵에서도 폭 4 이하 구덩이의 가장자리 (5 − 폭)줄은 상대 센티넬에 닿는다(g8). 그 줄에 하베스터·컨베이어를 두는지는 수순을 짤 때 보인다.
- 센티넬 사격은 칸 하나만 친다(g3). 그래서 사격 줄 위에 선 자기 빌더는 안 맞는다(`docs/strategy-v2.md:468`의 걱정 하나가 풀린다). 대신 센티넬 턴은 빈 칸을 쏘지 않게 칸의 내용을 봐야 한다(R17).
- 발사대 + 내 지뢰는 붙은 상대 빌더를 한 라운드에 없앤다(g4 `:81`). `docs/strategy-v2.md:472`가 "아무도 쓰는 것을 못 봤다"고 한 수비다.
- 코어 턴의 예외는 곧 패배다(g10). 코어 코드에 새 분기를 넣는 후보는 바깥 `except`가 그대로인지가 건강 점검의 첫 줄이어야 한다(지금 점검은 stderr의 `Traceback`과 봇의 `errors` 수를 센다, `loop/backends.py:149`).

---

## 6. 한계

- 탐침은 로컬 fcode 2.6.0에서 seed 1로 한 번씩이다. 엔진은 결정적이라고 운영자가 쟀다(`docs/decisions.md:5`). 서버 엔진과 같은지는 보지 않았다.
- 주장과 관계는 손으로 뽑았다. 168과 234는 뽑은 것의 수다. 다른 사람이 뽑으면 달라질 수 있다.
- "무게"와 "전략에 닿음"은 감사자의 판단이다.
- `docs/strategy-v2.md`는 쓰는 중이었다. 줄 번호는 498줄 시점의 것이다. `bots/v2/`는 범위 밖이라 보지 않았다.
- 탐침 안 한 관계 9개(4-3절의 "not probed")와, 운영자 실험만 근거인 16개(부록 B)가 남아 있다.
- 유닛 상한 50(`doc:866`)은 탐침 안 함(빌더 49대의 값이 너무 크다). 문서 값으로만 맞다.
- 채점용 맵 다섯은 보지 않았다. 그 맵에 이 감사가 본 것과 다른 꼴(폭 3 이하의 경제 구덩이 등)이 있는지는 모른다.

---

## 부록 A. 탐침 명령과 결과 (16판)

모두 `SCR`에서 `./run.sh <시나리오> <맵>`으로 돌렸다. 그 스크립트가 돌리는 명령은 아래 꼴이고 출력 파일의 첫 줄에 적힌다.

```
PX=<시나리오> /home/user/florent-code-league/.venv/bin/fcode run px px maps/<맵>.map26 --seed 1 --tle 10 --json --mark 0 --replay out/<시나리오>_<맵>.replay26
```

탐침 봇은 `SCR/px/main.py`(틀, 135줄)와 `SCR/px/scen.py`(시나리오, 627줄)다. 유닛마다 정해진 수순을 밟고 본 것을 stderr에 `PX r=<라운드> <팀> <종류>#<번호> …`로 찍는다. 맵은 `python3 -I -B mkmaps.py`가 만든다(16×10, 180도 회전 대칭, A 코어 좌상단 (2,4)). 16판 모두 `EXIT` 줄 없이 끝났다.

| # | 출력 파일(`SCR/out/`) | 무엇을 보려고 | 결과(출력에서 옮김) |
|---|---|---|---|
| 1 | `g1_m1.txt` | 코어의 기하, 코어에 붙은 하베스터, 첫 묶음, 광석 칸 건설, 코어 통과 | `:2` `pos=(2,4) … scale=100.0 … vision_r2=36`. `:8` `can_spawn tiles n=12`. `:26` 라운드 0에 뽑은 빌더가 `r=1`에 `first run`. `:27` `built harvester at (4,4) … cost=28 … scale=145.0`. `:35` 자기 코어 칸 `can_move=False is_tile_passable=False`. `:44` 광석 칸에 `conveyor=True splitter=True barrier=True mine=True gunner=True sentinel=True launcher=True spike=True`. `:43,48,50` 하베스터 r=8, 컨베이어 r=10, r=11에 `stored=ResourceType.TITANIUM`. `:128` `"win_condition": "titanium_collected", "a_titanium": 5373, "a_titanium_collected": 2500, … "b_titanium_collected": 0, "a_units": 2, "a_buildings": 4`(B는 대각으로 붙은 하베스터) |
| 2 | `g2_m2_run1.txt` | 빌더 규칙(첫 실행. A1이 코어에 막혀 수순을 못 밟음) | `:40` `"win_condition": "titanium_stored"`. 나머지 줄은 3번과 같다 |
| 3 | `g2_m2.txt` | 벽 뒤 시야, 이동·행동, 철거, 봇 밑 건설, 빌더 공격의 표적, 환급, 자기 지뢰 | `:12` `get_nearby_tiles n=48, in-bounds tiles with d2<=20 n=48`. `:14` `is_in_vision(8,1)=True`. `:22` 이동 뒤 `mcd=1 … can_build_barrier(S)=False`. `:25` 짓기 뒤 `acd=1 … can_move(N)=False … can_destroy(S)=True`. `:28` 자기 방벽 철거 `Ti 382->382`. `:29` 자기 봇 칸 `conveyor=True barrier=False mine=False gunner=False`. `:32` 상대 봇 칸 `conveyor=True barrier=False`. `:37` 상대 봇만 있는 칸 `can_fire=False`. `:40` 컨베이어 위 상대 봇: `conveyor B hp20 → hp18`, `bot[B hp40]` 그대로, `Ti 429->427`(배율 162%에서도 2 Ti). `:44` 자기 방벽 `can_fire=True`, `hp30 → hp28`. `:20` `destroyed own conveyor (1,8) holding ResourceType.TITANIUM: Ti 376->376 scale 166.0->165.0`. `:34` `moved onto own mine: hp=40`. `:47` `"win_condition": "harvesters"`(A: 잇지 않은 하베스터 1개, 모은 티타늄 0 대 0) |
| 4 | `g3_m3_run1.txt` | 탄약, 거너(첫 실행. 센티넬을 지을 빌더가 막힘) | 거너 줄은 5번과 같다 |
| 5 | `g3_m3.txt` | 탄약 변환, 거너와 센티넬의 표적·아군 사격·사거리 꼴 | `:17` `voltium=10 ammo=0 … -> voltium=0 ammo=20 … second convert same round: can_convert(1)=False`. `:26` `gunner_target=Position(x=7, y=8)`(자기 컨베이어) `can_fire … =[True, False, False]`. `:110-112` 자기 컨베이어 `hp20 → hp13`. `:31-32,39-40` 거너 직선 3·대각 2, 센티넬 직선 5·대각 4. `:47` 센티넬 `can_fire`가 다섯 칸 모두 `True`(빈 칸 둘 포함). `:48-50` `(9,1)`을 쏘니 그 칸의 방벽만 `hp30 → hp12`, `(7,1)` 자기 방벽 `hp30`, `(10,1)` 상대 봇 `hp40` 그대로. `:59-61` 빈 칸을 쏘고 `ammo 40->30`. `:160` 돌리기 `Ti 578->568`, 북동을 보면 `attackable=[(7, 7), (8, 6)]`. `:168` `"win_condition": "harvesters"`(볼티움 하베스터 1개) |
| 6 | `g7_m3.txt` | 센티넬이 자기 방벽을 쏘면 | `:18-20` `FIRED at own barrier (7,1) … hp30 → hp12`, 다음 발에 없어짐 |
| 7 | `g4_m3_run1.txt` | 발사대(첫 실행. 표를 찍다 `can_fire`에서 예외) | `EXC GameError: Use can_launch() for launchers, not can_fire()` |
| 8 | `g4_m3.txt` | 발사대의 내릴 칸, 던진 뒤의 빌더, 상대 빌더 던지기, 가시 | `:10` `built launcher … cost=28`(r=2). `:29-41` 내릴 칸: 상대 코어에 붙은 `(11,4)` d²=26 `True`, d²=29 `False`, 자기 컨베이어 `True`, 자기 지뢰 `True`, 방벽·가시·봇이 선 칸 `False`. `:43` 발사대의 `can_fire`는 `GameError`. `:53` 던진 뒤 `acd=1`, 같은 라운드 둘째 던지기 `False`. `:58` 던져진 빌더가 다음 라운드에 `hit enemy core … 500->498`. `:74` 발사대보다 늦게 생긴 빌더는 던져진 라운드에 `acd=0 mcd=0 can_act=True`. `:81` 상대 빌더를 자기 지뢰로: `src (7,4)=empty | mine tile (5,2)=empty`, `:84` `"b_units": 0`. `:19,25,45,54` 가시가 r=8, 12, 16, 20에 쏴 빌더 40 → 28 → 16 → 4 → 없음 |
| 9 | `g5_m3eco.txt` | `game_mode` = 1(구덩이 없음)에서 막히는 것이 있나 | 거너·가시·발사대·지뢰·방벽·컨베이어 `can_build` 모두 `True`, 발사대 건설·던지기 됨, `next to enemy core: … can_fire=True after … core B hp498` |
| 10 | `g5_m3ecopit2.txt` | `game_mode` = 1, 구덩이 폭 2 | `map=18x10 pit=('x', 8, 2) pit_crossable=True`. 구덩이 너머 `(10,3)`로 던져 도착, 상대 코어 `500 → 494` |
| 11 | `g5_m3pit2.txt` | 표준 모드, 구덩이 폭 2 | 10번과 같은 줄 |
| 12 | `g5_m3pit3.txt` | 표준 모드, 구덩이 폭 3 | `map=19x10 … pit_crossable=False`. `can_launch((5,3)->(11,3)) = True`, 던진 뒤 `units=2`(빌더가 사라짐) |
| 13 | `g6_m1.txt` | 상대 하베스터 옆 내 컨베이어의 몫(1000라운드) | `:25` `"a_titanium_collected": 1230, "b_titanium_collected": 1260` |
| 14 | `g8_m3ecopit4.txt` | `game_mode` = 1, 구덩이 폭 4에서 센티넬 | `:17` `pit=('x', 8, 4) pit_crossable=False`, `attackable=[(8, 3), … (12, 3)]`. `:19` `FIRED across the pit at (12,3): before … barrier B hp30 | after … hp12`, 다음 발(r=13)에 없어짐. 맵은 20×10으로 읽힘 |
| 15 | `g9_m2.txt` | 상대 지뢰가 보이나 | `:7` 지뢰 칸 `is_tile_empty=True is_tile_passable=True building_id=None can_fire=True can_build barrier=False conveyor=False mine=False sentinel=False`. `:8` 빈 칸은 `can_fire=False … barrier=True`. `:9-12` 공격 3번은 `True`(2 Ti씩), 넷째는 `False`. `:13` 그 뒤 `barrier=True` |
| 16 | `g10_m3.txt` | 코어의 `run()`에서 예외가 새면 | r=5에 B 코어가 `RuntimeError`. `:14` `"winner": "A", "turns": 6, "win_condition": "core_destroyed"` |

5번에서 `(10,1)`의 상대 봇과 13번의 B 봇 같은 "맞는 쪽"도 같은 탐침 봇이다. 2·4·7번은 수순 결함으로 다시 돌린 첫 실행이고 판 수(16)에 넣었다.

## 부록 B. 엔진이 맞다고 한 주장 39개 (전부)

| id | 곳 | 무게 | 주장 | 근거 |
|---|---|---|---|---|
| D01 | `docs/design-v0.md:17,35` | H | '모은 티타늄'은 코어로 배달된 양이고 수동 수입은 세지 않는다 | doc:21 대 doc:1676(표현이 다름) → 엔진: op:experiments/2026-11-19-env/m5_rules.txt:481, g1(A 2500 = 배달 250번) |
| D03 | `docs/design-v0.md:20,106` | M | 같은 라운드에 한 칸에 두 유닛이 쓰면 나중에 도는 유닛의 값이 남는다 | 문서에 없음(doc:1655) → op:experiments/2026-11-19-env/m5_rules.txt:403-405(이 감사에서 다시 돌리지 않음) |
| D14 | `docs/design-v0.md:50` | H | 끊김은 except Exception으로 잡히지 않는다 | 문서에 없음 → op:experiments/2026-11-19-env/m13_sandbox.txt:14-34(다시 돌리지 않음) |
| D16 | `docs/design-v0.md:52` | H | finally·맨 except·except BaseException은 실행 전에 거절, 폴더의 모든 .py 검사 | 문서에 없음(doc:119는 다른 목록) → op:experiments/2026-11-19-env/m13_sandbox.txt:128-132(다시 돌리지 않음) |
| D18 | `docs/design-v0.md:55` | M | 빌더는 만들어진 다음 라운드에 처음 돈다(문서는 같은 라운드) | doc:913과 다름 → op:experiments/2026-11-19-env/m13_sandbox.txt:3,8; g1(r=0 spawn, r=1 first run) → 4절 R2 |
| D19 | `docs/design-v0.md:56` | L | 유닛 id는 --seed로 정해지고 코어 id는 1과 2 | 문서에 없음 → op:experiments/2026-11-19-env/m13_sandbox.txt:127(다시 돌리지 않음; 같은 seed의 id가 같은 것은 g1·g2에서 봄) |
| D20 | `docs/design-v0.md:57` | H | 시야 밖·맵 밖 칸을 물으면 GameError | 문서에 없음 → op:experiments/2026-11-19-env/m13_sandbox.txt:35-46(다시 돌리지 않음) |
| D22 | `docs/design-v0.md:64` | L | 수동 수입은 4의 배수 라운드에 들어오고 250번 | 문서에 시점 없음 → op: econ_output.txt:52-57; g1(r=4, 8, …에 +10) |
| D36 | `docs/design-v0.md:88` | L | 하베스터 1 + 컨베이어 3 사슬이 4라운드마다 10을 배달 | op:experiments/2026-11-19-env/m5_rules.txt:27-31 |
| D37 | `docs/design-v0.md:89` | L | 받지 못하는 건물이 붙어도 배달량은 그대로 | 문서에 없음 → op:experiments/2026-11-19-env/m5_rules.txt:140,199(다시 돌리지 않음) |
| D38 | `docs/design-v0.md:90,350` | H | 상대 하베스터 옆 내 컨베이어에 그 하베스터가 묶음을 넣는다 | doc:1693(몫은 없음) → op: m5_rules.txt:246; g6(1230 대 1260: 반씩, 끝까지) |
| D40 | `docs/design-v0.md:92` | H | 배리어는 광석 칸에도 지을 수 있고 그러면 하베스터를 못 짓는다 | 문서에 없음(doc:1261은 벽만 금지) → op: m5_rules.txt:392-393; g1(r=8: 광석 칸에 모든 건물 can_build True) |
| D48 | `docs/design-v0.md:105` | H | 값은 u32, 2³²과 −1은 OverflowError | doc:1589('any non-negative integer')와 다름 → op: m5_rules.txt:409-411; fcode/_types.py:713 → 4절 R5 |
| D50 | `docs/design-v0.md:143` | M | 빌더만으로 코어를 부술 수 있다(시작 봇 상대 48판 중 37판) | op:experiments/2026-11-19-env/m6_rush.txt |
| D59 | `docs/design-v0.md:173,380` | M | 둘째 동률 규칙은 볼티움 하베스터와 잇지 않은 하베스터도 센다(문서는 '미확인') | doc:813(말 없음) → g2(잇지 않은 하베스터 1개로 harvesters 승), g3(볼티움 하베스터로 승) |
| D60 | `docs/design-v0.md:185` | L | 난수 씨를 유닛 id로: id가 seed로 정해져 같은 판이 된다 | op: m13_sandbox.txt:127 |
| D72 | `docs/design-v0.md:355` | M | Gunner는 표적이 상대 것일 때만 쏜다(아군을 맞히는지 '미확인') | 문서에 없음 → g3(r=50-51: 자기 컨베이어 20→13→6). 막는 코드가 필요하고 있다(bots/v1/turret.py:31) |
| K01 | `docs/decisions.md:24` | H | 문서는 8×8–30×30이지만 풀의 inari는 44×24 | doc:817과 다름 → 맵 파일(operator), tools/mapgen/gen_bank.py:16-17 → 4절 R1 |
| K03 | `docs/decisions.md:16` | H | 상대 컨베이어가 우리 하베스터 출력의 절반을 가져간다(원문 '추정, 미확인') | doc:1693(몫 없음) → g6(1230 대 1260) |
| S03 | `tools/replay/schema.md:30` | H | 코어는 2×2이고 위치는 좌상단 칸 | doc:897(2×2), 위치 칸은 문서에 없음 → g1(pos=(2,4), 건물 칸 (2..3,4..5)) |
| S05 | `tools/replay/schema.md:26,33` | M | 구덩이 맵은 엔진이 구덩이 너비만큼 넓혀 읽는다 | doc:1462 → g5(16칸 → 18, 19), g8(20) |
| S08 | `tools/replay/schema.md:91-93` | M | 결과 JSON의 a_units는 코어를 빼고 a_buildings는 포탑을 뺀다(문서 정의와 다름) | doc:854-862와 다름 → g1(units 2, buildings 4), g4(units 5, buildings 3) → 4절 R8 |
| B01 | `bots/v1/comms.py:3,46` | H | 공유 칸 값은 u32로 자른다 | doc:1589와 다름 → fcode/_types.py:713, op: m5_rules.txt:409-411 |
| B03 | `bots/v1/core_unit.py:50-53; bots/v1/mapmem.py:198-211` | H | get_position(코어)는 2×2의 좌상단이고 발자국은 (x..x+1, y..y+1) | 문서에 없음 → g1 |
| B07 | `bots/v1/core_unit.py:106` | L | get_nearby_entities(18)은 시야(36) 안이라 허용 | 문서에 없음 → fcode/_types.py:380-381(dist_sq는 시야를 넘지 못함) |
| B12 | `bots/v1/builder.py:283-284,330-331` | H | 하베스터가 코어 칸에 동서남북으로 붙으면 컨베이어 없이 배달된다 | doc:1223('adjacent building')만으로는 모름. 설계 문서는 '미확인'(docs/design-v0.md:127)인데 코드는 기대고 있다 → g1(붙으면 2500, 대각이면 0) |
| B14 | `bots/v1/builder.py:296-299` | H | 코어 칸에 붙어 코어를 보는 컨베이어가 배달한다 | doc:1157 → op: m5_rules.txt:27-31; g6 |
| B22 | `bots/v1/botcore.py:32-34` | M | 끊긴 턴은 in_run 표시로 센다(끊김은 예외로 안 잡힘) | op: m13_sandbox.txt:14-34 |
| B25 | `bots/v1/turret.py:29-32` | M | Gunner는 표적이 적일 때만 쏜다 | g3(아군 건물도 맞는다) |
| B28 | `bots/v1/builder.py:141-145` | M | 보고 칸은 차례를 지켜 쓴다(겹치면 나중 값) | op: m5_rules.txt:403-405 |
| B29 | `bots/v1/mapmem.py:173-178` | M | get_nearby_tiles()의 칸은 벽 뒤라도 물을 수 있다 | doc:819('blocks line-of-sight')와 달라 보임 → g2(벽 뒤 칸 is_in_vision True, 48 = 48칸) → 4절 R3 |
| T01 | `tools/replay/dissect.py:68` | L | 코어 중심 = 좌상단 + 0.5(2×2) | g1 |
| T06 | `tools/replay/dissect.py:305` | M | 리플레이에는 예외 기록이 없다 | doc:878('logs the traceback to the replay')과 다름 → g10 리플레이에 'RuntimeError' 0건(grep) → 4절 R10 |
| V02 | `docs/strategy-v2.md:19,134-135,297` | H | 상대 지뢰 칸은 is_tile_empty가 참이어도 can_build_barrier 거짓·빌더 can_fire 참이고 공격 3번이면 없어진다 | doc:1278('never sense a Mine')과 다름 → op: experiments/2026-11-19-top5-anatomy/rules_probe_mine.stderr.txt:15; g9 → 4절 R4 |
| V03 | `docs/strategy-v2.md:19,136` | M | 가시 한 번이면 둘레 8칸의 지뢰가 없어진다 | 문서에 없음 → op: experiments/2026-11-19-top5-anatomy/rules_probe_spike.stderr.txt(다시 돌리지 않음) |
| V07 | `docs/strategy-v2.md:32-33,138` | H | 센티넬 직선 5칸·대각 4칸, 거너 직선 3칸·대각 2칸 | doc:1090, doc:1080(r²만 있음) → op: rules_probe_mine.stderr.txt:7-11; g3(pattern 줄) |
| V15 | `docs/strategy-v2.md:191,363` | M | 상대 빌더를 내 지뢰 위나 넓은 구덩이로 던지면 죽는다 | doc:1280, doc:835 → g4(r=40 상대 빌더를 자기 지뢰로 던져 없앰), g5(m3pit3: 던진 봇이 사라짐) |
| V17 | `docs/strategy-v2.md:299` | L | 건물이 있는 칸(자기 컨베이어)에는 지뢰가 놓일 수 없다 | doc:1691('empty tile') → op: experiments/2026-11-19-env/m5_rules.txt:394; g9(지뢰 칸에 can_build_* 거짓) |
| V18 | `docs/strategy-v2.md:137` | L | 체력이 가득한 코어에는 can_heal이 거짓 | 문서에 없음 → fcode/_types.py:676-677; op: rules_probe_mine.stderr.txt |

## 부록 C. 세는 스크립트의 출력

```
$ python3 -I -B count.py claims
total claims: 168
  consistent                 114
  contradicted                 8
  unsupported                  5
  needs engine: confirmed     39
  needs engine: refuted        2
per source (C X U EC EX | total):
  docs/design-v0.md           58   3   1  17   0 | 79
  docs/operations-v1.md       10   0   1   0   0 | 11
  docs/decisions.md            2   0   1   2   0 | 5
  README.md                    2   0   0   0   0 | 2
  tools/replay/schema.md       4   0   0   3   1 | 8
  bots/v1/                    17   1   2   9   0 | 29
  tools/replay/dissect.py      4   1   0   2   0 | 7
  loop/referee.py              3   2   0   0   0 | 5
  docs/strategy-v2.md         14   1   0   6   1 | 22
code claims: 41  doc claims: 127
relevance H among X/U/EX: 5 of 15
EC re-run by an audit probe (evidence names g<N>): 23 of 39

$ python3 -I -B count.py pairs
elements: 44 {'entity': 11, 'terrain': 5, 'resource': 4, 'action': 11, 'system': 13}
possible unordered pairs incl. self-pairs: 990  without self-pairs: 946
relation lines: 147  relations after expansion: 270
  relations S: 215
  relations A: 17
  relations N: 38
non-empty pairs: 234 = 23.6% of 990
  pairs fully stated                             179   strategy-bearing 150
  pairs has an ambiguous aspect                   17   strategy-bearing  14
  pairs has an unstated aspect (none ambiguous)   38   strategy-bearing  18
strategy-bearing pairs: 182  of them not fully stated: 32
pairs per category block: {('action', 'entity'): 12, ('action', 'resource'): 10, ('action', 'system'): 21, ('action', 'terrain'): 2, ('entity', 'entity'): 55, ('entity', 'resource'): 20, ('entity', 'system'): 56, ('entity', 'terrain'): 34, ('resource', 'resource'): 4, ('resource', 'system'): 6, ('system', 'system'): 10, ('system', 'terrain'): 4}
relations A or N: 55  of them with an engine observation (gN or operator): 46  still unprobed: 9

$ python3 -I -B count.py lattice
tiles with 0 < d2 <= 26: 88
tiles with d2 <= 20: 69
```

스크래치의 파일: `claims.py`(주장 168개), `pairs.py`(관계 147줄), `count.py`, `mkmaps.py`, `run.sh`, `px/`(탐침 봇), `maps/`(맵 8개), `out/`(출력 16개와 리플레이). 회귀 시험으로 쓰려면 스크래치가 지워지기 전에 레포로 옮겨야 한다(이 감사는 레포의 다른 곳에 쓰지 않았다).
