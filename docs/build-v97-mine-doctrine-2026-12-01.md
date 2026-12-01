# v97 짓기: 지뢰 수비 교리 — 생성기 `tools/minelist.py`와 적용(aland·senja, 다른 지도는 목록) (2026-12-01)

실험 폴더 `experiments/2026-12-01-v97-aland-senja/`. **올리지 않음**(메인 세션이 정함). 사용자 판정 2026-12-01(메인 세션 전달): "수비를 정말 지뢰를 이용해서 잘 하던가 아니면 답이 없어" — aland·senja 짓기를 지뢰 수비 교리(생성기 + 적용)로 바꿈.

## 결과 한 줄

__RESULT__

## 1. 서버 기록 (우리 자리 기준 us W–L, 서버 판 v60–v69, `ops/scoreboard_rows.jsonl`, 판 id 중복 제거)

| 지도 자리 | 상대별 W–L |
|---|---|
| aland A | Clankers 1–9 · Merch 0–5 · Fable 0–4 · TF 10–5 · Coreflood 3–1 · Cookie 0–1 |
| aland B | TF 17–3 · Clankers 9–5 · Pantheon 0–3 · Merch 2–2 · Cookie 0–2 · Coreflood 3–0 · Fable 0–1 · O(1) 1–0 |
| senja A | **TF 0–16** · **Coreflood 0–10** · Clankers 6–6 · Pantheon 0–1 |
| senja B | Clankers 11–11 · TF 7–9 · Coreflood 8–3 · Pantheon 0–1 |

v70·v71 판은 이 두 지도에 아직 없다(`record.txt`).

## 2. 진 판 해독 (`loss.py` → 스크래치 `loss_all.jsonl`, 176판 중 패 98판 전부; `summ.py`)

원인 분류(패 수, 코어 킬 수, 첫 침입 라운드 중앙값, 던져 들어옴, 우리 지뢰가 적 일꾼을 죽인 판, 우리 r200 모은 Ti 중앙값):

| 칸 | 패 | 코어 킬 | 첫 침입 | 던짐 | 지뢰 킬 판 | 우리 Ti r200 |
|---|---|---|---|---|---|---|
| senja A TF | 16 | 16 (r156–164, 16판 같은 판) | r17 | 16 | 0 | - |
| senja A Coreflood | 10 | 0 (Ti) | r11 | 0 | 10 (r100부터, 늦음) | 70 |
| senja A Clankers | 6 | 0 (Ti) | r20 | 0 | 0 | 60 |
| senja B TF | 9 | 9 (r138–541) | r17 | 7 | 0 | 1,440 |
| senja B Clankers | 11 | 0 | r46 | 0 | 2 | 1,760 |
| aland A Clankers | 9 | 0 | r70 | 0 | 0 | 520 |
| aland A Merch | 5 | 0 | r37 | 0 | 0 | 380 |
| aland A Fable | 4 | 2 | r29 | 0 | 1 | 500 |
| aland A TF | 5 | 1 | r198 | 0 | 4 | 1,370 |
| aland B TF | 3 | 2 (r500–532) | r46 | 0 | 0 | 390 |
| aland B Pantheon | 3 | 2 | r96 | 0 | 0 | 860 |
| aland B Clankers | 5 | 0 | r109 | 0 | 0 | 870 |

읽은 것(판 이벤트로 확인):
- **senja A 대 TF(0–16):** TF는 r12 (22,13)에 가시, r14·r17 (23,13)·(25,13)에 방벽으로 틈을 막고, r16 (21,14)에 발사대를 지어 **r17·r20에 일꾼 둘을 (18,10)에 던진다**. 그 둘이 (18,9) r26, (24,3) r46, (19,0) r58 센티넬을 짓고 코어가 r27부터 맞아 r156–164에 죽는다. 우리 지뢰는 0개(v79 `antilau.mode`가 발사대를 본 r16에 `land.mines`를 끄고, 그 전에 땅 일꾼(일꾼 1)은 틈까지 가는 중).
- **aland(두 자리):** 길목 지뢰(v61 `choke.mines`)는 r15–32에 깔리지만 **우리 일꾼이 r39–49에 그 칸에 컨베이어를 지으며 지뢰를 지운다**(6acca215_g1: (9,4) r39, (10,4) r41, (4,9) r47, (4,10) r49 지뢰 제거 → 컨베이어). 적 일꾼은 컨베이어 위를 걸어(문서: 컨베이어는 양 팀 통행) r29–70에 들어와 가시로 줄·하베스터를 끊는다. 길목 지뢰가 적을 죽인 판은 aland 패 41판 중 6판.
- **senja A 대 Coreflood:** r11에 (22,13)을 지나 r21부터 우리 코어 곁 (19,6)·(18,6)·(16,4)에 가시. 우리 틈 지뢰는 r68부터(일꾼 1이 방어 분기에 묶임).

