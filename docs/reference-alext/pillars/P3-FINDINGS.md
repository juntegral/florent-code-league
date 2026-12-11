# P3 각도(angle) — 탐색 결과 (Fable 에이전트 보고를 메인 세션이 옮김, 2026-12-11)

에이전트의 파일 쓰기가 도구에서 막혀 보고 본문을 그대로 옮긴다. 스크립트와 출력은 `scripts/`(`10f8695`). 표기 R = cambc-autumn `51be4b29^`, 경로는 그 레포 `research/` 아래. cambc 글은 데이터로 읽음.

## 핵심 5가지
1. **각도는 생각이 아니라 "소금"이다.** 감독 지시문: "Prompt them all identically except for a short opening angle (salt, not ideas), so they don't converge"(`overseer-2026-11-13/next-round-prompt.md:29`). 변수 이름 `{SALT}`. 각도 단락 길이는 라운드마다 줄었다(50–58 → 34–53 → 16–22 낱말). 3라운드부터 "It is a starting angle, not a restriction".
2. **각도는 시험할 가설의 주제를 갈랐지만, 큰 지렛대 하나가 있으면 수렴을 막지 못했다.** R1 여섯 레인 중 넷(evidence, structure, variation, time)이 같은 생각(보석을 Prism에)에 닿았고, 병합 계획자가 겹친 조각 7개를 "바탕이 덮음"으로 버림(`charybdis/final.md`). R3 여덟 레인의 최선은 각도와 맞고 서로 달랐다(손 분류, 추론).
3. **상대(adversary) 각도가 수비를 지은 것이 아니다(cambc).** 상대 각도 레인 셋(macro3, HECATE, RHEA)의 상대 읽기·조심 규칙은 거의 비기거나 짐. 병합은 macro3의 EOQ 은행 문턱(508) 하나. 안전·수비 쪽 병합(509, 517, 528, 530)은 theory, 기록 없음(ATLAS), space, terrain 레인에서 나왔고 공통점은 "가방을 잃는 자리의 모형 고침".
4. **까닭은 시험 상대가 자기 사본 하나였기 때문으로 보인다(추론).** "A deterministic mirror rewards only asymmetric edges"(`macro3.md` Lessons 3). FCL 수비가 강했던 까닭은 P3보다 P1·P2일 가능성이 큼(FCL 레포 비공개, 미확인).
5. **"크게 가라"는 그에게도 저절로 되지 않았다.** 네 라운드 중 큰 전환(+7점대)은 손대지 않은 지렛대가 있던 R1뿐. 후보 패치 529개 중 138개(26%)가 30줄 이하. 3라운드 뒤 "a standing push for larger changes"를 더함.

우리 쪽: Florent에서 다듬기만 한 까닭은 각도가 없어서라기보다 **일의 단위**다. `ops/LOOP.md`가 "진 칸 하나 → 원인 → 그 자리의 고침"을 요구. 12-02–12-04 `bots/v16` 커밋 243개: 바뀐 줄 중앙값 24, 30줄 이하 134개(55%). cambc 후보 패치 중앙값 119줄(단위가 달라 방향만).

## 찾은 브리프와 감독 노트
| 라운드 | 때(UTC) | 레인 | 기준 | 지휘자 브리프 | 감독 노트 |
|---|---|---|---|---|---|
| R1 macro1–6 | 11-11, 8시간+ | 6 | ocean `b7c87cf` | `macro-2026-11-11/macroN/macroN-brief.md`(각 75줄) | 없음. 병합 기록 `charybdis/` |
| R2 ATLAS..JANUS | 11-11 19–23시 | 8 | charybdis `81fc6f968` | 남지 않음 | `macro-orchestrators-2026-11-11.md` |
| R3 mac13 | 11-13 02–10시 | 8 | charybdis 525 | `mac13-<이름>/BRIEF.md`, 틀 `overseer-2026-11-13/orchestrator-brief.md` | `overseer-2026-11-13/candidates.md`, `next-round-prompt.md` |
| R4 mx | 11-13 14:20–22:30 | 6 | charybdis 529 | `mx-<이름>/BRIEF.md` | `overseer-mx-2026-11-13/README.md` |

R2의 각도 유무는 미확인. 감독 지시문 다른 두 줄: "each believing it owns the macro refactor, with no access to the others' work and no knowledge that others exist", "give each a different message so a single message doesn't steer them all the same way"(`next-round-prompt.md:26-31`).

