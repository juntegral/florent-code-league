# v16 손실 기록 (자동 분류 + 판 위 확인)

만드는 법: `python3 -I experiments/2026-12-02-v16/classify.py OUT > C.txt`(진 판마다 코어 선 위 첫 적 센티넬·거너, 그때 우리 탄약·Ti, 30라운드 안 우리 답의 DL 표시, 그 포탑이 산 라운드), `python3 -I experiments/2026-12-02-v16/losslog.py C.txt 제목 >> 이 파일`. 그림은 `losses.py OUT --render`(첫 해로운 장면 앞뒤 4라운드, 스크래치).

분류: `no-ammo`/`no-ti` = 규칙이 안 켜짐(탄약 또는 Ti 모자람), `late` = 늦게 켜짐(16라운드 넘어), `fired` = 켜졌으나 모자람(15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음), `econ` = 규칙 없음(닿지 않는 지도에서 경제로 짐).

판 위로 본 것(그림 확인):
- b151 A 대 v75 씨앗 2 r56–120: 반격 센티넬이 첫 적 센티넬 (10,16)을 지움, 코어 336 → 432 회복; r120에 대각 (12,15)(13,15) 둘이 새로 와서 짐(`fired`, 소모전).
- b201 B 대 v75 씨앗 1 r62–96: 세로 센티넬 셋 (16,10..12) + 치유자, 우리 Ti 0–62(`no-ti` 꼴).
- b072 B 대 v75 씨앗 1 r150–240: 하베스터 17 대 9로 앞서도 Ti 122 대 센티넬 값 138 → 반격 몫(reserve)을 넣은 까닭.
- b34 A 대 v75 r60–100: 치유받는 센티넬을 일꾼이 46번 침(2 Ti에 2, 치유 4) → 치유받는 포탑은 치지 않고 가시 둘로 고침.

## 받아들인 / 버린 바꿈 (같은 지도·자리·씨앗 2의 짝)

| 바꿈 | 합 | 새로 이김 / 새로 짐 | 판정 |
|---|---|---|---|
| 기준 e33 = fdedddf | 18–78 | – | 기준 |
| VOLT_SEEK (공성 일꾼이 볼티움부터) | 16–80 | 6 / 8 | 버림 |
| B0_BIG4 (큰 지도 열기 일꾼 4) | 16–80 | 4 / 6 | 버림 |
| LEVER (띠 안 적 일꾼 가로막기 + 코어 선 센티넬 곁 가시 먼저) | 16–80 | 8 / 8 | 버림(첫 포탑 제거 41/63 → 39/67, 평균 19 → 16라운드) |
| SIEGE_AMMO 60 + SIEGE_R 40 | 19–77 | 5 / 4 | 버림(순 +1 < +3) |
| FALLBACK_SPIKE (반격 센티넬이 못 나갈 때 코어 선 센티넬 곁 가시 먼저) | 18–78 | 2 / 2 | 버림 |
| LEVER + SIEGE_AMMO 60 (메인 세션 요청) | 18–78 | 8 / 8 | 버림 |
| RESERVE_EARLY (반격 몫을 r35부터, 코어가 적을 본 뒤) | 17–79 | 3 / 4 | 버림 |
| R1 습격(raid): 열기 일꾼 2번이 적 하베스터·줄 곁 가시 + 치유 (기준 78b6949) | 40–56 | 25 / 3 | 받음(8f4f8f5, 순 +22) |
| R2 습격 목표에서 적 일꾼(치유자) 2칸 안이면 감점 (기준 R1) | 42–54 | 6 / 4 | 버림(순 +2 < 3) |
| R3 습격자가 적 쪽 빈 광석에 장벽(3 Ti, 8개까지) (기준 R1) | 35–61 | 8 / 13 | 버림(순 −5) |
| R5 공성 센티넬·습격자/공성 치유를 방어 몫(reserve) 위에서만 (메인 세션 요청, 기준 R1 = e41) | 30–66 | 2 / 12 | 버림(순 −10) |
| R6 습격자가 대칭 그림(우리 코어 곁 광석·하베스터)으로 걸음 (78판, 기준 R1 같은 머리) | 35–43 | 8 / 7 | 버림(순 +1) |
| R7 습격 가시 칸 값 = 적 컨베이어 수(SL) (기준 합친 머리 e84a2d6 57–39) | 56–40 | 9 / 10 | 버림(순 −1) |
| R8 습격자 시야 뛰기 한 번(r6–40, 발사대 하나, 던진 뒤 부숨) (기준 e84a2d6) | 50–46 | 10 / 17 | 버림(순 −7) |
| R9 R8 + 대칭이 정해지면 우리 줄(코어 곁 광석·하베스터·J_ORE 약속)의 그림으로 걸음 (기준 e84a2d6) | 52–44 | 10 / 15 | 버림(순 −5) |
| R10 습격자가 죽으면 그 뒤 태어난 일꾼이 습격과 약속 칸을 이어받음(r250 전) (기준 e84a2d6) | 55–41 | 1 / 3 | 버림(순 −2) |
| R11 광석 장벽 방아쇠: 습격자 곁 빈 적 쪽 광석으로 적 일꾼이 두 번 다가오면(3칸 안) 장벽 (사용자 20:xx Merch 꼴) (기준 e84a2d6) | 48–48 | 1 / 10 | 버림(순 −9; b101 B v75: r30 방아쇠 장벽 (13,19)이 R1의 둘째 가시 칸(r32, 몫 11)을 차지 → 가시 r64) |
| R13 습격자 = r0에 태어난 첫 일꾼(RAID_IDX 1) (사용자 21:xx) (기준 e84a2d6) | 50–46 | 8 / 15 | 버림(순 −7; 첫 목표 17.2 → 17.3, 첫 가시 26.0 → 25.2 라운드, 적 모은 Ti r200 1286 → 1229; 판 b208 B v75 첫 가시 r25 → r11, b101 A v75 r28 → r20) |

