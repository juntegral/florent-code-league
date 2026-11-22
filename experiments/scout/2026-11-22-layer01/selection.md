# 정찰 층 2의 판 고르기 제안: S1, S2 (2026-11-22)

- 이 문서는 고른 판을 **아무도 읽기 전에** 커밋한다(`docs/scout-method.md` 2절 "판 고르기(규칙, 해독 전에 고정)"). 아래 판들은 층 0의 자동 검출기(`scene_table.py`)만 거쳤다. 깊게 읽은 판은 없다. 예상도 아직 쓰지 않았다.
- 고르기는 코드로 했다: `python3 -I experiments/scout/2026-11-22-layer01/select.py` → `selection.txt`, `selection.json`. 규칙의 원문은 `select.py` 머리말이다. 아래는 그 규칙을 그대로 옮긴 것이다.
- 입력: 장면 표 `scene_games.jsonl`(`scene_table.py`), 버전 안정성 `stability.txt`, 래더 `loop/ladder/20261121T233325Z-ladder.json`.

## 1. 적용한 규칙

`docs/scout-method.md` 2절의 규칙에, 그 절이 정하지 않은 자리를 아래처럼 미리 채웠다(굵은 글씨가 채운 자리).

- R1 팀: 래더 1–8위. 레이팅이 높은 팀부터 본다.
- R2 판: 우리가 없는 판이다. 상대가 래더 상위 절반이다. **상위 절반 = 받아 둔 50팀 가운데 1–25위**(`ops/config.json` ladder_limit 50이라 래더 전체 길이는 모른다. 전체가 더 길면 1–25위는 진짜 상위 절반보다 센 쪽이라 보수적이다). 따로 둔 판과 채점용 맵 판은 열지 않는다(`scene_table.pool()`: `tools/replay/holdout.py`, `graphfeat.refuse_holdout`를 **두 팀 모두에** 적용).
- R3 버전 안정: 그 판의 그 팀 버전이 디스크의 판 셋 이상에 나온다(**우리가 낀 판도 센다**: 버전은 제출물의 성질이다. `stability.txt`의 "all").
- R4 장면:
  - S1: 그 팀 자리에 HOME_CUT(`scene_table.py` 정의)이 있고, **끊긴 라운드 ≤ 97**. 97은 우리 약한 네 상대 패배 90판의 첫 끊김 라운드의 90번째 백분위(가장 가까운 순위)다(`selection.txt:1`, 원자료 `experiments/2026-11-20-replay-reading/detect.jsonl`). S1이 묻는 것은 이른 끊김이다. 우리 판에서 stock60 전에 끊기면 81판 중 8판만 이겼다(`experiments/2026-11-20-replay-reading/record.json` "win_rate_by_first_cut_180_games").
    - 처음에는 "그 팀의 stock60 전"으로 걸렀다. stock60(ammo//2 + voltium ≥ 60)은 우리 봇의 문턱이다. 볼티움을 바로 탄약으로 바꿔 쏘는 팀은 거기에 닿지 않는다. 그래서 그 기준은 601라운드의 끊김도 통과시켰다. 어떤 판도 읽기 전에 라운드 창으로 바꿨다.
  - S2: R2의 모든 판에 장면이 있다(센 팀끼리의 결과). **이긴 판은 그 팀이 R2–R3에서 이긴 판 가운데 가장 흔한 승리 조건으로 끝난 판이고, 진 판은 진 판 가운데 가장 흔한 조건으로 끝난 판이다.**
- R5 팀마다 이긴 판 하나와 진 판 하나를 고른다. 한 질문의 네 판(두 팀)은 서로 다른 맵에 있다.
- **R6 두 질문은 판을 나누지 않는다.** S2는 S1(본판과 예비판)을 고른 뒤에 고르고, S1의 판을 건너뛴다. 판 하나는 질문 하나로만 읽는다.
- **팀 안에서 순서 가르기**(읽기 전에 고정):
  - T1 이긴 판과 진 판이 같은 버전이면 먼저 고른다(한 봇의 두 결과가 된다).
  - T2 S1에서 이긴 판은 20라운드 안에 회복한 판, 진 판은 회복하지 못한 판을 먼저 고른다. S1 (나)가 묻는 경우다.
  - T3 두 판의 상대 순위 합이 작은 쪽(센 상대)이 먼저다.
  - T4 더 늦게 끝난 판이 먼저다. 그 팀의 지금 버전에 가깝다.
  - T5 gid.
- 남은 맵으로 짝을 못 만드는 팀은 건너뛰고 다음 팀으로 간다. 예비판은 남은 팀으로 같은 절차를 이어 두 짝을 더 고른다. 본판 맵과도, 예비판끼리도 겹치지 않게 한다. 그런 짝이 없으면 본판 맵과 겹치는 것을 허용하고 표시한다. 이번에는 두 질문 모두 그렇게 됐다. 열 수 있는 맵이 7개뿐이기 때문이다(dovre, fano, hallands, heimaey, oresund, senja, tjorn: `scene_table.txt:142-153`. oresund에는 상위 8팀 판이 드물다).

## 2. S1 제안 (본진 줄을 지키거나 되살리는 법)

| 역할 | 팀(순위) | 결과 | 버전 | match id | 판 | 맵 | 상대(순위) | 승리 조건, 길이 | 장면(HOME_CUT) | 근거 |
|---|---|---|---|---|---|---|---|---|---|---|
| 본 | we eat rocks (1) | 이김 | v502 | d2c6731b-b856-4750-a9b3-ecafe3249bf8 | 2 | fano | Pantheon (3) | core_destroyed, 416 | r61, 코어 블록에서 3칸, spike, conn 1→0, 20라운드 안 회복 | `selection.txt:12` |
| 본 | we eat rocks (1) | 짐 | v502 | 9e233b0c-a39f-4dd0-b3c2-ae33966efdec | 4 | heimaey | Pantheon (3) | core_destroyed, 440 | r40, 2칸, spike, conn 1→0, 회복 없음 | `selection.txt:13` |
| 본 | Merch Trader (2) | 이김 | v148 | bfdb1de7-3336-49fd-99af-519b08658faf | 5 | senja | Erebus (9) | titanium_collected, 1000 | r86, 7칸, spike, conn 6→5, 회복 없음 | `selection.txt:14` |
| 본 | Merch Trader (2) | 짐 | v148 | 4ef95880-cbe2-4c57-9c21-3615a706d8f1 | 3 | hallands | we eat rocks (1) | titanium_collected, 1000 | r42, 4칸, spike, conn 2→0, 회복 없음 | `selection.txt:15` |
| 예비 | Pantheon (3) | 이김 | v23 | 9e233b0c-a39f-4dd0-b3c2-ae33966efdec | 1 | tjorn | we eat rocks (1) | core_destroyed, 782 | r16, 4칸, spike, conn 1→0 | `selection.txt:17` |
| 예비 | Pantheon (3) | 짐 | v23 | 100fa4d0-ad53-411e-a3d2-31ee2b0f6467 | 3 | hallands* | we eat rocks (1) | titanium_collected, 1000 | r74, 7칸, spike, conn 1→0 | `selection.txt:18` |
| 예비 | Cookie SE (5) | 이김 | v28 | ef2d27c4-ee64-4478-aa02-fb1f914f24a7 | 4 | senja* | we eat rocks (1) | core_destroyed, 282 | r43, 3칸, spike, conn 3→1, 20라운드 안 회복 | `selection.txt:19` |
| 예비 | Cookie SE (5) | 짐 | v28 | eed7212c-8724-4de6-8250-6269ead2120a | 2 | fano* | we eat rocks (1) | titanium_collected, 1000 | r79, 3칸, spike, conn 4→3 | `selection.txt:20` |

`*` = 본판 맵과 겹침(겹치지 않는 짝이 없었다). 모든 본판·예비판은 R2(상대 1–9위), R3(버전 판 수: we eat rocks v502 30, Merch Trader v148 90, Pantheon v23 134, Cookie SE v28 121, `stability.txt`), R4(끊긴 라운드 ≤ 97)를 만족한다. TF(4위)는 남은 맵으로 짝이 없어 예비판에서 빠졌다(장면이 있는 판: 이긴 판 6, 진 판 2, `selection.txt:6`).

## 3. S2 제안 (상위 팀은 어떻게 이기나)

| 역할 | 팀(순위) | 결과 | 버전 | match id | 판 | 맵 | 상대(순위) | 승리 조건, 길이 | 근거 |
|---|---|---|---|---|---|---|---|---|---|
| 본 | we eat rocks (1) | 이김 | v413 | 0d2e0eaa-4a1c-4c39-bf51-8318df2f03b4 | 7 | tjorn | Merch Trader (2) | core_destroyed, 213 | `selection.txt:32` |
| 본 | we eat rocks (1) | 짐 | v413 | 0d2e0eaa-4a1c-4c39-bf51-8318df2f03b4 | 2 | fano | Merch Trader (2) | core_destroyed, 506 | `selection.txt:33` |
| 본 | Merch Trader (2) | 이김 | v174 | c6e57173-31cb-453e-896d-8a982d336a2d | 3 | dovre | we eat rocks (1) | titanium_collected, 1000 | `selection.txt:34` |
| 본 | Merch Trader (2) | 짐 | v174 | 2ecff1f3-20af-4acc-9f26-148da2bc2c1c | 4 | heimaey | we eat rocks (1) | core_destroyed, 300 | `selection.txt:35` |
| 예비 | Pantheon (3) | 이김 | v23 | f7d45ad3-7894-441d-a657-f21f26dbb02f | 5 | senja | we eat rocks (1) | core_destroyed, 449 | `selection.txt:37` |
| 예비 | Pantheon (3) | 짐 | v23 | 59235f4e-1505-4e63-9068-0dc17a472b65 | 5 | hallands | we eat rocks (1) | core_destroyed, 433 | `selection.txt:38` |
| 예비 | TF (4) | 이김 | v16 | 23b133db-cd06-4bc2-97dc-4ebd6cea9260 | 6 | fano* | we eat rocks (1) | core_destroyed, 195 | `selection.txt:39` |
| 예비 | TF (4) | 짐 | v16 | 23b133db-cd06-4bc2-97dc-4ebd6cea9260 | 3 | tjorn* | we eat rocks (1) | core_destroyed, 613 | `selection.txt:40` |

승리 조건 R4: we eat rocks는 이긴 판·진 판 모두 core_destroyed가 가장 흔하다. Merch Trader는 이긴 판이 titanium_collected, 진 판이 core_destroyed다(`selection.txt:23-24`). 버전 판 수: we eat rocks v413 17, Merch Trader v174 11, Pantheon v23 134, TF v16 17(`stability.txt`). 본판 넷 가운데 셋이 we eat rocks 대 Merch Trader다. 1·2위가 서로 많이 뒀기 때문이다(`scene_table.txt:131-132`: 두 팀 판의 88%, 89%가 1–8위 상대).

## 4. 질문을 바꿀 만한 놀라움 (표에서)

- **상위 팀도 우리만큼 자주 끊긴다. 갈리는 곳은 끊긴 뒤다.** 따라서 S1의 (다) "애초에 닿지 못하게 하나"는 가능성이 낮다.
  - HOME_CUT이 난 판의 비율: 상위 8팀 60–91%, 우리 72%, 상위 8팀 상대로는 78%(`scene_table.txt:18-28`).
  - 이른 끊김(≤ 97)의 비율: 상위 8팀 31–69%, 우리 56%(`scene_table.txt:33-43`).
  - 이른 끊김 뒤의 승률: we eat rocks 68/111(61%), TF 6/8. 우리는 49/423(12%), 상위 8팀 상대로 11/221(5%)이다(`scene_table.txt:33,36,41,43`).
- **회복(conn이 끊기기 전 수로 돌아옴)은 상위 팀이 이기는 방식이 아니다.**
  - 20라운드 안 회복: we eat rocks 20/200(10%), 상위 8팀 10–42%, 우리 21%(`scene_table.txt:18-26`).
  - we eat rocks는 20라운드 안에 회복하지 못한 판 174판 가운데 104판을 이겼다(`scene_table.txt:18`). 같은 경우 우리는 410판 중 63판이다(`scene_table.txt:26`).
  - 그래서 S1의 (나) "끊긴 뒤 다르게 답하나"의 답은 줄을 되살리는 것보다 다른 데 있을 것이다(추론). 질문을 이렇게 고치기를 제안한다. **"S1′: 이른 끊김 뒤에 상위 팀은 무엇으로 판을 이길 수 있게 유지하나(줄 복구가 아니라면 무엇인가)."** 바뀌는 결정은 같다(논증 4의 경제 쪽 후보, I6 H6·H7). 다만 후보의 종류가 `line.heal`·`line.rebuild` 쪽에서 벗어날 수 있다.
- **상위 팀의 줄을 끊는 수단은 거의 스파이크다.** Pantheon 66/66, Cookie SE 40/40, AlphaDuck 20/20이다. 우리 줄은 빌더 공격으로도 206/541번 끊긴다(`scene_table.txt:47-57`). 우리가 만나는 상대의 꼴이 상위 팀끼리의 판과 다르다는 뜻이다. S1의 장면을 견줄 때 맞추어야 할 조건이다.
- **상위 팀은 처음부터 싸운다. 우리는 늦게 닿는다(S2).**
  - 상대 개체에 처음 피해를 준 라운드의 중앙값: 상위 8팀의 이긴 판 13–29, 우리 111(이긴 판)·64.5(진 판), 상위 8팀 상대로 38/35(`scene_table.txt:75-85`).
  - 상위 팀은 스파이크를 판당 중앙값 5–33개 짓고(이긴 판), 대부분 지뢰도 짓는다. 우리는 스파이크 0, 지뢰 0이다(`scene_table.txt:118-128`).
  - 그런데 코어 파괴로 이긴 판의 길이 중앙값은 우리(158)가 we eat rocks(236)보다 짧다(`scene_table.txt:75,83`). 우리가 늦는 것은 마무리가 아니라 첫 접촉이다(추론).
  - 주의: "첫 피해"는 상대 개체가 처음 피해를 입은 라운드다. 자기 진영 옆의 방어 스파이크가 상대 빌더를 친 것도 든다. 그것이 공격인지 방어인지는 층 2에서 볼 일이다.
- **S2: 판정승은 Merch Trader만의 길이다.**
  - Merch Trader의 승리는 titanium_collected 26/34이고, 판 길이 중앙값은 1000이다. 나머지 상위 팀은 이긴 판의 대부분을 코어 파괴로 이겼다. we eat rocks 145/212, Coreflood 21/24, O(1) 10/10이다(`scene_table.txt:61-68`, `scene_table.txt:76`).
  - Coreflood의 코어 파괴 승리는 중앙값 69라운드(최소 61)다. 돌진형이다(`scene_table.txt:80`).
  - 따라서 S2의 답은 하나가 아니다. "재고를 모아 한 번에 친다"와 견줄 상대 꼴이 적어도 셋 있다: 판정형(Merch), 중반 파괴형(we eat rocks), 돌진형(Coreflood). 이 셋을 구분해서 읽어야 한다(추론). 본판은 앞의 둘만 덮는다. 돌진형은 Coreflood가 6위라 본판·예비판에 들지 않았다.
- **상위 팀은 r100에 연결된 수확기가 우리보다 적다.** r100 중앙값은 상위 8팀의 이긴 판 1.5–5, 우리 8이다(`scene_table.txt:103-113`). 경제의 초반 속도는 우리가 지는 자리가 아니다(추론).
- **stock60은 다른 팀에게 중립적인 경제 이정표가 아니다.** 볼티움을 탄약으로 바꿔 쓰는 팀은 거기에 닿지 않는다. 그래서 `scene_table.txt:17`의 `<stock60` 열은 팀 사이를 견주는 데 쓰지 않는다. R4를 바꾼 까닭이 이것이다.
- **자료의 나이.** 디스크에 있는 상위 8팀 판 가운데 가장 늦은 것은 2026-11-21 02:53에 끝났다. 래더 스냅숏(23:33)보다 약 21시간 앞이다. we eat rocks는 버전이 28개이고, 디스크의 마지막은 v508이다(`stability.txt:2,30`). 고른 판이 그 팀의 지금 봇이라는 보장은 없다.
- **표의 범위.**
  - 상위 8팀 행은 상대의 88–100%가 1–8위다. 우리 행은 751판 중 329판만 1–8위 상대다. 견줄 때는 `meowsaurus vs top8` 행을 쓴다(`scene_table.txt:131-141`).
  - lofoten, samso, inari의 상위 팀 판은 모두 따로 둔 판이라 열지 않았다. 세기만 했다(`scene_table.txt:2,7-14`).
