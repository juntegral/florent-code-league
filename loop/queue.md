# 대기열 (후보 축)

출처: `docs/design-v0.md` (마). 형식은 `번호. [축 id] 내용`이고, 심판은 줄 맨 앞의 `번호. [id]`만 읽는다. 제안자는 **열린 축 가운데 맨 위의 것**을 다룬다(닫힌 축은 `loop/state.json`의 `closed_axes`). 같은 축에서 연속 8번 통과가 없으면 심판이 그 축을 닫는다. 이 파일은 제안자가 고칠 수 있다(새 축 덧붙이기, 순서 바꾸기). 고친 이유는 그 반복의 `loop/proposals/<번호>.md`에 적는다.

맨 앞은 "새는 곳 대응"이다(`docs/decisions.md`: `late.mode`가 가장 먼저 볼 축).

1. [late.mode] 새는 곳 대응: 다 이은 뒤 남는 봇의 쓸모. guard(기본) / retake(상대 티타늄 하베스터를 부수고 우리 하베스터) / cut_chain(상대 하베스터 옆 컨베이어를 부숨). 표 (마) 3번.
2. [bots.n] 일꾼 수 3 / 5(기본) / 7. 광석이 많은 큰 맵은 7, 작은 맵은 3이 유리할 것이다. 넓이에 따라 순위가 뒤집히면 `by_area` 표. 표 (마) 1번.
3. [econ.build_order] out(기본) / claim_first / claim_if_contested. 표 (마) 2번.
4. [econ.voltium] ignore(기본) / deny_barrier / harvest. 표 (마) 4번.
5. [econ.far_ore] true+claim_only(기본) / true+skip / false (`econ.claim_enemy_side`와 함께). 표 (마) 5번.
6. [defense] heal만(기본) / heal+spike_on_threat / heal+mines_ring. 공격하는 상대(`bots/_probe/rush.py`)가 상대 풀에 있다. 표 (마) 6번.
7. [strike.mode] none(기본) / core_rush(잔고와 봇 수 조건). 표 (마) 7번.
8. [sentinel] Sentinel 포위(새 키). 규칙(선이 다 맞히는지)을 먼저 재야 한다. 표 (마) 8번.
9. [leak_steal] 새는 곳 막기·훔치기(새 키): 내 하베스터 옆 상대 컨베이어 부수기 / 상대 하베스터 옆에 내 사슬. 비율을 먼저 재야 한다. 표 (마) 9번.
10. [spawn_gap] 뽑는 때: 처음에 다(기본) / 2대 먼저, 하베스터가 이어질 때마다 한 대. 차이가 작으면 그대로. 표 (마) 10번.

## v4 축 (2026-11-20 덧붙임, `docs/strategy-v4.md` 2절과 사용자 의견 1)

11. [c3.narrow] 가시 사거리 피하기를 좁힘: 광석을 닫지 않고 지나가는 칸만 피함(반복 004는 b108 한 판으로 기각).
12. [spike.home_clear] 우리 가시로 집 근처 적 가시·지뢰 치우기(C2, 탄약 없음).
13. [spike.forward] 전방 가시: 상대 사슬·하베스터 옆에 가시(상위 팀의 길, `docs/strategy-v4.md` 4-3에서 미룸).
14. [c4.chain_repair] 끊긴 사슬 복구(C4).
15. [c5.strike_gate] 사격 관문과 탄약 지키기(C5).