## 각도 단락 원문 (데이터)
R1 (`macroN-brief.md:73-75`, "## Your angle")
- macro1: "Start from evidence. Before you design anything, spend real time on ocean's lost games (ocean against the reference, at 2x fuel). For winner and loser, catalogue where their champion-turns went and what each team's turns bought. Let a failure taxonomy you've measured, not assumptions, decide what the architecture has to do."
- macro2: "Start from theory. From the rules alone, write down a model of what winning this game takes: what a champion-turn is worth in each phase, where value comes from, how it compounds, and what makes it contestable. Do this before reading ocean's macro code closely. Then hold ocean's behaviour up against that model and design from the gaps."
- macro3: "Start from the adversary. Think hard about what the enemy can see, infer and respond to, and how a team that reasons about its opponent's decisions and information turns that into advantage. Whatever you build must hold up against opponents other than the reference, not only exploit a mirror match."
- macro4: "Start from the code's structure. Map ocean's decision architecture end to end: how a turn picks what to do, which information each champion has, how goals form and persist, what each champion knows about the others. Find the structural reasons good team play can't emerge from it today, and redesign the structure, not its parameters."
- macro5: "Start from variation. Games differ a great deal by map (size, camp layouts, chokepoints, altars, pick counts) and by matchup. Break results down by those characteristics and by how games are won and lost, so you know where macro is weakest. Then look for one coherent principle that does well across all of them, not separate cases."
- macro6: "Start from time. See the game as a trajectory: opening, midgame, and the race to 1000 gems or round 2000. Work out when and how games are actually decided, how what matters changes over a game, and where tempo is gained or lost. Design macro that plays the whole trajectory well, not just isolated moments."

R3 (`mac13-<이름>/BRIEF.md:28-30`, 끝에 "It is a starting angle, not a restriction: follow the evidence wherever it leads.")
- ARGO: "Begin from the scoreboard of lost games. Take a large set of our losses in the mirror and reconstruct, side by side, where the winning team's gems came from and when the losing team fell behind. Let the size and timing of those gaps tell you where to aim."
- CASTOR: "Begin with a quantitative economy model: what one champion-turn is worth, in gems and gold, in each activity (farming each camp type, travelling, recalling, fighting, waiting, tributing), and how that changes with the champion, its items and the round. Treat the macro as allocating a scarce budget of champion-turns."
- DIONE: "Think like the commander of the whole team rather than as each champion separately: an RTS player who sees all their units' states and the enemy's, and gives each unit the role the team needs most at that moment, re-planned as the situation changes."
- EOS: "Think about phases and tempo: the opening race, the mid-game, the closing rounds and the 1000-gem finish. What a team should be doing changes over the 2000 rounds and by map. Ask when charybdis is ahead or behind on tempo, and what the winning side does differently in each phase."
- HECATE: "Start from the opponent's point of view: what the enemy team can see, what it wants, where it will be, and how it will respond to what we do. Treat the enemy as a predictable agent whose plans can be anticipated, denied or exploited, and our own exposure as something it will exploit."
- KRONOS: "Think in terms of time. Audit what every champion does with every turn: idle, walking, waiting on holds, recall cycles, chasing, retreating. Every wasted turn is the enemy's gain. Find where the turns go, and design a macro that spends them better."
- NYX: "Think about information: what each champion knows from vision, what it can infer, and what the team shares. Bad coordination is often a team acting on stale or partial knowledge. Consider how the team builds and uses a common picture of the game."
- SELENE: "Think about space: territory, map control, contested zones, chokepoints, distances to camps, altars and spawns, which parts of the map each team owns at each moment, and how control of space turns into gems."

R4 (`mx-<이름>/BRIEF.md:28-30`)
- TETHYS: "Begin with where each champion's turns go over a whole game (walking, farming, fighting, waiting, travelling home) in the games we lose."
- RHEA: "Begin with the enemy: what it can see of us and predict, and what we could infer about it but don't use."
- PHOEBE: "Begin with the flow of gems and gold through a whole game, from camp to bag to altar or shop."
- THEIA: "Begin with how the team shares the map: who covers which ground and camps, and when that changes."
- CRIUS: "Begin with the turning points: the round in which a lost game first swings, and what led into it."
- IAPETUS: "Begin with the terrain: chokepoints, altars, spawns, bushes and walls, and how our positioning uses them."

꼴의 변화: R1은 방법(어디서 출발)과 일부 처방, R3는 볼 대상·틀, R4는 볼 대상 한 구절. 상대 각도는 세 번 모두 있고 "막아라"라고 적지 않는다.