## 3. 교리와 생성기 `tools/minelist.py`

근거: 지뢰 6 Ti(비용 배율 ×), 도착하는 적 일꾼에게 40 = 일꾼 HP(`_types.py` MINE_DAMAGE, 문서 Mine: 걸어 들어옴·던져짐·태어남 모두). 침입 일꾼 한 명이 우리 쪽에 짓는 값 57–173 Ti(`experiments/2026-12-01-v91-claim/intruders_summary.txt`). 그래서 **침입자가 짓기 전에 밟는 칸에, 그가 오기 전에** 깔린 지뢰만 값을 한다. 아무도 안 밟는 칸에 다시 까는 지뢰는 낭비다.

생성기(스크립트, 짐작 없음): 서버 판(v≥55) 리플레이를 해독해(캐시) 우리 쪽(우리 코어 중심에 더 가까운 칸)에서 짓기 행동을 한 적 일꾼 = 침입자, 그 첫 짓기까지 밟은 칸 = 접근로. 벽·광석 칸과 **우리 건물이 r400까지 그 지도·자리 판의 15% 이상에 선 칸(우리 줄·짓기 칸)은 뺀다**. 서로 다른 패배 판을 가장 많이 덮는 칸부터 탐욕 선택(같으면 첫 방문 중앙값이 이른 칸), 칸마다 마감 = 덮은 첫 방문 라운드의 20% 분위 − 1, 닿음 = 코어 스폰 고리에서 이웃 칸까지 걸음 수(정적 지도). 목록은 마감 순.

`land.mines` 자리 옵션 **`order`**(v97, `bots/v15/landmine.py`): 목록 순서대로(첫 번째 아직 내 건물이 없는 칸) 깐다. 기본(없으면) 가까운 셋 중 하나 — 다른 지도는 그대로.

생성 결과(`minelist_*.txt`, `.json`; LATE = 마감 < 닿음):

__MINELIST__

## 4. 적용과 스위치 작동 확인

__APPLY__

## 5. 시험

__TESTS__

## 6. 칸별 전/후와 K5 뒤집힐 확률

__K5__

## 7. 한계(숨기지 않음)

__LIMITS__

## 8. 명령 (레포 뿌리, S = 스크래치 `.../scratchpad/v97`)

```
python3 -I experiments/2026-12-01-v97-aland-senja/loss.py all          # 해독 → S/loss_all.jsonl
python3 -I experiments/2026-12-01-v97-aland-senja/summ.py senja          # 진 판 요약
python3 -I experiments/2026-12-01-v97-aland-senja/tiles97.py aland A 4 200
python3 -I tools/minelist.py aland senja --json OUT.json                 # 교리 목록(지도 여럿 가능)
python3 -I experiments/2026-12-01-v97-aland-senja/mkpup97.py REPLAYDIR   # 인형 16개
python3 -I bots/arch/mk.py S/ar && python3 -I experiments/2026-12-01-v97-aland-senja/mk97.py S/ar/v75 S/ar X Y
bash experiments/2026-12-01-v97-aland-senja/batch.sh S 6                 # 인형·관문·새 씨앗·다른 지도
bash experiments/2026-12-01-v97-aland-senja/batch2.sh S 6                # 팔 Y(tjorn·dovre·lofoten)
python3 -I experiments/2026-12-01-v97-aland-senja/minekills.py S/p_X/rep # 지뢰 킬 세기
```