기준이 바뀜: raid R1(8f4f8f5, 일꾼 2번 첫 습격자)이 기준을 18–78 → 40–56으로 올림(raid 에이전트 측정). 이 뒤의 방어 시험은 합친 머리 8507388의 새 기준 e41에 짝 지음.

| 바꿈 (기준 e41 = 40–56, R1 포함) | 합 | 새로 이김 / 새로 짐 | 판정 |
|---|---|---|---|
| HALF_SPIKES (우리 쪽 절반의 적 가시를 일 없는 일꾼이 지움; 그림 b072 A r600: 우리 둘레 적 가시 12) | 39–57 | 3 / 4 | 버림 |
| FALLBACK_SPIKE 다시 | 41–55 | 4 / 3 | 버림(순 +1) |

e41 손실 분류(56): econ 15, fired 18, late 4, no-ammo 13, no-ti 6. 반응 시간(`latency.py`): 적 일꾼이 우리 하베스터 2칸·코어 6칸 안에 들어온 뒤 그 곁 3칸 안에 우리 가시·센티넬이 서기까지 평균 26.4라운드(96판 중 66판에서 답함), 코어 선 위 첫 적 포탑 제거 32/49판·평균 16.2라운드, 판당 코어 HP 잃음 평균 218.
## e33 = fdedddf, 씨앗 2 (진 판 78)

