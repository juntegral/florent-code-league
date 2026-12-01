# v105: 순서 뽑기 고침과 복사한 경주 순서 전수 점검 (2026-12-01)

**활성 봇에 들어간 동작 변화 0.** 고친 `extract_sched.py`로 다시 뽑은 순서는 지금 도는 경주 순서 어느 것에도 빠진 짓기·철거·소환이 없었고, 우리 튜플을 올리는 지도가 없었다. 그래서 새 `race_sched_vNN.py`도, 지도별 커밋도 없다. 올리지 않음.

## 1. 뽑기 고침

**문제(옛 `extract_sched.py`).** 철거(`remove_entity`)에는 누가 했는지가 없다. 옛 코드는 그 라운드의 걸음을 마친 뒤의 칸에서 맨해튼 1 안에 선 일꾼에게 철거를 붙였다. 걸음보다 먼저 한 철거는 붙지 않았다(inari TF 일꾼 4가 r983–992에 선을 따라 돌아오며 한 컨베이어 철거 11개 중 6개). 또 한 라운드 안의 수를 철거 < 짓기 < 걸음으로 다시 줄 세워, 걸음 뒤에 그 칸에서 한 철거가 걸음 앞으로 갔다(varanger 일꾼 4 r986–988). v93 `mk93.py`·v100t `ev100t.py`의 `add_removes`·`fix_order`는 이 둘을 손으로 기운 것이다.

**고침(턴 괄호).** 리플레이는 한 라운드 안에서 유닛마다 제 갱신을 일어난 순서대로 싣고 그 유닛의 `bot_output`으로 닫는다(매치 b2425190 game 3 r0–3, r983을 풀어 확인: 코어 괄호 안에 일꾼 `place_entity`, 일꾼 괄호 안에 `move_builder_bot`·`builder_build`+`place_entity`·`remove_entity`, 그 뒤 `bot_output`). 그래서 두 `bot_output` 사이의 갱신은 뒤쪽 유닛의 것이다.

- 코어 괄호의 일꾼 `place_entity` = 소환, `move_builder_bot`·`builder_build` = 그 id의 걸음·짓기(종류·방향은 같은 칸의 `place_entity`).
- 우리 팀 일꾼 괄호의 우리 건물 `remove_entity` = 그 일꾼의 철거. 같은 괄호에 그 건물의 체력 감소나 `mine_triggered`가 있으면 `building_killed`, 건물이 제 괄호에서 사라지면(발사대·가시) `self_remove_<kind>`로 따로 센다. 일꾼이 제 괄호에서 사라지면 자폭(죽은 라운드).
- 한 라운드 안의 수는 리플레이 순서 그대로 둔다. `make_data.py`도 라운드로만 (안정) 정렬하게 고쳤고, 시험이 부르게 `seat_of()`로 떼어 냈다.
- 감사 29개 서버 리플레이(`res/audit.jsonl`)에서 우리 팀의 철거 중 붙지 않은 것(`destroy_unattributed`) 0.

**시험** `experiments/2026-11-29-v61-race/test_extract_sched.py`(4개 통과):

- b2425190 game 3 팀 B(TF, inari 코어 (40,11))를 다시 뽑아 `seat_of`로 접으면 `race_sched_v100t`의 inari (40,11)와 소환·죽음·모든 일꾼의 수가 같다. 다른 점은 r989 같은 칸에서 한 철거 둘의 순서뿐이다(리플레이 (34,5)→(35,4), v100t 손 끼움은 반대). 철거는 쿨다운이 없어(`fcode` `destroy()` 설명) 걸음·짓기 사이의 철거 묶음은 서로 바꿔도 같으므로 시험은 그 묶음만 정렬해 견준다. r983–992 일꾼 4의 철거 11개, `other` 비어 있음, 서버 튜플 75,310 / 50 / 73,253도 확인한다.
- game 4(varanger (32,32))도 v100t와 같다(`fix_order` 없이).
- 놀이로도 맞다: 다시 뽑은 자리 B 순서를 빈 봇 상대로 두면 inari 75,310 / 50 / 73,253, varanger 64,440 / 27 / 248 = 서버 TF(`res/play_rex.jsonl`).
- 점검기의 힘: 옛 뽑기 결과를 같은 비교에 넣으면 inari 빠진 철거 6개(r984, 989×2, 990, 991, 992), varanger 순서 어긋남 1을 잡는다(`res/oldnew.txt`, `oldnew.py`).

