# 격자 대전 게임에서 옮길 판단 규칙: 거리 우위 수비, 막기 칸, 템포, 영역 (2026-12-01)

사용자 요청(`docs/RULINGS.md` 2026-12-01 16:1x의 #5 "택시 거리가 같거나 작아야 한다"와 그 뒤 메시지 "택시 거리 기반의 아이디어 … 비슷한 형태의 퍼즐이나 대전 게임이 있으면 전략을 참고"). 봇 코드는 바꾸지 않았고 로컬 판도 돌리지 않았다. 웹 글은 데이터로만 읽었다. NYPC "next nation"은 다른 에이전트가 소스로 본다(여기서 다루지 않음).

**근거의 등급.** 원문을 직접 읽은 것은 [원문]으로, 검색 엔진 요약만 본 것은 [요약, 미대조]로 적는다. 이 세션의 네트워크에서 `www.a1k0n.net`, `benzedrine.ch`, `wiki.generals.io`, `battlecode.org`, `grantslatton.com`, `stonet2000.github.io`, `andreaisabelmontana.github.io`는 열리지 않았다(DNS 거부). 그래서 Battlecode 공식 포스트모템 PDF, generals 위키, Lux AI·Halite III 우승 글은 원문 미확보다. a1k0n의 Tron 포스트모템은 GitHub 사본(`raw.githubusercontent.com/uikit0/tronbot/master/doc/postmortem.html`)으로 읽었다.

## 0. 요약

- **브리프의 정정 둘(엔진).** (1) 빌더는 **4방향으로만** 걷는다(`docs/florent-docs.md:990`, `fcode/_types.py` `Direction.is_cardinal` docstring). 그래서 걷기 거리는 막힌 칸을 돌아가는 **택시 거리**이고, 사용자가 말한 택시 거리가 정확한 척도다. 체비쇼프는 가시의 닿는 범위(둘레 8칸)와 발사대 집기(r² 2)에만 쓰인다. (2) 가시는 매 라운드가 아니라 **4라운드마다** 12다(`SPIKE_FIRE_COOLDOWN = 4`). 그리고 가시·장벽·하베스터·포탑은 **양 팀 모두 못 지나가고**, 컨베이어·분배기는 **양 팀 모두 지나간다**(`florent-docs.md:960-984`). 즉 가시는 쿼리도의 벽처럼 칸을 막으면서, 그 둘레 8칸을 느리게 거부한다. 우리 컨베이어 줄은 적에게 길이 된다.
- **가장 직접 맞는 출처는 Halite IV다.** 0Zeta 봇은 "조선소마다, 가장 가까운 적 둘과 **적어도 같은 거리**에 있는 우리 배 둘을 둔다"[원문]. 이것은 사용자의 규칙(하베스터 곁 칸에 대해 우리 수비가 적보다 멀지 않게)과 같은 꼴이다. 그들이 적은 약점은 "짧은 시간에 여러 척이 오면 못 막는다"다.
- **나머지 게임이 주는 것.** Tron(a1k0n)은 "누가 먼저 닿나" 영역(Voronoi), 끊는 점(articulation point), 갈라진 뒤의 "생존 모드"를 준다. generals(EklipZ)는 "길목은 열린 곳보다 **한 턴 늦게** 막아도 된다"를 준다. 쿼리도는 "벽은 상대 최단 길을 가장 많이 늘리는 곳에, 후보는 말과 벽 곁으로 줄여서"를 준다. MIT BC26(AlexT)은 "숨은 함정은 가만히 기다리는 쪽이 이긴다, 함정 하나와 유닛 하나의 교환"을 준다. 바둑은 거리 기반 영향 추정, 미아이, 선수를 준다.
- **규칙 순위(8절).** ① 하베스터 고리 거리 우위 수비(Halite IV + 사용자), ② 길목과 끊는 점에 지뢰(generals + Tron), ③ 하베스터 둘레 8칸 메우기(쿼리도: 벽이 칸을 먹는다), ④ 적이 다음에 밟을 칸에 반응 지뢰(BC26), ⑤ 장벽 칸은 "적 길 증가 − 우리 길 증가"로 고르기(쿼리도), ⑥ 위협의 값으로 응수와 반격을 고르기, 미아이면 응수 안 하기(바둑 + generals + Halite IV), ⑦ 광석 영역을 먼저 닿기로 나누고 막힌 지도는 생존 모드(Tron + 바둑).

## 1. 우리 엔진에서 거리 경주가 어떻게 생겼나

규칙을 옮기기 전에 우리 쪽 꼴을 셈으로 고정한다. 스크립트는 `experiments/2026-12-01-grid-games/geom.py`, 출력은 `geom.out`(EXIT 0)이다. 종류: 재현(엔진 상수에서 셈).

| 사실 | 값 | 근거 |
|---|---|---|
| 하베스터 h를 칠 수 있는 가시 칸 | h의 둘레 8칸(체비쇼프 1) | `SPIKE_ATTACK_RADIUS_SQ = 2` |
| 그 가시를 짓기 위해 적이 서야 하는 칸 P(h) | 20칸(5×5에서 네 모서리와 h를 뺌), 택시 거리 ≤ 3 | `geom.out` 2줄. 짓기는 4방향 이웃 칸에만(`florent-docs.md:1004`) |
| 적의 첫 위협 시각 | T_e(h) = min_e d4(e, P(h)) + 1 (걷기 d4번, 짓기 1번; 한 라운드에 걷기와 짓기 중 하나만) | `florent-docs.md:990` |
| 가시 하나가 부수는 시각(지은 뒤) | 컨베이어 +5, 하베스터 +9, 빌더·가시 +13 | `geom.out`. 지은 다음 라운드에 첫 타격(`bots/v15/icpt.py` R-SPK-05) |
| 가시 둘이면 | 하베스터 +5, 빌더 +5 | `geom.out` |
| 하베스터 곁의 치료 일꾼 하나(4 HP/라운드, 1 Ti) | 가시 하나(평균 3/라운드)에는 **안 죽음**, 가시 둘에는 +5에 죽음 | `geom.out`. 가시 (1,0)이면 치료 자리는 (−1,0) 한 칸, (1,1)이면 두 칸이 가시 밖 |
| 지뢰 | 6 Ti, 숨김, 첫 적 빌더에 40 = 즉사, 양 팀 모두 위로 지나감 | `florent-docs.md:1272-1283` |
| 장벽 | 3 Ti(+1% 배율), 30 HP, 양 팀 모두 막음. 빌더 공격은 2/행동이라 부수는 데 15번 | `_types.py` `BARRIER_*`, `BUILDER_BOT_ATTACK_DAMAGE` |
| 동점 | 같은 라운드에서는 먼저 태어난 유닛이 먼저 움직인다 | `florent-docs.md:870`. 팀 사이의 순서가 전역 출생 순서인지는 미확인 |
| 패리티 | 4방향 격자는 이분 그래프다. 그래서 어떤 칸 t에서든 d_u(t) − d_e(t) ≡ (u와 e의 칸 색 차이) (mod 2)이다. 두 빌더의 칸 색(x+y 홀짝)이 다르면 **어느 칸에서도 동점이 없다** | `geom.out` 마지막 줄(벽 있는 12×12, 22,040 검사에 위반 0) |

여기서 나오는 것(추론):
- **사용자 규칙의 정확한 꼴.** 우리 수비가 할 수 있는 응수는 셋이다. (a) 적이 서려는 칸 또는 가시 칸을 우리 건물로 먼저 채운다. (b) 적이 밟을 칸에 지뢰를 둔다. (c) 가시가 선 뒤에 치료한다. (a)와 (b)는 T_us ≤ T_e − 1이어야 한다. 우리가 지을 칸 옆에 먼저 서고, 적이 그 칸에 오기 전에 짓는다. (c)는 가시가 서고 9라운드 안에 h의 4방향 이웃 중 가시 밖 칸에 서면 된다. 그래서 "같거나 작은 거리"는 (a)·(b)에는 한 칸 모자라고, (c)에는 9라운드 남는다. 어느 응수를 쓸지가 마감을 정한다.
- 동점(같은 거리)은 두 빌더가 같은 칸 색일 때만 생긴다. 다른 색이면 누가 먼저인지가 늘 엄격하게 갈린다. 동점에서는 출생 순서가 먼저 움직일 쪽을 정한다(팀 사이 미확인).

## 2. 쿼리도: 벽은 상대 최단 길의 차이로 고른다

**출처.**
- canta-slaus/quoridor README [원문, https://github.com/canta-slaus/quoridor]: `WallFirstMax`는 "iterates over all legal wall positions and picks the one that extends the enemy path the most"다. 내 길도 짧게 지키려던 `WallFirstMinmax`는 "turned out to be a very weak algorithm"이었다.
- gorisanson/quoridor-ai README [원문, https://github.com/gorisanson/quoridor-ai]: MCTS의 벽 후보를 "Near the pawns", "Near the already placed walls", 양 끝의 가로벽으로 줄인다. 상대 벽이 바닥나면 벽은 "only to interrupt the opponent's path"에만 쓴다. 굴리기에서는 확률 0.7로 최단 길을 따라 걷는다.
- 평가 "상대 최단 길 − 내 최단 길"이 표준이라는 것은 [요약, 미대조]다(https://humor.gamedev.net/forums/topic/630517-designing-ai-for-quoridor, https://github.com/zarns/QuoridorAI 는 말과 벽 곁의 벽을 먼저 본다고 적음[원문]).

**옮길 것.**
- 장벽 칸의 값 = (적 빌더에서 우리 하베스터 위협 칸 P(h)까지의 d4 증가) ÷ 비용. 후보는 적 빌더 곁, 이미 선 벽·장벽·가시 곁, 우리 줄 곁으로 줄인다(쿼리도의 "probable walls").
- 우리 길 증가를 같이 빼는 꼴(`WallFirstMinmax`)이 약했다는 기록은 우리에게 더 무겁다. **장벽은 양 팀을 다 막는다.** 우리 빌더도 그 장벽을 돌아가야 한다. 그래서 차이(적 증가 − 우리 증가)로 재되, 우리 증가는 "수비 일꾼이 P(h)까지 가는 길"로만 잰다(추론).

**맞지 않는 점.**
- 쿼리도의 벽은 두 칸을 막고, **완전 봉쇄가 반칙**이다. 우리 장벽은 1칸이고, 봉쇄가 합법이며, 부술 수 있다(30 HP, 빌더 2/행동). 그래서 "길 증가"는 무한이 될 수 있다. 그때 실제 비용은 우회가 아니라 "부수는 15라운드 + 30 Ti" 또는 "발사대(20 Ti × 배율, +10%)"다. 값은 min(우회 증가, 부수기 시간, 던지기 비용)으로 막아 둔다.
- 쿼리도는 벽이 칸을 먹지 않는다(칸 사이에 선다). 우리 장벽·가시는 **칸을 먹는다.** 그 칸에 우리 줄을 못 깔고, 배율이 +1%(장벽)·+10%(가시) 오른다.
- 쿼리도는 완전 정보다. 우리는 시야가 빌더 r² 20, 코어 36이라, 안 보이는 적 빌더의 거리는 마지막으로 본 칸에서 지난 라운드 수만큼 넓힌 원으로 다룬다(추론).
- 적은 **지뢰를 못 본다.** 그래서 지뢰는 길을 늘리지 않는다. 적의 최단 길 **위에** 둔다. 장벽은 보이는 벽이라 적이 다시 길을 찾는다. 두 도구의 자리 고르기는 반대다(8절 규칙 2·5).

## 3. Tron / 라이트 사이클: 먼저 닿는 영역, 끊는 점, 갈라진 뒤

**출처.** a1k0n(Andy Sloane), Google AI Challenge 2010 우승 포스트모템 [원문, https://raw.githubusercontent.com/uikit0/tronbot/master/doc/postmortem.html, 원 주소 https://www.a1k0n.net/2010/03/04/google-ai-postmortem.html]:
- Voronoi: "for each spot on the map, find whether player 1 can reach it before player 2 does or vice versa"다. 같은 거리 칸은 따로 둔다("If they're white, they're equidistant").
- 갈라진 뒤: "gameplay evaluation switches to "endgame" or "survival" mode"이고, 점수는 "1000*(size of player 1's connected component - size of player 2's connected component)"다.
- 끊는 점: "find all the articulation points on the map and construct a graph of connected spaces"(chamber tree)다. 끊는 점은 피하고, 들어가야 하면 남는 공간이 큰 쪽을 고른다[요약, 미대조: 같은 글의 검색 발췌].
- 경고: "a deep minimax search using a flawed evaluation heuristic is self-deluded about what its opponent is actually going to do"이고, 체커판 패리티 때문에 "the surplus "red" squares will necessarily be wasted"다.

**옮길 것.**
- **먼저 닿기 지도.** 우리 빌더 전체와 보인 적 빌더 전체에서 4방향 BFS를 동시에 편다. 각 칸에 "우리가 먼저 / 적이 먼저 / 같음"을 매긴다. 수비는 "적이 먼저"인 칸이 우리 하베스터의 P(h)와 겹치는 곳에서만 일이 생긴다. 이것이 사용자 규칙을 지도 전체로 편 꼴이다. 이미 `docs/reference-pantheon-cambc.md:199`의 판테온 `voronoi_claim`(체비쇼프 범람)이 광석 배정에 같은 일을 한다. 우리 빌더는 4방향이라 우리 판은 **택시 범람**이어야 한다(추론).
- **끊는 점.** 우리 쪽 걷기 그래프(적 진영 쪽 입구 → 우리 하베스터 무리)의 끊는 점은 적이 반드시 지나는 칸이다. 숨은 지뢰 하나가 그 입구 전체를 막는다(8절 규칙 2). `docs/mapclass-2026-12-01.md`의 `cut`(두 코어 사이 최소 정점 절단: aland 2, tjorn 3, dovre·senja 4)이 그 크기의 정적 값이다.
- **생존 모드.** 걷기로도 던지기로도 이어지지 않으면 수비 지출은 0이 맞다. `mapclass`의 `sealed`(inari, oresund, varanger)가 그 경우다. 다만 oresund는 Sentinel 직선 5칸 사격만 닿는다(`mapclass` 1절).
- **패리티 경고.** 1절의 패리티 사실은 a1k0n의 "체커판" 경고와 같은 뿌리다. 같은 거리 판정은 칸 색이 같은 짝에서만 일어난다.

**맞지 않는 점.** Tron은 지나간 칸이 영원히 벽이 되고, 유닛이 하나이고, 완전 정보다. 우리는 건물을 부술 수 있고, 지뢰는 숨고, 시야는 부분이다. Voronoi를 탐색 안의 평가로 쓴 a1k0n조차 "only a little predictive"라고 적었다. 그래서 수비 배정의 **문(gate)**으로만 쓰고 점수로는 쓰지 않는다(추론).

## 4. generals.io: 장군까지의 거리, 길목, 확장 시점

**출처.**
- EklipZ 봇(Human.exe, 오래 최강이던 손 코딩 봇) README [원문, https://github.com/EklipZgit/generals-bot]: "intelligently intercepting the enemy army, intelligently blocking choke points"다. 길목은 "between predicted enemy location and players general"에서 그래프 이론으로 찾는다. 핵심 한 줄은 "a choke can always be defended one turn later than an attack through a non-choke"다. 그래서 길목 방어 시각을 알면 그 사이에 다른 일을 한다. 그는 모으기와 공격 시간의 셈을 "never really figured out"했다고 적었다.
- 같은 봇의 기법(prize-collecting Steiner tree, min-cost flow, 짧은 싸움의 minimax)은 [요약, 미대조: https://kam.mff.cuni.cz/~straka/blog/generals.html, https://arxiv.org/html/2507.06825v1].
- generals 위키 1v1 안내: 장군과 적 경계 **사이의** 땅을 먼저 잡는다. 초반은 모으고 후반은 넓힌다. 덜 아는 옆구리로 넓힌다. [요약, 미대조: https://wiki.generals.io/1v1guide]

**옮길 것.**
- **마감 셈.** 수비의 시작 시각은 "적이 위협 칸에 닿는 시각 − 우리가 응수 칸에 닿는 시각"이다. 그 여유만큼 수비 일꾼은 경제 일을 한다. 길목에서는 여유가 하나 더 크다(적이 길목을 지난 뒤에야 위협이 갈라지기 때문, 추론). 수비 일꾼을 하베스터마다 붙이지 않고 길목에 하나 두는 근거다.
- **사이 땅 먼저.** 우리 코어와 적 진영 **사이의** 광석부터 하베스터를 짓는다. 그러면 그 하베스터로 가는 적의 길이 우리 코어 곁을 지나 우리 수비 일꾼의 d4가 짧다. 반대로 적 쪽으로 튀어나온 하베스터는 T_us > T_e가 되기 쉽다(추론).

**맞지 않는 점.** generals의 병력은 숫자로 더해지고 땅이 곧 병력 생산이다. 우리 빌더는 서로 못 치고(빌더 공격은 건물만, `_types.py` `can_fire` docstring) 하나가 가시 하나·지뢰 하나를 짓는다. 길목 방어의 도구가 병력이 아니라 **지뢰·장벽**이다. 대각 이동이 없는 것은 같다(generals도 4방향).

## 5. MIT Battlecode: 함정, SOS, 반격 대 수비

**출처.**
- AlexT BC26 포스트모템(로컬 `/home/user/ref/battlecode26/Battlecode_Postmortem_2026.pdf`, 공개 https://www.alext.app/Battlecode_Postmortem_2026.pdf) [원문, 로컬 PDF]:
  - p.15: "If one team plays aggressively and the other plays passively, the passive team will usually win out in combat by taking advantage of enemy rats moving into their traps and attack range." 둘 다 수동이면 수백 턴의 대치가 생기고 맵 장악을 잃는다.
  - p.22: 함정은 "mostly useful for defense if you plan on staying still or retreating and think the enemy will move forward"다. 적 여럿과 붙은 칸을 먼저 고른다. "traps only cost 30 cheese and almost always guarantee the kill"이고 쥐 한 마리는 40–50이라 "a good trade"다.
  - p.28: 왕 SOS를 들으면 왕에서 r² 16 안의 쥐만 RETURN이 된다. 코드는 `src/finalsbot/RobotPlayer.java:1414-1417`, `:1662-1676`이고, SOS는 `KING_SOS_DURATION = 2`라운드 뒤 꺼진다(`Globals.java:182`, `RobotPlayer.java:2440`).
- BC 2024 Cout for Clout 포스트모템에 "Placing Traps" 절이 있다는 것, 상위 팀이 싼 함정을 많이 깔았다는 것 [요약, 미대조: https://battlecode.org/assets/files/postmortem-2024-cout-for-clout.pdf, 원문 막힘]. BC 2025에서 루인을 반쯤 칠해 적 탑을 막은 것, 탑이 모퍼를 적 쪽으로 내보낸 것 [요약, 미대조: https://battlecode.org/assets/files/postmortem-2025-om-nom.pdf]. BC 2023 공식 PDF들도 막혔다.

**옮길 것.**
- **교환 셈.** 우리 지뢰 6 Ti × 배율(+1%) 대 적 빌더 30 Ti × 배율(+20%)과, 그 빌더가 지었을 57–173 Ti(`bots/v15/rmine.py` 머리말). BC26의 30 대 40–50보다 훨씬 좋은 교환이다. "확실하지 않아도 깐다"가 더 강하게 선다(추론).
- **수동이 이긴다, 단 둘 다 수동이면 진다.** 우리 하베스터 곁에서는 기다리는 지뢰가 이긴다. 그러나 둘 다 기다리면 경제 쪽이 이긴다. 그래서 수비 일꾼은 **하나**만 기다리고 나머지는 경제·습격으로 간다(Halite IV의 "가장 가까운 적 수만큼"과 같은 크기 규칙).
- **SOS의 크기.** 가까운 일꾼만(r² 16) 짧게(2라운드) 응답한다. 우리 말로는 "T_us가 가장 작은 하나만, 위협이 안 보이면 바로 해제"다. `docs/alext-decision-study-2026-12-01.md` 7.3(켜기는 즉시, 끄기는 짧게)과 같다.
- 우리 레포의 앞선 Battlecode 계열 공부(`docs/reference-alex-bc26.md`, `docs/reference-pantheon-cambc.md`, `docs/alext-decision-study-2026-12-01.md`)와 겹치는 것은 다시 적지 않았다.

**맞지 않는 점.** BC26 함정은 밟은 칸 **또는 곁 칸**에서 터진다(p.22). 우리 지뢰는 그 칸만이다. 그래서 우리 지뢰는 "적이 반드시 밟을 칸"을 더 정확히 맞혀야 한다. 4방향 이동이라 다음 칸 후보는 넷뿐이고, 하베스터·장벽을 끼면 더 준다(추론). BC26 쥐는 서로 싸우지만 우리 빌더는 서로 못 친다.

## 6. Halite / Lux AI: 자원 줄 지키기와 침입 응수

**출처.**
- Halite IV, 0Zeta 봇 README [원문, https://github.com/0Zeta/HaliteIV-Bot]:
  - "Shipyard guarding" 절: "We always try to have two ships that have at least the same distance to our shipyard" + "as the two nearest enemies for all of our shipyards to defend them."
  - 약점: "often we cannot defend our shipyards against multiple ships attacking in a short time window."
  - 농장 구역: 조선소들 "between/around" 사이의 칸을 기르고 거둔다. 국경 순찰이 "limit the number of enemies that get into our plantation"한다. 일부러 "let a few enemies mine inside our farming zone and catch them afterwards"한다.
  - 지배도(dominance)는 지역별 배 수의 우위다(식은 글에 없음).
- Halite III 상위권 글(목적지 매칭으로 충돌 없애기, 두 배 이상 강할 때만 공격) [요약, 미대조: https://github.com/zandershah/halite-3, https://mlomb.me/blog/halite-iii-postmortem]. 우승자(teccles) 글은 찾지 못했다.
- Lux AI S2 우승 글: Kaggle 토론에 있으나 이 세션에서 못 열었다. 원문 미확보라 근거로 쓰지 않는다(https://github.com/Lux-AI-Challenge 는 규칙과 엔진만 있다).

**옮길 것.**
- **"가장 가까운 적 수만큼, 적어도 같은 거리"(사용자 규칙과 같음).** 대상은 조선소가 아니라 하베스터와 그 첫 컨베이어다. 사용자 말로는 "메인 코어 바로 앞의 두칸짜리 하베스터의 길"이다. 수비 수는 보인 적 빌더 수에 맞춘다. 여러 적이 한꺼번에 오면 이 규칙만으로는 진다(그들의 기록). 그래서 그때는 규칙 ③(고리 메우기)이나 ②(길목 지뢰)처럼 일꾼 없이 서는 수비로 넘어간다.
- **들여보내고 잡기.** 우리 진영 깊이 들어온 적 빌더는 짓는 동안 멈춘다(`bots/v15/icpt.py`: 5–80라운드). 멈춘 적은 반응 지뢰로 잡는다(규칙 ④). 국경에서 막는 것보다 싼 경우가 있다(추론).

**맞지 않는 점.** Halite의 배는 서로 부딪혀 둘 다 죽고, 짐을 빼앗는다. 우리 빌더는 서로 부딪히지 않고(같은 칸 불가일 뿐) 직접 못 친다. "같은 거리"의 뜻은 Halite에서 "부딪힐 수 있다"이고, 우리에게서는 "적이 짓기 전에 그 칸에 무엇을 둘 수 있다"다. 우리 쪽이 한 칸 더 빨라야 한다(1절).

## 7. 바둑과 영역 게임: 영향, 미아이, 선수

**출처.**
- GNU Go 문서: Bouzy 5/21(팽창 5번, 침식 21번, 침식 수 = 1 + n(n−1)), 돌마다 지수 감쇠 영향 [요약, 미대조: https://www.gnu.org/software/gnugo/gnugo_13.html]. Bouzy 원문 https://helios2.mi.parisdescartes.fr/~bouzy/publications/Bouzy-IJPRAI2.pdf 은 열어 보지 않았다.
- Sabaki influence 모듈: 같은 색 돌까지의 **맨해튼 거리 ≤ maxDistance**인 점에만 값을 준다 [요약, 미대조: https://www.npmjs.org/package/@sabaki/influence].
- 미아이: "Two points related to each other such that if one player takes one of them, the opponent will take the other one." [요약, 미대조: https://britgo.org/node/1373]. 선수(sente)와 그 값 셈 [요약, 미대조: https://dfan.org/blog/posts/2025/08/21/when-is-a-move-sente/].

**옮길 것.**
- **영향 = 먼저 닿기 차이.** 칸마다 (d4_적 − d4_우리)를 영향으로 둔다. 큰 양수는 우리 땅, 0 근처는 전선이다. 5/21의 교훈은 "외딴 돌 하나는 땅이 아니다"다. 우리 말로는 "적 쪽으로 혼자 튀어나온 하베스터는 우리 땅이 아니다"이고, 3절·4절과 같은 결론이다.
- **미아이.** 하베스터의 위협 칸 둘을 우리 수비 일꾼 하나가 둘 다 T_us ≤ T_e − 1로 덮으면, 적이 하나를 잡을 때 우리가 다른 것을 잡을 필요조차 없다. 지금 움직이지 않는다. 적이 수비 일꾼 하나로 못 덮는 두 번째 위협을 만들 때(양쪽 공격) 비로소 응수한다(추론).
- **선수와 후수.** 적 일꾼을 죽이는 지뢰는 상대에게 30 Ti 이상을 다시 쓰게 만든다. 그래서 선수에 가깝다. 장벽 고리는 아무것도 강요하지 않는 후수다. 위협의 값이 우리 반격(적 줄 끊기)의 값보다 작으면 응수하지 않고 반격한다(tenuki). 위협의 값은 "그 하베스터가 남은 라운드에 낼 Ti + 줄이 끊겨 멈추는 하베스터 수"로 잰다. 이는 `docs/alext-decision-study-2026-12-01.md` 7.3의 "위협을 피해 크기로"와 같은 통화다.

**맞지 않는 점.** 바둑 돌은 놓으면 움직이지 않고 시야가 완전하다. 바둑의 "영향"은 돌의 힘이고 우리 "영향"은 이동 유닛의 거리라 판마다 바뀐다. 매 라운드 다시 셈해야 한다(4방향 BFS 두 번, 맵 ≤ 1,056칸).

## 8. 우리 봇에 넣을 규칙 (순위)

순위는 (사용자가 본 패배와의 직접성) × (이 엔진에서 선다는 근거) ÷ (짓는 비용)이다(추론). "시험"은 `docs/change-process.md`의 스위치 작동 확인(켜졌나 → 제 몫 → 상대 반응)을 따른다. 판을 돌리는 일은 짓기 에이전트가 한다(이 글은 판을 돌리지 않았다).

### 규칙 1. 하베스터 고리 거리 우위 수비 (사용자 + Halite IV)
- **꼴.** 값이 큰 하베스터부터(코어 앞 첫 하베스터와 첫 컨베이어가 먼저) h마다 T_e(h) = min_보인 적 d4(e, P(h)) + 1을 매 라운드 센다. 우리 일꾼 중 하나라도 응수 칸(P(h) 가운데 적 쪽 칸 곁)에 T_us ≤ T_e(h) − 1이 아니면, T_us가 가장 작은 자유 일꾼 하나를 h와 적 사이의 전선 칸(먼저 닿기 차이가 0인 칸)으로 보낸다. 응수는 적의 다음 칸 지뢰(규칙 4) 또는 가시 칸 채우기(규칙 3)다. 적 수가 k면 수비 일꾼도 k까지다(Halite IV).
- **근거.** Halite IV 0Zeta(원문). 1절의 마감 셈: 짓기 응수는 한 라운드 앞서야 하고 치료 응수는 9라운드 여유가 있다. 사용자의 6ffd100a 관찰.
- **어긋나는 점.** 여러 적이 동시에 오면 무너진다(Halite IV의 기록). 안 보이는 적은 마지막 위치에서 지난 라운드만큼 넓혀 다룬다.
- **시험.** (1) 해독기로 우리가 하베스터를 잃은 서버판마다, 그 적 가시가 지어지기 전 라운드들에서 T_us와 T_e를 다시 센다. "T_us ≤ T_e − 1이었는데도 잃음"과 "아니었음"을 나눈다. 앞의 것이 많으면 응수 짓기가 문제이고, 뒤의 것이 많으면 이 규칙이 그 판들을 덮는다. (2) 스위치는 켜질 때 `dl guard.dist h=… te=… tus=…`를 남긴다. TF·Clankers 퍼핏으로 sognefjord·hallands·samso에서 켜짐 수와 하베스터 생존 라운드를 본다.

### 규칙 2. 길목과 끊는 점에 지뢰 (generals EklipZ + Tron a1k0n)
- **꼴.** 우리 하베스터 무리와 적 진영 사이의 걷기 그래프(우리 건물 포함, 컨베이어는 지나감)에서 끊는 점, 또는 최소 정점 절단을 센다. 그 칸에 지뢰를 둔다. 절단 크기가 작은 지도(aland 2, tjorn 3, dovre·senja 4)에서는 하베스터마다의 수비(규칙 1)를 절단 칸 수비로 바꾼다.
- **근거.** "a choke can always be defended one turn later"(EklipZ, 원문)와 a1k0n의 chamber tree(원문). 지뢰는 숨어 있어 적의 길 찾기가 피하지 못한다(`florent-docs.md:1276`).
- **어긋나는 점.** 발사대가 길목을 건너뛴다(던지기 r² 26). 다만 던져서 지뢰 위에 떨어져도 터진다(`florent-docs.md:1104`). `bots/v15/choke.py`(v61)가 지도별 고정 칸으로 이미 하고 있다. 새것은 "그 판의 우리 건물로 생긴 **동적** 끊는 점"이다.
- **시험.** 정적: 해독한 서버판의 적 빌더 침입 경로가 동적 끊는 점을 몇 번 지났나를 센다(돌리지 않음, 해독만). 동적: `choke.mines` 켠 판과 끈 판을 같은 씨앗 짝으로 비교한다(`docs/alext-decision-study-2026-12-01.md` 7.4).

### 규칙 3. 하베스터 둘레 8칸 메우기 (쿼리도: 벽이 칸을 먹는다)
- **꼴.** 가시는 h의 둘레 8칸에 서야만 h를 친다. 그 8칸이 모두 건물(우리 컨베이어·장벽·하베스터)이나 벽이면 어떤 가시도 h를 못 친다. 코어 앞 첫 하베스터만 빈 둘레 칸을 장벽(3 Ti, +1%)으로 메운다. 장벽은 걸음을 막으므로 우리 일꾼의 4방향 출입 칸 하나는 컨베이어로 남긴다.
- **근거.** 엔진의 가시 범위와 짓기 규칙(1절). 쿼리도는 벽이 칸 사이에 서지만 우리는 칸을 먹는다. 그래서 "칸을 먼저 먹는 것"이 "길을 늘리는 것"보다 직접적인 수비다. 사용자가 본 O(1)·708fcbb3의 "벽을 유동적으로"가 이 방향이다(관찰 출처: 사용자, 리플레이 확인 전).
- **어긋나는 점.** 컨베이어는 20 HP다. 메운 고리의 컨베이어는 그 컨베이어의 둘레에 선 가시에 맞는다(+5라운드). 그래서 하베스터는 살아도 줄은 끊긴다. 고리는 줄 첫 칸까지 덮어야 값이 있다. 광석 칸에 가시를 지을 수 있는지는 미확인이다(못 지으면 광석 칸은 이미 메워진 칸이다). Sentinel(직선 5)·Gunner는 이것으로 못 막는다.
- **시험.** 정적 셈: 15개 지도에서 코어 앞 첫 하베스터의 빈 둘레 칸 수 = 드는 장벽 수와 Ti. 해독: 서버판에서 적 가시가 그 둘레 칸에 선 비율(높으면 값이 큼). 판: 켠 판에서 그 하베스터가 r200에 살아 있는 비율.

### 규칙 4. 적이 다음에 밟을 칸에 반응 지뢰 (MIT BC26)
- **꼴.** 보이는 적 빌더가 멈춰 있거나 우리 하베스터 쪽으로 오면, 그 빌더의 4방향 다음 칸 가운데 "우리 하베스터의 P(h)로 가는 최단 길 위의 칸"에 지뢰를 둔다. 4방향이라 후보는 넷 이하이고, 벽·건물 곁이면 더 적다.
- **근거.** BC26 p.15·p.22(원문): 기다리는 함정이 이기고, 30 대 40–50의 교환이었다. 우리 교환은 6 대 30+(+그 빌더가 지을 57–173 Ti)라 더 좋다. Clankers의 지뢰 242킬 중 160이 맨해튼 1에서 놓였다(`bots/v15/rmine.py` 머리말, 서버 해독).
- **어긋나는 점.** 우리 지뢰는 그 칸만 터진다(BC26은 곁 칸도). 그래서 다음 칸 예측이 맞아야 한다. 짓기에 한 라운드가 들어 T_us가 한 칸 앞서야 한다(1절). v99 `mines.react`가 이미 있다. 이 규칙이 더하는 것은 "최단 길 위 칸을 먼저"라는 고르기 순서다.
- **시험.** v99 켜짐 줄(`rmine`)에서 놓은 지뢰 중 터진 비율을, "최단 길 위 칸" 고르기 전과 후로 비교한다. 같은 씨앗 짝, Clankers·TF 퍼핏.

### 규칙 5. 장벽 칸은 "적 길 증가 − 우리 수비 길 증가"로 고르기 (쿼리도)
- **꼴.** 후보(적 빌더 곁, 기존 벽·건물 곁, 우리 줄 곁)마다 장벽을 놓았다고 치고 d4(적 → P(h))의 증가와 d4(우리 수비 → 응수 칸)의 증가를 센다. 증가는 min(우회, 부수기 15라운드, 던지기)로 막아 둔다. 차이 ÷ Ti가 가장 큰 칸 하나를 고른다. 차이가 T_e를 T_us 위로 올리는 데 필요한 양보다 작으면 짓지 않는다.
- **근거.** `WallFirstMax`(원문)와 gorisanson의 후보 줄이기(원문). 그러나 `WallFirstMinmax`가 약했다는 기록이 있다. 그래서 우리 쪽 증가는 수비 길에만 건다.
- **어긋나는 점.** 쿼리도와 달리 완전 봉쇄가 합법이고 장벽은 부서진다. 적은 지뢰를 못 보지만 장벽은 본다. 길을 늘리면 적은 다른 하베스터로 간다. 그래서 하베스터 전체의 min T_e로 재야 한다.
- **시험.** 정적: 서버판 적 침입 경로에서 이 점수로 고른 칸이 실제로 적 경로 위였나. 판: 사용자가 본 O(1)의 장벽 칸(48a73b2b)과 이 점수가 고른 칸의 겹침(해독).

### 규칙 6. 위협의 값으로 응수·반격 고르기, 미아이면 응수 안 하기 (바둑 + generals + Halite IV)
- **꼴.** 위협의 값 V = (그 하베스터와 줄이 끊겨 멈추는 하베스터의 남은 라운드 Ti) − (치료로 지킬 수 있으면 치료 비용)이다. 우리 반격의 값 A = 같은 셈을 적 줄에 한다. V < A면 응수하지 않고 반격한다. 수비 일꾼 하나가 위협 칸 둘을 다 T_us ≤ T_e − 1로 덮으면(미아이) 움직이지 않고 경제 일을 이어간다. 가시가 이미 섰고 하나뿐이면 치료(4/라운드 > 3/라운드 평균)로 지킨다. 둘이면 치료로는 못 지키니 버리고 다시 짓는다.
- **근거.** 바둑의 미아이·선수 개념[요약], EklipZ의 "길목은 한 턴 늦게"(원문), 1절의 치료 셈(재현), `docs/alext-decision-study-2026-12-01.md` 7.3.
- **어긋나는 점.** V와 A는 상대가 다시 짓는 속도에 달려 있다. 사용자 관찰대로 TF는 쓴 발사대를 부수고 Pantheon은 지뢰를 고쳐 산다. 숫자로 정하지 말고 "어느 쪽이 큰가"의 비교에만 쓴다(`CLAUDE.md` 노드 트리: 수치 근거 없는 비율 금지).
- **시험.** 해독: 하베스터를 잃은 판에서 그때 우리 반격이 있었나와 적 하베스터 손실을 짝으로 센다. 판: 치료 응수 켬·끔에서 가시 하나에 맞은 하베스터의 생존.

### 규칙 7. 광석 영역은 먼저 닿기로 나누고, 막힌 지도는 생존 모드 (Tron + 바둑)
- **꼴.** 판 시작에 우리 코어·적 코어에서 4방향 BFS를 하고, 광석마다 Δ = d4_적 − d4_우리를 센다. Δ ≥ 2인 광석은 우리 것이라 순서대로 짓는다. |Δ| ≤ 1(전선)은 규칙 1의 T_us ≤ T_e − 1이 서는 경우에만 짓는다. 걷기·던지기 모두 이어지지 않으면 수비 지출을 0으로 한다(oresund의 직선 사격만 예외).
- **근거.** a1k0n Voronoi와 생존 모드(원문). 바둑 5/21의 "외딴 돌은 땅이 아니다"[요약]. generals 위키 "장군과 적 사이의 땅"[요약]. `mapclass`의 `center-contest`(걷기 거리 차 2 이하) 기준과 같은 축이다.
- **어긋나는 점.** 코어 거리는 정적이고 빌더 위치는 매 라운드 바뀐다. 광석 경로는 컨베이어 길이 비용도 있어 Δ만으로 값이 서지 않는다. 경제 순서는 지금 TF 순서 사본(`race_sched`)이 이미 TF 상한에 닿아 있다(`mapclass` 2절). 그래서 이 규칙은 **전선 광석에서 수비를 같이 계산하라**는 데만 쓴다.
- **시험.** 정적: 15개 지도의 전선 광석 목록. 해독: TF·Clankers가 전선 광석을 언제 지었나와 그 하베스터가 잃은 비율.

## 9. 반박 회로

1회차(외부인 시점).
1. 브리프의 "8방향 걷기"를 그대로 썼다면 체비쇼프와 택시를 섞었을 것이다. → 엔진 확인으로 고쳤다(1절, `florent-docs.md:990`).
2. Halite IV "같은 거리"를 그대로 옮기면 한 라운드 늦다. → 1절 마감 셈(짓기 1라운드)으로 T_us ≤ T_e − 1로 고쳤다. 치료 응수는 예외로 9라운드 여유를 적었다.
3. 웹 근거의 절반이 검색 요약이다. → 등급을 [원문]/[요약, 미대조]로 나눴다. 순위의 1·2·4·5위는 원문(GitHub README, a1k0n 사본, 로컬 BC26 PDF)에 기대게 했다. 6·7위의 바둑 부분은 요약뿐이라 개념 차용으로만 쓴다.
4. 규칙 3(고리 메우기)은 출처 게임이 아니라 우리 엔진 셈에서 나온 것이다. 쿼리도는 비유일 뿐이다. → 근거 칸에 그렇게 적었다. 광석 칸에 가시를 지을 수 있나는 미확인으로 남겼다.
5. 순위는 사용자 패배와의 직접성으로 정했지, 판으로 잰 것이 아니다. → 8절 머리에 "추론"으로 표시했다. 각 규칙에 해독 시험(판을 돌리지 않는 첫 단계)을 먼저 두었다.

2회차(반박의 반박). 3의 "요약은 근거로 쓰지 않는다"를 엄격하게 적용하면 바둑 절을 빼야 한다. 그러나 개념(미아이·선수)은 사실 주장이 아니라 꼴의 차용이고, 그 꼴은 1절의 우리 엔진 셈으로 다시 세웠다. 그래서 남긴다. 결론을 바꿀 반박이 더 없어 멈춘다.

## 10. 미확인

- 팀 사이의 유닛 행동 순서(전역 출생 순서인가). 동점 판정이 여기에 달려 있다.
- 광석 칸에 가시·장벽을 지을 수 있나.
- Battlecode 2023–2025 공식 포스트모템, generals 위키, Halite III 우승 글, Lux AI S2 우승 글의 원문(네트워크 막힘). 열리면 5·6절의 [요약]을 원문으로 바꾼다.