| 판 | 분류 | 내용 |
|---|---|---|
| b062_rot_27x27_A_rusht_2 | 늦게 켜짐: 반격이 16라운드 넘어 나감 | turret=sentinel@12,21 r45 lived=24 (3 on core lines) ammo=340 ti=27 answers=19 heal_joins=4 end=87 |
| b062_rot_27x27_A_v75_2 | 늦게 켜짐: 반격이 16라운드 넘어 나감 | turret=sentinel@12,21 r43 lived=30 (3 on core lines) ammo=320 ti=26 answers=25 heal_joins=4 end=80 |
| b062_rot_27x27_B_rusht_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@14,4 r48 lived=12 (4 on core lines) ammo=420 ti=46 answers=7 heal_joins=5 end=98 |
| b062_rot_27x27_B_v75_2 | 규칙이 안 켜짐: 탄약은 있으나 Ti가 센티넬 값 아래 | turret=sentinel@19,6 r50 lived=-1 (3 on core lines) ammo=460 ti=52 answers=- heal_joins=2 end=82 |
| b072_my_30x30_A_cutt_2 | 규칙이 안 켜짐: 탄약 < 30이라 반격 센티넬을 못 냄 | turret=sentinel@12,3 r251 lived=-1 (5 on core lines) ammo=0 ti=113 answers=- heal_joins=6 end=283 |
| b072_my_30x30_A_rusht_2 | 규칙이 안 켜짐: 탄약은 있으나 Ti가 센티넬 값 아래 | turret=sentinel@7,8 r325 lived=-1 (5 on core lines) ammo=80 ti=58 answers=- heal_joins=1 end=342 |
| b072_my_30x30_A_v75_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@11,6 r90 lived=9 (7 on core lines) ammo=280 ti=125 answers=2 heal_joins=2 end=643 |
| b072_my_30x30_B_cutt_2 | 규칙이 안 켜짐: 탄약은 있으나 Ti가 센티넬 값 아래 | turret=sentinel@10,22 r302 lived=-1 (5 on core lines) ammo=140 ti=19 answers=- heal_joins=2 end=321 |
| b072_my_30x30_B_v75_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@7,21 r230 lived=3 (24 on core lines) ammo=780 ti=165 answers=0,1,7,14 heal_joins=3 end=1000 |
| b082_rot_44x28_A_cutt_2 | 규칙이 안 켜짐: 탄약 < 30이라 반격 센티넬을 못 냄 | turret=sentinel@7,15 r239 lived=-1 (4 on core lines) ammo=0 ti=140 answers=- heal_joins=5 end=274 |
| b082_rot_44x28_A_rusht_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@7,15 r209 lived=9 (5 on core lines) ammo=0 ti=68 answers=3 heal_joins=9 end=271 |
| b082_rot_44x28_A_v75_2 | 규칙이 안 켜짐: 탄약 < 30이라 반격 센티넬을 못 냄 | turret=sentinel@7,20 r208 lived=33 (4 on core lines) ammo=0 ti=161 answers=- heal_joins=6 end=253 |
| b082_rot_44x28_B_cutt_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@35,8 r229 lived=13 (6 on core lines) ammo=0 ti=34 answers=0 heal_joins=8 end=256 |
| b082_rot_44x28_B_rusht_2 | 규칙이 안 켜짐: 탄약 < 30이라 반격 센티넬을 못 냄 | turret=sentinel@36,12 r162 lived=-1 (4 on core lines) ammo=0 ti=105 answers=- heal_joins=6 end=196 |
| b082_rot_44x28_B_v75_2 | 규칙이 안 켜짐: 탄약 < 30이라 반격 센티넬을 못 냄 | turret=sentinel@38,11 r167 lived=-1 (2 on core lines) ammo=0 ti=61 answers=- heal_joins=5 end=256 |
| b088_mx_28x28_A_cutt_2 | 규칙이 안 켜짐: 탄약은 있으나 Ti가 센티넬 값 아래 | turret=sentinel@10,13 r239 lived=-1 (6 on core lines) ammo=140 ti=31 answers=- heal_joins=2 end=259 |
| b088_mx_28x28_A_v75_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@9,9 r273 lived=6 (7 on core lines) ammo=720 ti=101 answers=1 heal_joins=3 end=629 |
| b088_mx_28x28_B_cutt_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@17,14 r205 lived=-1 (5 on core lines) ammo=290 ti=53 answers=11 heal_joins=2 end=225 |
| b088_mx_28x28_B_rusht_2 | 규칙이 안 켜짐: 탄약은 있으나 Ti가 센티넬 값 아래 | turret=sentinel@18,17 r307 lived=-1 (5 on core lines) ammo=210 ti=35 answers=- heal_joins=3 end=326 |
| b088_mx_28x28_B_v75_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@23,17 r77 lived=7 (7 on core lines) ammo=320 ti=65 answers=2 heal_joins=2 end=518 |
| b097_rot_30x20_A_cutt_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@11,16 r114 lived=11 (9 on core lines) ammo=80 ti=109 answers=6,14,30 heal_joins=5 end=1000 |
| b097_rot_30x20_A_rusht_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@11,8 r98 lived=3 (10 on core lines) ammo=100 ti=100 answers=0,0,4 heal_joins=15 end=346 |
| b097_rot_30x20_A_v75_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@11,8 r115 lived=9 (8 on core lines) ammo=0 ti=629 answers=1,11 heal_joins=8 end=308 |
| b097_rot_30x20_B_cutt_2 | 규칙이 안 켜짐: 탄약 < 30이라 반격 센티넬을 못 냄 | turret=sentinel@18,3 r151 lived=-1 (6 on core lines) ammo=20 ti=17 answers=- heal_joins=3 end=175 |
| b097_rot_30x20_B_rusht_2 | 규칙이 안 켜짐: 탄약 < 30이라 반격 센티넬을 못 냄 | turret=sentinel@18,2 r72 lived=13 (7 on core lines) ammo=0 ti=329 answers=- heal_joins=7 end=1000 |
| b097_rot_30x20_B_v75_2 | 규칙이 안 켜짐: 탄약 < 30이라 반격 센티넬을 못 냄 | turret=sentinel@18,2 r87 lived=13 (9 on core lines) ammo=0 ti=612 answers=- heal_joins=6 end=1000 |
| b101_rot_30x24_A_rusht_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@10,15 r103 lived=-1 (6 on core lines) ammo=420 ti=42 answers=9 heal_joins=2 end=130 |
| b101_rot_30x24_A_v75_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@13,20 r43 lived=14 (6 on core lines) ammo=340 ti=45 answers=9 heal_joins=4 end=207 |
| b101_rot_30x24_B_cutt_2 | 규칙이 안 켜짐: 탄약은 있으나 Ti가 센티넬 값 아래 | turret=sentinel@15,7 r165 lived=-1 (3 on core lines) ammo=480 ti=50 answers=- heal_joins=2 end=190 |
| b101_rot_30x24_B_rusht_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@14,3 r44 lived=13 (10 on core lines) ammo=320 ti=58 answers=15,28 heal_joins=4 end=216 |
| b151_rot_30x24_A_cutt_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@14,16 r281 lived=12 (12 on core lines) ammo=6780 ti=51 answers=7,19 heal_joins=4 end=604 |
| b151_rot_30x24_A_rusht_2 | 늦게 켜짐: 반격이 16라운드 넘어 나감 | turret=sentinel@9,14 r125 lived=-1 (4 on core lines) ammo=350 ti=22 answers=28 heal_joins=2 end=157 |
| b151_rot_30x24_A_v75_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@10,16 r53 lived=12 (7 on core lines) ammo=380 ti=32 answers=7,20 heal_joins=2 end=148 |
| b151_rot_30x24_B_cutt_2 | 늦게 켜짐: 반격이 16라운드 넘어 나감 | turret=sentinel@15,7 r184 lived=14 (4 on core lines) ammo=1660 ti=37 answers=24 heal_joins=2 end=223 |
| b151_rot_30x24_B_rusht_2 | 늦게 켜짐: 반격이 16라운드 넘어 나감 | turret=sentinel@15,8 r36 lived=146 (15 on core lines) ammo=420 ti=13 answers=24 heal_joins=4 end=390 |
| b151_rot_30x24_B_v75_2 | 규칙이 안 켜짐: 탄약은 있으나 Ti가 센티넬 값 아래 | turret=sentinel@19,0 r51 lived=-1 (3 on core lines) ammo=420 ti=26 answers=- heal_joins=2 end=89 |
| b160_mx_26x26_isl_A_cutt_2 | 규칙 없음: 닿지 않는 지도에서 모은 Ti로 짐(경제) | end=1000 |
| b160_mx_26x26_isl_A_rusht_2 | 규칙 없음: 닿지 않는 지도에서 모은 Ti로 짐(경제) | end=1000 |
| b160_mx_26x26_isl_A_v75_2 | 규칙 없음: 닿지 않는 지도에서 모은 Ti로 짐(경제) | end=1000 |
| b160_mx_26x26_isl_B_cutt_2 | 규칙 없음: 닿지 않는 지도에서 모은 Ti로 짐(경제) | end=1000 |
| b160_mx_26x26_isl_B_rusht_2 | 규칙 없음: 닿지 않는 지도에서 모은 Ti로 짐(경제) | end=1000 |
| b160_mx_26x26_isl_B_v75_2 | 규칙 없음: 닿지 않는 지도에서 모은 Ti로 짐(경제) | end=1000 |
| b201_mx_23x23_A_cutt_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@7,12 r130 lived=14 (6 on core lines) ammo=0 ti=122 answers=6,12,16 heal_joins=7 end=157 |
| b201_mx_23x23_A_rusht_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@8,8 r171 lived=-1 (6 on core lines) ammo=80 ti=146 answers=12 heal_joins=5 end=196 |
| b201_mx_23x23_A_v75_2 | 규칙이 안 켜짐: 탄약은 있으나 Ti가 센티넬 값 아래 | turret=sentinel@6,4 r75 lived=-1 (2 on core lines) ammo=80 ti=14 answers=- heal_joins=5 end=171 |
| b201_mx_23x23_B_cutt_2 | 규칙이 안 켜짐: 탄약은 있으나 Ti가 센티넬 값 아래 | turret=sentinel@19,2 r140 lived=-1 (6 on core lines) ammo=100 ti=61 answers=- heal_joins=4 end=157 |
| b201_mx_23x23_B_rusht_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@19,12 r119 lived=6 (6 on core lines) ammo=100 ti=81 answers=1 heal_joins=4 end=141 |
| b201_mx_23x23_B_v75_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@16,10 r57 lived=14 (6 on core lines) ammo=80 ti=43 answers=9 heal_joins=5 end=170 |
| b208_my_24x18_A_cutt_2 | 늦게 켜짐: 반격이 16라운드 넘어 나감 | turret=sentinel@5,8 r123 lived=12 (5 on core lines) ammo=20 ti=128 answers=19 heal_joins=18 end=157 |
| b208_my_24x18_A_rusht_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@9,0 r146 lived=14 (5 on core lines) ammo=0 ti=106 answers=9 heal_joins=2 end=170 |
| b208_my_24x18_A_v75_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@9,6 r64 lived=10 (7 on core lines) ammo=200 ti=271 answers=5,10,20 heal_joins=2 end=348 |
| b208_my_24x18_B_cutt_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@5,9 r119 lived=6 (7 on core lines) ammo=110 ti=136 answers=1,9,21 heal_joins=2 end=174 |
| b208_my_24x18_B_rusht_2 | 늦게 켜짐: 반격이 16라운드 넘어 나감 | turret=sentinel@5,9 r96 lived=-1 (6 on core lines) ammo=100 ti=16 answers=17 heal_joins=4 end=116 |
| b214_rot_16x16_A_cutt_2 | 규칙 없음: 닿지 않는 지도에서 모은 Ti로 짐(경제) | end=1000 |
| b214_rot_16x16_A_v75_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@6,9 r90 lived=14 (4 on core lines) ammo=200 ti=82 answers=9 heal_joins=2 end=393 |
| b214_rot_16x16_B_cutt_2 | 규칙 없음: 닿지 않는 지도에서 모은 Ti로 짐(경제) | end=1000 |
| b214_rot_16x16_B_rusht_2 | 규칙 없음: 닿지 않는 지도에서 모은 Ti로 짐(경제) | end=1000 |
| b214_rot_16x16_B_v75_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@7,6 r117 lived=10 (7 on core lines) ammo=0 ti=179 answers=1 heal_joins=10 end=1000 |
| b226_rot_16x16_A_cutt_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@2,7 r109 lived=3 (7 on core lines) ammo=620 ti=558 answers=0,2,12 heal_joins=8 end=1000 |
| b226_rot_16x16_A_rusht_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@2,7 r50 lived=3 (12 on core lines) ammo=360 ti=265 answers=0,1,11,19 heal_joins=4 end=275 |
| b226_rot_16x16_B_cutt_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@9,6 r112 lived=3 (6 on core lines) ammo=740 ti=594 answers=0,1 heal_joins=3 end=161 |
| b226_rot_16x16_B_rusht_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@9,6 r46 lived=5 (5 on core lines) ammo=260 ti=259 answers=0,5,8 heal_joins=11 end=95 |
| b26_my_22x22_A_cutt_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@7,12 r77 lived=8 (4 on core lines) ammo=540 ti=67 answers=3,15,25 heal_joins=3 end=112 |
| b26_my_22x22_A_rusht_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@4,9 r75 lived=8 (3 on core lines) ammo=160 ti=76 answers=1 heal_joins=2 end=128 |
| b26_my_22x22_A_v75_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@12,10 r39 lived=86 (3 on core lines) ammo=160 ti=121 answers=12 heal_joins=6 end=226 |
| b26_my_22x22_B_v75_2 | 규칙이 안 켜짐: 탄약 < 30이라 반격 센티넬을 못 냄 | turret=sentinel@11,11 r51 lived=39 (6 on core lines) ammo=0 ti=103 answers=- heal_joins=14 end=182 |
| b34_mx_30x30_A_cutt_2 | 규칙이 안 켜짐: 탄약은 있으나 Ti가 센티넬 값 아래 | turret=sentinel@11,19 r136 lived=-1 (5 on core lines) ammo=240 ti=77 answers=- heal_joins=2 end=155 |
| b34_mx_30x30_A_rusht_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@13,15 r100 lived=11 (14 on core lines) ammo=0 ti=60 answers=3,16 heal_joins=5 end=262 |
| b34_mx_30x30_A_v75_2 | 늦게 켜짐: 반격이 16라운드 넘어 나감 | turret=sentinel@7,10 r59 lived=86 (5 on core lines) ammo=0 ti=28 answers=25 heal_joins=5 end=193 |
| b34_mx_30x30_B_cutt_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@17,19 r186 lived=-1 (6 on core lines) ammo=40 ti=67 answers=10 heal_joins=5 end=205 |
| b34_mx_30x30_B_rusht_2 | 규칙이 안 켜짐: 탄약 < 30이라 반격 센티넬을 못 냄 | turret=sentinel@17,19 r199 lived=-1 (7 on core lines) ammo=0 ti=11 answers=- heal_joins=5 end=222 |
| b34_mx_30x30_B_v75_2 | 켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전) | turret=sentinel@22,10 r65 lived=19 (10 on core lines) ammo=0 ti=54 answers=11,21 heal_joins=5 end=187 |
| b48_rot_20x14_isl_A_cutt_2 | 규칙 없음: 닿지 않는 지도에서 모은 Ti로 짐(경제) | end=1000 |
| b48_rot_20x14_isl_A_rusht_2 | 규칙 없음: 닿지 않는 지도에서 모은 Ti로 짐(경제) | end=1000 |
| b48_rot_20x14_isl_A_v75_2 | 규칙 없음: 닿지 않는 지도에서 모은 Ti로 짐(경제) | end=1000 |
| b48_rot_20x14_isl_B_cutt_2 | 규칙 없음: 닿지 않는 지도에서 모은 Ti로 짐(경제) | end=1000 |
| b48_rot_20x14_isl_B_rusht_2 | 규칙 없음: 닿지 않는 지도에서 모은 Ti로 짐(경제) | end=1000 |
| b48_rot_20x14_isl_B_v75_2 | 규칙 없음: 닿지 않는 지도에서 모은 Ti로 짐(경제) | end=1000 |