## 2. 전수 점검

`experiments/2026-12-01-v105-extractor-audit/audit.py`: `race_sched*.py` 14개 표(merge 뒤 들어온 v100u 포함)의 자리마다 `src`의 서버 리플레이(디스크에 없던 23판은 `fcode match replay`로 받음, 잘린 이름은 같은 매치에서 지도 파일과 맞는 판)를 다시 뽑아 우리 자리로 옮기고(같은 자리 / 점대칭), 같은 소환(라운드, 칸)의 일꾼끼리 견준다. 견주는 범위는 실제로 도는 데까지: 자리 cap(`seat["race"]["sched_cap"]`, 없으면 `mapcfg` `race.sched_cap`), 없으면 경주 지도는 한 판 전체, 어느 지도도 안 쓰는 표는 우리 자료의 끝. 튜플은 지금 `bots/v15`(입구 `main_v75.py`, `mkup.py`)를 빈 봇 상대로 seed 1에 한 판씩 두었다(`play.py`, 한 번에 한 판, 리플레이는 풀고 바로 지움). 끝까지 가는 순서는 r1000 튜플(모은 Ti, 하베스터, 쌓인 Ti), cap이 있는 여는 순서는 cap 라운드 튜플을 원본 팀의 서버 튜플과 견준다(빈 봇 상대에서는 cap 뒤 보통 놀이가 빈 코어를 깨 판이 r190–264에 끝나므로 r1000 튜플은 비교가 안 된다).

표(지금 도는 자리만; 14개 표의 44자리 전체는 `res/table.md`):

| 표 | 지도 | 자리 | 원본(팀, 옮김) | 범위 | 빠진 짓기·철거 | 빠진 걸음(안 / 꼬리) | 더 있는 수 | 순서 | 우리(빈 봇) | 원본 서버 | 우리가 낮나 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v100u | varanger | A | 1b4483b5 g2 B, 점대칭 | r1000 | 0 | 0 / 0 | 0 | 0 | 64,470 / 28 / 253 | 64,470 / 28 / 253 | 아니오 |
| v100u | varanger | B | 1b4483b5 g2 B | r1000 | 0 | 0 / 0 | 0 | 0 | 64,470 / 28 / 253 | 64,470 / 28 / 253 | 아니오 |
| v100t | inari | A | b2425190 g3 B, 점대칭 | r1000 | 0 | 0 / 0 | 0 | 0 | 75,310 / 50 / 73,253 | 75,310 / 50 / 73,253 | 아니오 |
| v100t | inari | B | b2425190 g3 B | r1000 | 0 | 0 / 0 | 0 | 0 | 75,310 / 50 / 73,253 | 75,310 / 50 / 73,253 | 아니오 |
| v92 | oresund | A | 1fb5195b g2 A | r1000 | 0 | 0 / 0 | 0 | 0 | 25,340 / 8 / 214 | 25,340 / 8 / 214 | 아니오 |
| v92 | oresund | B | 44d6c610 g2 B | r1000 | 0 | 0 / 0 | 0 | 0 | 25,340 / 8 / 214 | 25,340 / 8 / 214 | 아니오 |
| data | gotland | A | c914a9fc g6 B, 점대칭 | r1000 | 0 | 0 / 0 | 224 | 0 | 45,550 / 17 / 185 | 44,810 / 17 / 193 | 아니오(모은 Ti +740) |
| data | gotland | B | c914a9fc g6 B | r1000 | 0 | 0 / 0 | 224 | 0 | 45,550 / 17 / 185 | 44,810 / 17 / 193 | 아니오 |
| v78 | aland | A | 7184a3a4 g1 B, 점대칭 | r14 | 0 | 0 / 0 | 0 | 0 | 30 / 3 / 255 | 30 / 3 / 255 | 아니오 |
| v78 | aland | B | 2bdec660 g3 B | r14 | 0 | 0 / 0 | 0 | 0 | 30 / 2 / 261 | 30 / 2 / 171 | 아니오 |
| v78 | hallands | A | 96f7bef4 g6 A | r10 | 0 | 0 / 0 | 0 | 0 | 0 / 1 / 292 | 0 / 1 / 261 | 아니오 |
| v78 | hallands | B | f6a1591d g4 A, 점대칭 | r14 | 0 | 0 / 0 | 0 | 0 | 0 / 0 / 308 | 0 / 0 / 364 | 쌓인 Ti만 −56 |
| v82 | sognefjord | A | 3118cb40 g5 A | r70 | 0 | 0 / 5 | 0 | 0 | 450 / 6 / 214 | 450 / 6 / 79 | 아니오 |
| v82 | sognefjord | B | ca6e028a g6 B | r70 | 0 | 0 / 11 | 0 | 0 | 450 / 6 / 219 | 450 / 6 / 121 | 아니오 |
| v84 | tjorn | A | 558aed11 g3 A | r70 | 0 | 0 / 0 | 0 | 0 | 150 / 5 / 199 | 150 / 5 / 199 | 아니오 |
| v84 | tjorn | B | v70 손 순서 | – | 리플레이 없음 | | | | | | |

