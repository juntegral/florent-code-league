# 스위치 진단 표본 선택 (디코딩 전에 고정)

선택 규칙 (모두 `ops/results.jsonl`의 표만 사용, 리플레이는 아직 열지 않음):
1. 우리 래더 경기(`kind == ladder`), 서버 버전 11(v12, 입구 SHIP2)과 12(v13, 입구 SHIP3)만.
2. 맵 거르기: 봉인 채점 맵(sognefjord, aland, andoya, gotland, varanger)과 판정 맵(lofoten, samso, inari)을 모두 제외하고, `scored_map`이 참인 판도 제외. `tools/replay/holdout.py`의 `Holdout.why(match_id, map, opponent_team_id)`가 None인 것만 (124판이 남음; 이 표본 16판 모두 None인지 디코딩 직전에 다시 확인).
3. 상대는 `experiments/2026-11-22-v13-ship/revert_check.txt`에서 하락이 큰 순서(potionarcher, Juusto, kladde, AlphaDuck, Lorem Ipsum, Pivot)로 우선. potionarcher의 v12 판은 lofoten뿐이라 제외됨(표본 없음). 서버 11에는 kladde만 해당 상대가 있어 나머지 한 판은 5m(fano, 진 판)로 채움.
4. 진 판 12, 이긴 판 4. 맵과 상대에 퍼뜨림, 서버 버전 12에서 12판, 서버 11에서 4판.

| 경기 id | 판 | 서버 버전 | 상대 | 맵 | 결과 |
|---|---|---|---|---|---|
| 01dea441-ec27-431e-8c87-d6c1647596f6 | 6 | 12 | Juusto v61 | dovre | loss (titanium_collected, 1000) |
| 01dea441-ec27-431e-8c87-d6c1647596f6 | 1 | 12 | Juusto v61 | fano | loss (titanium_collected, 1000) |
| 01dea441-ec27-431e-8c87-d6c1647596f6 | 2 | 12 | Juusto v61 | heimaey | loss (titanium_collected, 1000) |
| 5f82f950-d482-42b2-9418-6652f05f7861 | 2 | 12 | AlphaDuck v208 | dovre | loss (titanium_collected, 1000) |
| 5f82f950-d482-42b2-9418-6652f05f7861 | 5 | 12 | AlphaDuck v208 | tjorn | loss (core_destroyed, 473) |
| bf30876b-1af3-44ff-92c1-bd7cde00a1e2 | 4 | 12 | kladde chatte tville (och oss) v250 | fano | loss (titanium_collected, 1000) |
| 4ef96b59-1d4f-4128-bc5a-3c1ca2cdef17 | 3 | 12 | Pivot v287 | fano | loss (titanium_collected, 1000) |
| 4ef96b59-1d4f-4128-bc5a-3c1ca2cdef17 | 6 | 12 | Pivot v287 | tjorn | loss (core_destroyed, 371) |
| 2c3ca62f-0c30-4d74-aed1-ba2024b53c6c | 7 | 12 | Lorem Ipsum v74 | hallands | loss (core_destroyed, 369) |
| 94ac324a-7b90-468f-89b9-ca80d78f0e38 | 6 | 11 | kladde chatte tville (och oss) v250 | hallands | loss (titanium_collected, 1000) |
| 94ac324a-7b90-468f-89b9-ca80d78f0e38 | 1 | 11 | kladde chatte tville (och oss) v250 | senja | loss (titanium_collected, 1000) |
| 503cd0b9-bf25-4c89-82f1-d454934d0017 | 5 | 11 | 5m v3 | fano | loss (core_destroyed, 212) |
| 4ef96b59-1d4f-4128-bc5a-3c1ca2cdef17 | 4 | 12 | Pivot v287 | oresund | win (titanium_collected, 1000) |
| 2c3ca62f-0c30-4d74-aed1-ba2024b53c6c | 2 | 12 | Lorem Ipsum v74 | heimaey | win (core_destroyed, 149) |
| bf30876b-1af3-44ff-92c1-bd7cde00a1e2 | 1 | 12 | kladde chatte tville (och oss) v250 | oresund | win (titanium_collected, 1000) |
| 94ac324a-7b90-468f-89b9-ca80d78f0e38 | 7 | 11 | kladde chatte tville (och oss) v250 | tjorn | win (core_destroyed, 202) |

기계용 사본: `selection.json`.