합: econ=15 fired=35 late=8 no-ammo=10 no-ti=10
FIRST_CORE_LINE_TURRET lived: killed 41 / 63, mean rounds 19.0

| E1 경주 꼴(econ `RACE_ON`, 건널 수 없는 구덩이 지도), 기준 8507388 | 40–56 → 46–50 | 6 / 0 | 받음(b160 6판; b48 6판은 30–60 Ti 차이로 여전히 짐) |
| E4 위협 때 일꾼 더 낳지 않음(econ `DEF_SPAWN = False`), 기준 E1 뒤 머리 | 46–50 → 54–42 | 13 / 5 | 받음 |
| (버림) E2a 줄 막힘 고침(벽을 지나게 짠 줄을 다시 짬) | 46–50 → 45–51 | 0 / 1 | 버림(같은 판 82) |
| (버림) E2b E2a + 끊긴 하베스터 다시 잇기 | 46–50 → 46–50 | 6 / 6 | 버림(b161 A 거짓 다시 잇기로 3판 짐) |
| (버림) E3 볼티움 줄 하나 먼저 | 46–50 → 45–51 | 2 / 3 | 버림(거의 켜지지 않음: 이미 r17쯤 볼티움을 고름) |
| E5 같이 쓰는 줄의 하베스터로도 펄스, 기준 E4 뒤 머리 | 54–42 → 57–39 | 3 / 0 | 받음 |

