## 1. 판마다 하베스터 r150 운명 (건 수 / 판)

| 판 | 버전 | 상대 | 맵 | 하베스터(≤r150) | 운명 |
|---|---|---|---|---|---|
| 02b7b_game_5 | v31 | Merch Trader | hallands | 3 | alive_never_connected 2, dead_spike 1 |
| bf3e0_game_3 | v31 | Fable Maximus | fano | 3 | dead_spike 3 |
| 6abd9_game_1 | v31 | Pantheon | senja | 4 | alive_cut_not_relinked 3, dead_spike 1 |
| 6abd9_game_7 | v31 | Pantheon | heimaey | 3 | alive_cut_not_relinked 3 |
| 7d9e3_game_1 | v31 | TF | senja | 3 | alive_cut_not_relinked 2, dead_spike 1 |
| 81ea9_game_1 | v32 | O(1) | senja | 8 | dead_spike 2, dead_turret 6 |
| 81ea9_game_5 | v32 | O(1) | hallands | 3 | dead_builder 2, dead_spike 1 |
| 4031d_game_1 | v32 | Cookie SE | senja | 4 | dead_spike 4 |
| f1ab4_game_5 | v32 | Coreflood | hallands | 4 | alive_cut_not_relinked 1, alive_never_connected 2, alive_other 1 |

합계: alive_cut_not_relinked 9, alive_never_connected 4, alive_other 1, dead_builder 2, dead_spike 13, dead_turret 6 (하베스터 35)

## 2. 사슬 상태별 하베스터 (r150 시점 이어지지 않음, 판 9개)

한 번이라도 이어졌던 하베스터 29 / 35; 이어진 적 없음 6

## 3. 사슬 끊김 (하베스터별 사건 23; 같은 끊김이 하베스터 둘에 겹치면 둘로 센다)

원인: {'spike': 21, 'builder': 2}
끊긴 칸 종류: {'conveyor': 23}
끊긴 칸의 우리 코어까지 체비쇼프 거리: {1: 4, 2: 4, 3: 11, 4: 3, 5: 1}
끊긴 칸의 하베스터까지 거리: {1: 13, 2: 1, 3: 4, 4: 2, 6: 1, 7: 1, 10: 1}
재연결(r150 이내): 4 / 23
끊긴 뒤 재연결 안 됨: 19