## 각도 → 낸 것 → 병합
R1 (목표 60%; `charybdis/results.md`, `final.md`, `hyperion/CHANGES.md` 507–512)
| 레인(각도) | 최선 후보 | 2배 연료 / 보통 연료 4만 판 | 병합 |
|---|---|---|---|
| macro1 (evidence) | Prism이 팀의 보석을 듦 | 58.3 / 56.8 | 바탕(507) |
| macro5 (variation) | Prism을 팀의 은행으로 | 57.0 / 56.2 | 다섯 조각 "바탕이 덮음", 하나 기각, 하나 안 지음 |
| macro4 (structure) | Prism이 수확자 | 56.3 / 55.9 | 'Q' 받기 510 |
| macro6 (time) | Prism이 든 보석에 값 | 55.8 / 55.3 | Focus 값 512(사용자 판정) |
| macro3 (adversary) | EOQ 은행 문턱, 위험률 판 안 추정 | 53.1 / 52.3 | 508 |
| macro2 (theory) | 규칙에서 나온 고침 넷 | 50.8 / 50.7 | 509(버그 고침), 511 |
- 여섯 레인 모두 거울 대전 연구부터 했고, 그 자료가 넷을 같은 결론으로 끌었다(추론). DM 87의 "Sometimes agents would all arrive on the same thing"과 맞음. 병합 뒤 옛 본선 대비 56.9 → 60.1%.
- macro3 상대 읽기 후보: intent 47.1, deny 50.4, deter 49.95, collapse 50.5, window 50.4. 이긴 것은 손으로 박은 상수를 식으로 바꾼 것("Against an opponent that kills carriers more often, the floor falls on its own"). 상대 각도가 낸 것은 수비 규칙이 아니라 상대에 따라 스스로 움직이는 수량.

R2 (각도 기록 없음): 여덟 중 봇을 바꾼 것 셋. ATLAS 안전·전투(51.8, 보통 연료 49.7, 517), BOREAS 치명 판정(50.7), HELIOS 통신(50.25). 여덟 노트의 첫 절이 모두 같은 거울 통계.

R3 (`overseer-2026-11-13/candidates.md`)
| 레인(각도) | 최선 | 2배 / 보통 연료 | 병합 |
|---|---|---|---|
| CASTOR (경제 모형) | Prism 보석 웃돈 + Willow 의무병 + 상점 시점 | 55.2 / 54.1 | 527 |
| NYX (정보) | 값으로 놓는 와드 + 잠금 안 삼 | 53.8 / 51.5 → 51.9 | 527 |
| SELENE (공간) | 추격 고침 + 적 땅 할인 | 50.5 / — | 528 |
| EOS (국면) | 앞섬에 따른 위험 태도 | 51.25 / 49.5 | 없음 |
| KRONOS (턴 감사) | 적 가까우면 긴 채널 안 함 | 50.95 / 50.2 | 없음 |
| HECATE (상대 눈) | 무장 해제된 적 밀기 + 치명 고침 | 50.35 / 49.3 | 없음 |
| DIONE (지휘관) | 역할·킬 존 | ~50.6 | 없음 |
| ARGO (점수판) | 귀환 구매 절반 셈 | 50.3 | 없음 |
- HECATE 결론: "caution and refinements read level or lose, and only model fixes where bags are lost have gained (~+0.5)".

R4 (`overseer-mx-2026-11-13/README.md`): IAPETUS(지형) 53.3 / 재측정 52.9, 530 병합(조각은 "싸움을 언제 포기하나"). THEIA 52.1이 새 본선 상대 49.0. RHEA(적) C1–C7 비기거나 짐("every cautious rule around the Prism and winning tributes lost"). PHOEBE, CRIUS, TETHYS 이득 없음.

병합된 것을 각도별로: evidence 507, adversary 508, theory 509·511, structure 510, time 512, 기록 없음 517, 경제 모형·정보 527, 공간 528, 지형 530. 각도 하나에 레인 1–3개라 "어느 각도가 좋다"는 결론은 못 냄.

## 각도가 다른 생각을 냈나
| 라운드 | 각도 | 레인 | 최선의 서로 다른 주제 수(손 분류, 추론) | 봇을 바꾼 레인 | 평균 자카드(파일) |
|---|---|---|---|---|---|
| R1 | 방법 여섯 | 6 | 3 | 6 | 0.40 (패치 남은 3레인) |
| R2 | 기록 없음 | 8 | 2 | 3 | 0.34 |
| R3 | 대상 여덟 | 8 | 8 | 8 | 0.49 |
| R4 | 대상 여섯 | 6 | 4 | 4 | 0.34 |
- 파일 겹침 척도로는 각도 라운드가 더 다르다고 할 수 없다(척도가 거침). R2와 R3는 시간·기준·본문이 달라 각도 효과로 못 읽음. 정직한 읽기: 각도는 **무엇을 시험하나**를 가르고, **무엇이 이기나**는 남은 지렛대와 시험 조건이 정한다.
- cambc 레인은 10k 판 A/B를 레인당 수십 번(1만 판 약 1.5분). DM의 "3–5번"은 FCL 이야기.