## 섹터 v1 진단(DL 표시로, 기준 e45 대 섹터 e44, 씨앗 2)

| 판 | 기준 답 | 섹터 답 | 본 것 |
|---|---|---|---|
| b101 A 대 v75 | 7라운드 | 39라운드 | 침입자 r29 (16,14). 앞 섹터 주인(72230980, 섹터 77–145칸)이 r32–36에 움직이는 침입자를 따라감(`DEF.pick bot` (14,14)→(13,14)→(13,15)→(13,16)→(13,17))만 하고 가시를 놓지 않음 = "따라가다 멈추면 가시"가 답을 늦춤. 기준은 r36에 곁에 가시. |
| b088 A 대 v75 | 5 | 26 | 일꾼 수 k가 4↔5로 바뀔 때마다 섹터가 다시 나뉨(앞 주인 157 → 60 → 154칸). 주인은 (6,20)–(6,21)에, 침입자는 (8,8): 섹터가 시야(r² 20 ≈ 61칸)보다 훨씬 큼. |
| b062 A 대 v75 | 9 | 27 | 앞 주인(섹터 136–145칸)이 같은 섹터의 두 적 가시 (13,20)·(11,20) 사이를 오가며 자리만 옮김; 옆 가시는 주인이 아닌 일꾼이 r36에 놓음. |

v2 설계(규칙 문서에서): 초소 = 우리 하베스터와 코어가 모두 어떤 초소의 시야 r² 20 안에 들도록 탐욕으로 고름(Builder Bot vision radius² 20), 칸 = 초소에서 4걸음(상하좌우 이동만) 안, 초소 j는 순위 j % k의 일꾼 것; 들어오는 순간 곁에 가시(따라가기 없음), 현재 목표 끈기 +25; 주인이 아닌 일꾼은 2칸 안일 때만 돕기.

| 떼어 둔 지도 확인: econ E1+E4+E5(fbdb406) 대 8507388 | 31–65 → 55–41 | 30 / 6 | 통과(순 +24 ≥ 0) |

## 노는 일꾼 (2026-12-02, `idle.py`, 계측 사본)

기준 e47(b9ce719, 57–39), 대 v75 32판, 우리 일꾼-라운드 가운데 움직임·짓기·공격·치유가 없는 비율: r<100 **21%**, r100–300 **40%**, r300+ **39%**.
계측 사본(매 턴 쓴 사슬 고리와 약속을 노는 라운드에 `IDLEWHY`로 찍음, 스크래치)으로 r100–300의 까닭:
- b101 A 대 v75: 방어 고리 281(모두 `djob=def:spike` = 가시 싸움에서 온전한 우리 가시 곁에 서 있거나, 옆 가시 Ti를 칸 곁에서 기다림), 습격자 161(raid), 공성 73(raid).
- b072 B 대 v75: 경제 고리 152(하베스터·컨베이어 앞에서 Ti를 기다림; 그때 재고 100–175가 대부분 = r80부터의 반격 몫 `reserve`가 경제를 막음).
시험(합친 머리 b9ce719의 팔, 같은 씨앗 짝): I1 = 가시 싸움에서 우리 가시가 온전하거나 옆 가시 Ti가 없으면 그 자리에서 기다리지 않고 일함; R0 = 반격 몫을 코어를 치는 포탑이 보일 때만.