| 판 | 하베스터 | 끊김 r | 원인 | 칸 d_core | 스파이크 생→끊김 | 스파이크 죽음 | 이후 근처 우리 벨트 | 그중 재손실 | 빌더 근처(≤6) | r150 살아있는 적 스파이크(≤2) |
|---|---|---|---|---|---|---|---|---|---|---|
| 0_game_3 | (14, 7) | 71 | spike | 4 | 66→71 | 95(spike) | 1 | 0 | 4 | 0 |
| 0_game_3 | (11, 5) | 18 | spike | 3 | 13→18 | 30(spike) | 5 | 3 | 4 | 0 |
| 0_game_3 | (11, 5) | 77 | spike | 5 | 72→77 | 94(spike) | 0 | 0 | 4 | 0 |
| 0_game_3 | (7, 14) | 47 | spike | 3 | 42→47 | 61(turret) | 6 | 6 | 4 | 1 |
| 9_game_1 | (22, 1) | 72 | spike | 1 | 67→72 | 84(self_removed) | 0 | 0 | 7 | 0 |
| 9_game_1 | (23, 7) | 99 | spike | 3 | 94→99 | 111(self_removed) | 0 | 0 | 6 | 1 |
| 9_game_1 | (22, 8) | 51 | spike | 3 | 46→51 | 54(turret) | 1 | 1 | 7 | 1 |
| 9_game_1 | (23, 1) | 72 | spike | 1 | 67→72 | 84(self_removed) | 0 | 0 | 7 | 0 |
| 9_game_7 | (0, 10) | 24 | spike | 3 | 19→24 | 40(spike) | 9 | 0 | 3 | 0 |
| 9_game_7 | (9, 1) | 91 | spike | 1 | 11→91 | 28(spike) | 0 | 0 | 2 | 0 |
| 9_game_7 | (12, 0) | 91 | spike | 1 | 11→91 | 28(spike) | 0 | 0 | 2 | 0 |
| 3_game_1 | (22, 1) | 116 | builder | 3 | - | - | 0 | 0 | 4 | 0 |
| 3_game_1 | (23, 7) | 22 | spike | 3 | 17→22 | 41(spike) | 1 | 0 | 4 | 0 |
| 3_game_1 | (23, 1) | 116 | builder | 3 | - | - | 0 | 0 | 4 | 0 |
| 9_game_1 | (23, 24) | 93 | spike | 4 | 88→93 | None(None) | 0 | 0 | 3 | 4 |
| d_game_1 | (22, 17) | 30 | spike | 3 | 25→30 | 33(turret) | 12 | 9 | 4 | 2 |
| d_game_1 | (22, 17) | 56 | spike | 2 | 51→56 | 62(turret) | 3 | 1 | 3 | 1 |
| d_game_1 | (22, 24) | 39 | spike | 3 | 34→39 | None(None) | 1 | 1 | 4 | 2 |
| d_game_1 | (23, 18) | 30 | spike | 3 | 25→30 | 33(turret) | 12 | 9 | 4 | 2 |
| d_game_1 | (23, 18) | 56 | spike | 2 | 51→56 | 62(turret) | 3 | 1 | 3 | 1 |
| d_game_1 | (23, 24) | 39 | spike | 4 | 34→39 | None(None) | 0 | 0 | 4 | 2 |
| 4_game_5 | (25, 21) | 117 | spike | 2 | 112→117 | None(None) | 2 | 0 | 4 | 2 |
| 4_game_5 | (25, 17) | 117 | spike | 2 | 112→117 | None(None) | 2 | 0 | 4 | 2 |

끊김(재연결 안 됨) 중 첫 재링크 벨트가 한 개도 없던 것: 10 / 18

## 4. 빌더 (≤r150)

빌더 42, r150 전에 죽음 8: {'turret': 4, 'spike': 2, 'mine': 2}

| 판 | 빌더(r150 전 죽음/전체) | 죽음 원인 | 50라운드 창 일 분류(창 수) |
|---|---|---|---|
| 02b7b_game_5 | 0/4 | - | chain_econ 6, defend_home(gunner/spike) 1, raid_spike 3, walk_away_no_build 1, walk_enemy_side 1 |
| bf3e0_game_3 | 0/4 | - | chain_econ 10, defend_home(gunner/spike) 1, walk_enemy_side 1 |
| 6abd9_game_1 | 4/7 | turret@143, spike@136, turret@139, turret@82 | chain_econ 6, idle_home 8, walk_enemy_side 2 |
| 6abd9_game_7 | 1/4 | mine@94 | chain_econ 7, defend_home(gunner/spike) 1, raid_spike 2, walk_enemy_side 1 |
| 7d9e3_game_1 | 0/4 | - | K1_mine 1, chain_econ 4, defend_home(gunner/spike) 2, idle_home 5 |
| 81ea9_game_1 | 2/6 | spike@100, turret@132 | chain_econ 5, defend_home(gunner/spike) 2, idle_home 2, raid_spike 1, walk_enemy_side 3 |
| 81ea9_game_5 | 0/4 | - | K1_mine 1, chain_econ 6, idle_home 1, raid_spike 2, walk_away_no_build 1, walk_enemy_side 1 |
| 4031d_game_1 | 0/4 | - | chain_econ 7, idle_home 1, raid_spike 1, walk_away_no_build 1, walk_enemy_side 2 |
| f1ab4_game_5 | 1/5 | mine@122 | chain_econ 10, raid_spike 1, walk_enemy_side 2 |

전체 창 분류: {'chain_econ': 61, 'defend_home(gunner/spike)': 7, 'walk_away_no_build': 3, 'raid_spike': 10, 'walk_enemy_side': 13, 'idle_home': 17, 'K1_mine': 2} (창=빌더×50라운드 구간)
