# 실행 기록 (baseline-hypos, 2026-12-10)

리플레이 사본: `$S = /tmp/.../scratchpad/bh/` (gg1 gg2 gg4 gg5 gg7 = 7c8d4c9a g1 g2 g4 g5 g7, cl7 cl6 = 13186980 g7 g6). 리플레이는 커밋하지 않음.
코드 사본: worktree `cf629ad`(v153), `fb29e80`(v161). 실패한 명령(EXIT≠0): 2개, 모두 스크립트 키 오타(`rounds[r]['a']`)였고 고쳐서 다시 돌림.

1. 판 고르기: `ops/opponents/potionarcher.json` + `ops/results.jsonl` → 모음 속 potionarcher 판은 v30 11-28 4패뿐. `ops/cache/match_info/*.json`에서 팀 이름·판·지도·승패만 뽑아(내용 출력 없음) 상위 3팀 최신 패배를 찾음 → GAMES.md.
2. `python3 -I tools/replay/losstag.py $S/<g>.replay26 --us A|B --out ...` (7판)
   - gg1: CORE_RUSHED r79 sentinel, SPIKE_STRANGLE (우리 Ti 30 / 1730). gg2: EXECUTION 11, SPIKE_STRANGLE 150/1650. gg4: EXECUTION 1139, ECONOMY_RACE 52510/75370. gg5: EXECUTION 477, ECONOMY_RACE 49080/64480. gg7: CORE_RUSHED r121, 580/1360. cl7: LATE_TITANIUM 1400/9800. cl6: ECONOMY_RACE 34960/38000.
3. `decode.py --entities` 7판 → rounds 경제 곡선 (RESULT E1 표의 r400–999 Ti/라운드).
4. `cpu.py $S/gg4.replay26 A out.json`:
   - 673821819 n998 tle 892 p50 10509us (r108–999 연속, (7,9) 고정); 115727688 tle 204; 969385554 tle 32; 828552219 tle 11. gg5 tle 477(11명), gg2 11, 상대 0.
5. `graphfeat.py --team T --round R` (gg4/gg5/cl6 × 두 팀 × r100/200/400/800): chains·entries. 예 cl6 우리 r400 H29 entries 4 cap 40, Clankers H17 entries 5 cap 42.5; gg4 gg wp r200 H34 entries 8.
6. `inlets.py $S/<g>.replay26 100,200,400,800` (RESULT E1 표). gg5 입구 칸 이력: (1,3) r15, (0,3) r17, (0,4) r19, (3,1) r144, (3,0) r146, (4,0) r148 → 주머니 (0..2,0..2)와 입구 (1,2),(2,1) 닫힘.
7. 입구 칸 8개 이력(place/remove 이벤트):
   - gg1 코어 (2,5): (4,6) B벽 r12, (3,7) B벽 r27, (2,7) A컨베이어 r2→죽음 r28→B벽 r29, (1,6) r30, (1,5) r34, (2,4) r37, (4,5) r58, (3,4) r59.
   - gg2 코어 (1,1): (1,3) B벽 r58–158, (0,2) r65–166, (3,1) r76–139, (2,0) r80–143; 우리 것은 (2,3) r7, (3,2) r62.
   - gg7 코어 (18,3): (17,4) B벽 r55, (19,2) r142, (20,4) r144, (20,3) A컨베이어 r6→r151 죽음→B벽 r153, (19,5) A r4→r36 죽음→B벽 r188, (18,5) r195.
   - gg1 공격 이벤트: 우리 빌더 116091009가 r18–22에 (4,6) 벽을 5번 침(2씩).
8. 코드 grep(v161): `raid.py:97 return self.mem.pit is None`, `nav.py:428–442 chain_field` 합류 비용, `nav.py:527–563 seals`, `mem.py:611–656 loads`, `econ.py:917–950` relieve, `defense.py:535–566, 837–870` 봉쇄 대응, `builder.py:354–549` CPU 밸브(H3). 빈 입구를 미리 차지하는 규칙은 econ/nav/defense 어디에도 없음.
9. 도달 BFS(벽·구덩이 막힘, 런처 r²≤26 간선 추가): gg5 False/False, cl6 False/False, gg4 False/False, gg1 False/True, gg2·gg7·cl7 True/True.
   gg5 빌더 경로: 254305099 (4,4)r1→(8,2)r3→(12,2)r5→(16,2)r7→(12,6)r9→(11,10)r11; 185219288 (4,4)r101→(8,3)r104→(16,2)r108→(12,11)r112. 적 코어에 가장 가까이 간 것 체비쇼프 18.
10. `git diff --stat cf629ad fb29e80 -- bots/v16`: econ +113, nav +57, defense +541, raid +438 등. econ의 inlet/relieve/seals 규칙과 raider()의 pit 조건은 그대로.
11. 판 초반(r≤50) 짓기 구성: gg5 우리 launcher 6, harvester 9 / gg wp harvester 18, splitter 12. gg2 우리 launcher 6(r1–r23, 매번 다음 라운드 제거), harvester 2(r23), 다음 수확기 r308.

## 비용
- 도구 호출 약 65회, 벽시계 약 1시간 반. 토큰 수는 이 에이전트에서 잴 수 없어 미확인.
- 자세히 읽은 판 7판(경제 곡선·losstag 전부). 격자를 직접 읽은 장면: gg4 r100/108, gg1 r5–r110(10라운드), gg7 r20–85(5라운드), gg2 r1–100(4라운드), gg5 r1/120/400, cl6 r60/200, cl7 r250/320/450. 합 약 27라운드.
- 로컬 대전·꼭두각시 재실행 0회.