## 코어 치유가 수입을 먹는가 (2026-12-02, 조정자 질문, 개발 판 b082 B 대 CUTT 씨앗 2)

규칙(`docs/florent-docs.md`): 치유 4 HP에 1 Ti("Heal"), 코어 500 HP, 수동 수입 10 Ti / 4라운드 = 2.5 Ti/라운드("Passive income"), 센티넬 18 피해 / 2라운드 = 9 HP/라운드, 일꾼 공격 2 Ti에 2 피해("Attack"), 센티넬 40 HP("Sentinel").
기준 e47 판(`heal/coredmg.py`, 스크래치): 코어를 친 것은 **모두 적 센티넬**이고 다섯 칸에서만 섬: (35,7)·(35,8)·(36,7)은 코어 (40,7)에서 서쪽 곧은 줄 4–5칸, (36,3)은 대각 4칸. 적 센티넬 7개가 r458–r864에 차례로 서고, 우리 지킴이 하나(공격 43번)가 하나씩 10–29라운드 만에 캠. 그동안 치유 285번(= 285 Ti), 코어 체력은 420 아래로 안 내려감. 수집은 r100–r900 동안 250에 멈춤(경제가 CUTT에 끊김; 치유가 아니라 이것이 Ti가 100 근처에 묶인 첫 까닭).
시험 H1(스크래치 팔, 커밋 없음): 체력이 "쏘는 것이 죽을 때까지 맞을 양"(20라운드 × 들어오는 속도 + 36) 아래일 때만 치유, 나머지 일꾼은 쏘는 것을 침. 같은 판에서 일꾼 5명이 센티넬을 치고 각 센티넬은 5–17라운드 만에 죽었지만, **적이 같은 칸에 더 빨리 다시 세움**(r458–r556에 7개, 둘은 끝까지 삶) → r500 체력 248 → **r568 코어 파괴**(기준은 1000라운드 버팀). 판정: 버림(가정 "쏘는 것이 죽으면 피해가 멈춘다"가 다시 세우는 상대 앞에서 거짓). 이 꼴에서 치유는 옳은 답이고, 더 싼 답은 쏘는 칸을 막는 것(D2: 그 다섯 칸이 정확히 다가오는 쪽 코어 줄 칸). D2 팔 e49의 같은 판은 r222에 **이김**(core_destroyed), 그러나 D2 전체는 아래처럼 버림.

| (버림) D2 다가오는 쪽 코어 줄 칸(코어에서 3칸 넘게)에 우리 컨베이어를 놓아 적 센티넬 자리를 막음(r20부터, 반격 몫 + 20 Ti 위일 때, 지킴이는 경제 앞, 다른 일꾼은 광석 일 없을 때), 기준 e47 | 57–39 → 45–51 | 8 / 20 | 버림(순 −12; b161 섬 지도 3판 수집 차이로 짐, b208·b088·b151 코어 파괴 여럿: 이른 Ti와 일꾼 걸음이 경제·방어에서 빠짐) |

| (버림, 문턱 미달) I1 가시 싸움에서 우리 가시가 온전하거나 옆 가시 Ti가 없으면 기다리지 않고 일함, 기준 e47 | 57–39 → 59–37 | 9 / 7 | 받지 않음(순 +2 < +3). 대 v75 노는 비율 r100–300 40% → 42%: 줄지 않음(가시 곁을 떠난 일꾼이 다른 곳에서 다시 기다림) |

### 노는 일꾼과 Ti 재고 (기준 e47, 대 v75 32판, r≥100, `heal/idleti.py`·`idlerich.py` 스크래치)