- **지금 도는 16자리 중 리플레이가 있는 15자리 모두 빠진 짓기·철거·소환 0, 순서 어긋남 0.** 끝까지 가는 순서(varanger, inari, oresund)는 빈 봇 상대 r1000 튜플이 원본 서버 튜플과 숫자 하나까지 같다.
- 도는 데 쓰이지 않는 옛 표(data varanger·inari·oresund, v83, v90, v93, v100t varanger)도 빠진 짓기·철거 0. v100u(다른 에이전트가 이 작업 중에 넣은 TF 최신 varanger, 매치 1b4483b5 g2)는 손으로 더한 철거 (22,34) r100과 손 순서 고침 8개까지 새 뽑기와 같다(빠짐 0, 순서 0). v93 inari는 `mk93.py`의 손 끼움 6개가 새 뽑기와 같다. inari의 r983–992 철거 걷기는 TF의 서버 v70–71 판부터 나오고, 그 앞 순서(data, v83, v90)에는 없어 빠질 것도 없었다.
- **gotland의 "더 있는 수 224·죽음 7"**은 뽑기 문제가 아니라 일부러 한 손질이다(`race_sched_data.py` 머리말, `experiments/2026-11-30-v77-newtf/mkgot.py`): 일꾼 1–7은 마지막 수 뒤에 죽고, 일꾼 0의 r400 뒤 맥박은 예산 맥박 `("q", ..., keep 50)` 하나다(펼치면 리플레이에 없는 라운드 112개 × 철거·짓기). 그 결과 빈 봇 상대 모은 Ti가 원본보다 +740이다. 손질을 뺀 순수한 다시 뽑기는 42,260 / 17 / 10,870(`res/play_rex.jsonl`)으로 더 낮다.
- **빠진 걸음은 모두 "꼬리"**다: 그 일꾼의 마지막 짓기 뒤 cap까지의 걷기(sognefjord A r66–70 5개, B r62–70 11개; dovre v66 63개, dovre는 `mapcfg`에 `race.sched`가 없어 안 쓰임). `make_data.py`가 "짓지 않는 걷기는 Ti를 주지 않는다"며 일부러 자른 것이고 뽑기가 놓친 것이 아니다. 꼬리를 되살린 sognefjord는 빈 봇 상대 r1000에서 A 15,080(지금 17,990), B 14,860(지금 14,350)으로 한쪽은 내리고 한쪽은 올렸다. cap 뒤는 보통 놀이(`race.adopt`)라 이 차이는 뽑기와 상관없는 놀이의 흔들림이고 seed 1 한 판이라 근거로 쓰지 않는다(판단: 바꾸지 않음).
- **hallands B 쌓인 Ti −56(r14)**도 순서 밖이다. 우리 봇은 r8에 (27,27)에 일꾼을 하나 더 소환한다(순서의 다섯째 소환은 r64). 순서의 짓기(r12 (26,28), r14 (27,28) 컨베이어)와 소환 0–3은 TF와 같은 라운드·칸이다. 이 일꾼은 hallands B의 다른 스위치(v100t 안내의 "hallands B gated orth ring")에서 온 것으로 보이며(미확인), 뽑기 고침으로는 바뀌지 않는다.
- 리플레이 없음: v70/v80/v84 tjorn B(손 순서), v74 varanger(인형 리플레이). 셋 다 서버 원본이 없다.
- 데이터 varanger(data) 일꾼 4 죽음 983 vs 리플레이 988: v63 손질("varanger builder 4 self-destructs at r983", `race_sched_data.py` 머리말). 안 쓰이는 표다.