## 우리 `scaffold/ops/BRIEF.md`와의 차이
있는 것: 같은 본문 + 각도 한 단락, "출발점이지 울타리가 아니다", 지휘자는 코드를 안 씀, 끝 시각 전에 안 돌아옴, 앞 결론은 거부권 아님, 기준 봇 버릇만 노린 이득 경계.
다른 것·없는 것: 각도가 길고 처방을 적음(소금보다 생각) / 높은 목표와 존재 증명이 없음(cambc: "60%+ ... A teacher bot ... wins 65%+ ... don't settle for +1-2 points of tuning", `macro1-brief.md:28`) / 레인이 다른 레인의 존재를 앎 / "버그 찾기"는 각도가 아니라 과제 / 계산 한도를 풀고 시험하는 장치(2배 연료) 없음 / 상대가 기준 하나라 상대 각도가 낸 수비를 보상할 시험이 없음 / "시험 3–5번"은 FCL 수를 옮긴 것.

## 제안 (채택 아님, 게임 무관 꼴만)
1. 각도를 "먼저 볼 것" 한 문장으로 줄이고 처방을 뺀다(처방은 본문에).
2. 각도를 방법이 아니라 **대상**으로(자원 흐름, 턴이 가는 곳, 판이 처음 기우는 때, 땅, 정보, 상대가 보는 것).
3. 버그 찾기는 각도 목록에서 빼고 과제 갈래로.
4. 큰 변경은 본문에서 만든다: 조정으로 닿지 않는 목표, 실제 증거가 있을 때만 적는 존재 증명, 레인이 영역 전체를 맡기, 가능하면 계산 한도를 풀고 시험.
5. 레인에게 다른 레인이 있다고 알리지 않는다. 도중 메시지는 레인마다 다르게.
6. 상대 각도 레인에는 보상받을 시험(상대 풀이나 기준 아닌 상대 읽기)을 붙인다(P1과 맞물림).
7. 수렴은 실패가 아니다(독립 확인). 다음 라운드는 그 지렛대를 본문에 "이미 있음"으로 적고 다른 대상을 준다.

## 엄밀히 시험할 것
| # | 가설 | 조건 | 맞으면 | 빗나가면 |
|---|---|---|---|---|
| H1 | 각도는 시험하는 가설의 주제를 가른다 | 같은 본문·기준·시간, 각도 있음 4 대 없음 4 | 각도 쪽 주제 겹침이 낮고, 없는 쪽은 첫 연구·첫 후보 셋이 같다 | 각도는 장식 |
| H2 | 짧은 대상 각도가 긴 처방 각도보다 덜 수렴 | 같은 주제를 한 구절 대 지금 꼴 | 긴 쪽 최선이 처방과 닮음 | 지금 꼴 유지 |
| H3 | 큰 변경은 각도가 아니라 목표·일의 단위가 만든다 | 2×2: 각도 유무 × (영역 전체+높은 목표)/(진 판 하나) | 변경 크기가 목표·단위 축에서만 갈림 | 핵심 5 고침 |
| H4 | 상대 각도는 상대가 기준 하나면 보상받지 못함 | 상대 각도 레인 둘: 기준만 대 기준+다른 상대 둘 | 기준만 쪽은 다 비김, 풀 쪽은 수비 후보 하나 이상 통과 | 이 꼴의 상대 각도는 쓸모 작음 |
| H5 | 다른 레인을 알면 덜 과감해진다 | 그 구절만 다르게 | 모르는 쪽이 영역 전체 후보를 더 냄 | 문구 무관 |
척도: 눈 가린 분류자 둘의 주제 꼬리표 겹침과 일치도, 함수 단위 코드 겹침, 후보마다 바뀐 줄 수와 "상수만/조건 하나/결정 흐름" 꼬리표, 첫 연구·첫 후보 셋이 각도와 맞나, 따로 둔 seed 승률과 병합 생존 조각 수(참고). 먼저 H1·H3(H1은 첫 두 시간으로 잴 수 있어 쌈, H3은 사용자 물음에 바로 닿음). H4는 P1 설계 뒤.

## 한계
cambc 한 대회, 한 사람, 네 라운드. 각도 유무 대조 없음. 주제 분류는 분류자 하나, 눈 가림 없음. FCL에서 각도를 썼는지, 수비가 어느 레인에서 나왔는지 미확인(DM의 "very general starting direction", "most agents the same starting prompt"만). 우리 서버 판의 PTN·merch trader·clankers 수비 보기는 P1·P2에 맡김.