노는 일꾼-라운드를 그 라운드 팀 Ti 재고로 나눔: Ti<30 3%, 30–100 6%, 100–250 6%, **≥250 25%**(전체 일꾼-라운드 75 778 대비). 곧 노는 것의 대부분은 Ti가 없어서가 아니라 할 일이 없어서다.
≥250에서 노는 라운드가 많은 판: b097 B 3529(이김), b161 A 3366·B 924(섬, 이김), b226 A 2156·B 2550(이김, B는 재고 중앙값 2564), b160 A 1843·B 1009(섬, 이김), b214 B 1597(**짐**, 수집 1060 대 8330: 재고가 아니라 경제 차), b48 A 390·B 391(섬, **짐**, 수집 11010·11040 대 11070 = 60 차, 재고 중앙값 ≈ 3000은 끝에 펄스로 다 씀).
판정: 노는 일꾼은 대부분 이긴 판·섬 판의 끝 무렵이고, 진 판(코어 파괴)의 까닭이 아니다. 진 판과 닿는 곳은 섬 경주의 펄스 속도(b48, 60 Ti 차)뿐이다(펄스 수 상한은 코어의 `pulse` 3비트, 4명).
| (버림) R0 반격 몫(`reserve`)을 코어를 치는 포탑이 보일 때만(r80부터 늘 두던 것을 뺌), 기준 e47 | 57–39 → 54–42 | 4 / 7 | 버림(순 −3). 대 v75 노는 비율 r100–300 40% → **31%**(줄었음), r300+ 39% → 42%: 덜 놀아도 이기지 못함(추론: 몫을 쓴 만큼 반격 Ti가 늦음, 미확인) |
| (버림) E6 닿지 않는 지도에서 기다리는 광석이 4 이상이면 일꾼 더(최대 b0 + 2) | 켜지지 않음 | – | 버림(일꾼 기억의 남은 광석 0–3: b160 DBG; 시험 지도 b160·b216·b223·b48에서 판까지 같음) |
| (버림) E6b 몰아치기 시작을 정확한 소모(값 − 11 − 2.5 × 하베스터)로 | b48 11,010–11,040 → 11,050 | 0 / 0 | 버림(여전히 v75 11,070에 짐; 펄스 수 489로 같음) |
| (버림) E8 "남는 재고면 일꾼 더"(r80 뒤, 8까지) 지움, 기준 f7871de 57–39 | 57–39 → 49–47 | 1 / 9 | 버림 |
| (버림) E9 줄 먼저(받는 쪽에서 바깥으로) 하베스터 나중(일꾼이 받는 끝에 더 가까울 때) | 57–39 → 45–51 | 10 / 22 | 버림(첫 배달 평균 r13.8 → r15.1, 모은 Ti r100 650 → 587) |
| (버림) E10 볼티움 하베스터가 하나도 서 있지 않고 탄약 < 100이면 볼티움 광석 점수 −30(r20 뒤, 닿는 지도), 기준 머리(h8) 57–39 | 57–39 → 59–37 | 2 / 0 | 버림(순 +2 < +3; 같은 판 87) |
| (받지 않음, 문턱 미달) SEAL 코어 줄 위의 적 포탑이 우리 일꾼 곁에서 죽으면 그 칸에 우리 컨베이어(다시 세우지 못하게; D2의 좁은 꼴, 이른 Ti 없음), 기준 e47(훅 머리 = e47과 같음 확인) | 57–39 → 58–38 | 2 / 1 | 받지 않음(순 +1 < +3). 27판에서 64번 켜짐, 뒤집힌 판은 셋뿐(b214 B v75·b226 A RUSHT 이김, b226 B CUTT 짐). 첫 꼴(`act_turret` 안)은 `mem.sense`가 죽은 포탑을 먼저 지워서 40판 동안 한 번도 안 켜짐 → `s_defend` 머리에서 지난 표적의 빈 칸을 봄. b082 B 대 CUTT: 두 칸 봉함 뒤 적은 옆 코어 줄 칸 (36,7)·(36,3)으로 옮김(r560 코어 파괴, 기준은 r1000 수집 패) |
| (버림) SPAWN-ORE(econ 요청) 경제 일꾼(습격자 idx 아닌 모두)을 코어가 보는 가장 가까운 빈 Ti 광석 쪽 고리 칸에 낳음(나중 일꾼의 적 쪽/먼 쪽 번갈이도 없앰), 기준 e47 | 57–39 → 48–48 | 16 / 25 | 버림(순 −9). 작동은 맞음(`opening.py` 대 v75: 첫 도착 r13.8 → r11.0, r100 수집 650 → 709). 그러나 섬 지도 b160·b161에서 최종 수집이 떨어져(b161 A v75 24430 → 21030, b160 A 39440 → 34540) 6판을 짐(추론: 낳는 칸이 한쪽에 몰려 탐색 범위가 좁아짐, 미확인). 좁은 꼴 SPAWN-ORE1(첫 일꾼만)은 아래 |
| (버림) SPAWN-ORE1 첫 일꾼만 광석 쪽 고리 칸, 뒤 일꾼은 번갈이 그대로, 기준 e47 | 57–39 → 51–45 | 10 / 16 | 버림(순 −6). 첫 도착 r13.8 → r13.4, r100 수집 650 → 685(대 v75): 앞당김이 작고 판은 많이 뒤집힘 |

## 포탑 대답 (2026-12-02, `answer.py`, tempo_lag `local`)

기준 e47 96판 우리 쪽: 가시(우리 하베스터·컨베이어 2 안) n=384, 대답 62%, 중앙값 11라운드, 대답한 것의 54%가 10 넘음; 우리 일꾼이 3 안일 때 74%, 8. 센티넬(선이 코어를 지남) n=234, 54%, 7; 일꾼 3 안 60%, 8.
| (버림) E11 죽은 하베스터 다시 짓기 먼저(수리 후보 거리 −8) + Ti가 값 아래면 기다림(15라운드 금지 대신), 기준 머리 h8 57–39 | 57–39 → 50–46 | 1 / 8 | 버림. 다시 짓기 비율 52% → 54%, 위협이 떠난 뒤 지연 중앙값 9 → 11(`tempo_lag.py local`): 효과 없음 |

| (버림) ANS 아무도 맡지 않은(J_DEF 주장 체비셰프 2 안에 없음) 우리 조각 옆 적 가시·포탑은 가장 가까운 한가한 일꾼이 22칸 안이면 맡음(비지킴이 u≥55/5칸 제한과 줄 짓기 중 건너뜀을 넘음), 기준 e47 | 57–39 → 56–40 | 2 / 3 | 버림(순 −1). 대답: 가시 62%·중앙값 11 → **62%·11(그대로)**; 센티넬 54%·7 → 62%·4. 가시 대답의 병목은 누가 가느냐가 아님 → 다음 시험 NORES(옆 가시를 반격 몫 없이 짓기, 일꾼이 Ti를 칸 곁에서 기다리던 꼬리) |
| (버림) NORES 적 가시 옆 가시·적 일꾼 옆 가시를 반격 몫 없이(가시 값만 있으면) 지음(하베스터 30 HP는 가시 옆에서 12라운드에 죽음: docs Spike·Harvester), 기준 e47 | 57–39 → 52–44 | 1 / 6 | 버림(순 −5). 대답: 가시 62% → **71%**(일꾼 3 안 74% → 86%), 중앙값 11 그대로; 센티넬 54% → **42%**(몫이 가시로 새어 반격 센티넬이 늦음). 몫은 센티넬 대답에 실제로 쓰임 |