## 3. 다시 만든 순서

없음. 고친 뽑기로 우리 튜플이 오르는 순서가 없다(1절의 손 기움(v93·v100t·v100u)이 이미 inari·varanger의 유일한 손실을 메웠고, 나머지 표에는 손실이 없었다). 그래서 지도별 안전 점검(RUSHT·CUTT·거울 seed 1–2, 두 자리)도 돌릴 것이 없다. 봇 코드는 바뀌지 않았다. `tools/upload_lint.py`(현재 `bots/v15`로 만든 v75 폴더) 0 문제, `tools/params_lint.py` 0 위반.

## 4. 덧붙여 본 것

- sognefjord B 첫 판(빈 봇 상대)에서 우리 쪽 시간 초과 1(가장 긴 턴 10,512 µs). 같은 판을 다시 두니 가장 긴 턴 2,709 µs, 시간 초과 0. 다른 에이전트 여섯이 코어를 채우는 동안의 부하로 보인다(미확인). 활성 봇의 sognefjord B 최장 턴은 따로 볼 만하다.
- 실행기(`race_sched.RaceBuilder.turn`)는 한 라운드에 걸음이나 짓기 하나만 하고 나머지는 다음 라운드로 미룬다(철거만 공짜). 같은 라운드에 걷고 지은 원본 수는 우리 쪽에서 한 라운드 늦는다. 끝까지 가는 세 지도가 서버 튜플과 같으므로 지금 순서들에서는 손실이 없다. 바꾸면 모든 경주 지도가 바뀌므로 손대지 않았다.

## 재현

```
python3 -I experiments/2026-11-29-v61-race/test_extract_sched.py
cd experiments/2026-12-01-v105-extractor-audit
python3 -I audit.py res/audit.jsonl > res/audit.txt          # 리플레이 폴더: FLORENT_REPLAYS(os.pathsep), 뽑기 캐시: V105_SCR
python3 -I ../2026-11-29-v37/mkup.py SCR/up --src ../../bots/v15
python3 -I play.py SCR/up/v75 SCR/play res/play_ours.jsonl varanger:A varanger:B inari:A inari:B oresund:A oresund:B gotland:A gotland:B aland:A aland:B hallands:A hallands:B sognefjord:A sognefjord:B tjorn:A tjorn:B
python3 -I table.py res/audit.jsonl res/play_ours.jsonl > res/table.md
python3 -I audit.py --seat race_sched_v100t inari 40 11 SCR/rex_inari_B.json   # 다시 뽑은 자리, play.py MAP:SEAT:JSON으로 둔다
python3 -I oldnew.py inari OLD.json REPLAY B     # OLD.json = git show 6dfd5ca:.../extract_sched.py 의 출력
```