## 진 판의 경제 차이와 하베스터 죽음 (2026-12-02, 기준 e47, 스크래치 `heal/econgap.py`·`heal/harvkill.py`)

r150의 수집 비(우리/상대) 중앙값: 코어 파괴로 진 판 30판 **0.50**(63%가 2/3 아래), 수집으로 진 판 9판 1.00, 코어 파괴로 이긴 판 36판 2.79, 수집으로 이긴 판 21판 1.25.
r150까지 지은/잃은 우리 하베스터 중앙값: 코어 파괴 패 6/**4**(30판 중 25판이 둘 넘게 잃음), 코어 파괴 승 8/1.
코어 파괴 패에서 r150까지 죽은 우리 하베스터 104개는 **모두 적 가시 곁**에서 죽음; 가시가 놓인 뒤 하베스터 죽음까지 중앙값 **9라운드**(하베스터 30 HP, 가시 12 / 4라운드: docs Harvester·Spike). 우리 가시 대답 중앙값 11라운드 + 적 가시 40 HP를 우리 가시로 4방(16라운드) → 옆 가시로는 하베스터를 구할 수 없음. 판정: 코어 파괴 패의 첫 해로운 일은 가시에 잃는 하베스터이고, 대답은 "적 가시 죽이기"보다 "하베스터를 살려 두기"(치유: 4 HP / 1 Ti 대 가시 3 HP/라운드, docs Heal)나 놓일 칸을 미리 막기가 맞다 → 시험 HEALH(e57).

노는 비율, 사용자가 정당하다고 센 것(우리 가시 곁 1칸, 적 일꾼·적 포탑 2칸 안 = 방아쇠 기다림·몸 막기)을 뺀 값(`idle.py --legit`), 기준 e47 대 v75: r<100 **11%**, r100–300 **24%**, r300+ **33%**(빼기 전 21/40/39%).
| E5 씨앗 3 확인: 머리(55498c0) 대 머리 − E5(펄스 대체 한 줄 지움) | 49–47 → 54–42 | 5 / 0 | 두 씨앗 합 +3 + 5 = **+8 ≥ +6, E5 유지** (씨앗 2·3 판 42/96이 같음) |
| 떼어 둔 지도: 머리 55498c0 대 fbdb406 (씨앗 2) | 55–41 → 55–41 | 0 / 0 | 96판 모두 같음 |

### 떼어 둔 지도 진 판 41 (머리 55498c0, 씨앗 2, `classify.py`)

- 켜졌으나 모자람(fired) 26: b084 A v75·B RUSHT·B v75, b111 B RUSHT, b119 A CUTT·B v75, b124 A RUSHT·A v75·B v75, b148 B CUTT·B RUSHT, b195 A CUTT·A v75·B RUSHT, b260 A RUSHT·B v75, b264 A CUTT·B CUTT·B RUSHT·B v75, b269 A v75·B v75, b278 A RUSHT, b304 A CUTT·A v75, b46 A CUTT.
- 탄약 없음(no-ammo) 10: b084 A·B CUTT, b119 A v75·B CUTT·B RUSHT, b148 B v75, b269 A RUSHT, b278 B v75, b46 A·B v75.
- Ti 없음(no-ti) 3: b148 A CUTT, b167 B CUTT, b278 B CUTT. 늦음(late) 1: b119 A RUSHT. 경제(econ) 1: b167 A CUTT.
- 코어 선 위 첫 적 포탑: 40개 중 29개를 지움, 평균 12.3라운드 산 뒤.
| (버림) HEALH 적 가시에 답하는 일꾼이 그 곁의 다친 우리 하베스터를 가시 닿지 않는 곧은 옆 칸에서 치유(우리 가시가 아직 곁에 없으면 HP ≤ 24일 때만), 기준 e47 | 57–39 → 53–43 | 2 / 6 | 버림(순 −4). 치유 2937번(`DEF.heal_harv`, 96판). r150까지 잃은 하베스터 2.57 → 2.33/판(`harvloss.py`), 가시 → 죽음 중앙값 9 그대로: 치유하는 일꾼이 제때 오지 못함 |
| (버림) BAR 적 일꾼이 우리 하베스터 5칸 안이면 가장 가까운 일꾼이 그 하베스터의 빈 8이웃 칸을 장벽으로 메움(침입자에 가까운 칸 먼저, `cuts` 아닌 칸만), 기준 e47 | 57–39 → 47–49 | 9 / 19 | 버림(순 −10). **작동은 함**: r150까지 잃은 하베스터 2.57 → **2.02**/판, 우리 하베스터 곁에 놓인 적 가시 1.52 → **1.16**/판(`harvloss.py`). 그러나 승패는 나빠짐(추론: 장벽 하나가 +1% 값 비율, 메우는 일꾼의 걸음과 Ti, 미확인) |
| (버림) E12 먼 광석(새 줄 ≥ 5)은 줄 먼저·하베스터 나중, 집에 위협이 있으면 먼 광석을 고르지 않음, 기준 머리 57–39 | 57–39 → 46–50 | 5 / 16 | 버림(열기 r1–15에도 L ≥ 5 광석을 고름 → 열기가 E9처럼 늦어짐) |
| (버림) E12b E12를 r100 뒤에만(Merch 확장 r128–184 꼴) | 57–39 → 55–41 | 0 / 2 | 버림(96판 중 25판에서 켜짐: 첫 확장 r104–962, 줄 5–35칸) |
