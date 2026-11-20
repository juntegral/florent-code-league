# 마지막 반복의 패배 표 (008)

후보 bots/v7a, 챔피언 bots/v4d, 판정 통과 (단계 None)

점수가 둘이다. d = 승패 점수의 맵별 평균(후보 대 챔피언, 후보 쪽 시점, -1..1), m = 여유 점수의 맵별 평균(-0.5..0.5, 모은 티타늄의 몫).
고르기·새 맵 확인은 m으로, 풀 확인은 d로 가른다. 음수 맵이 후보가 새는 곳이다(표는 m 순).

## 표적 상대 모드: bots/_probe/entrance_blocker.py (local_target: true, 로컬 시험 봇이라 실제 상대의 근거가 아니다)

표의 값은 Δ = (후보 대 표적) - (챔피언 대 표적), 같은 맵·seed. 음수 맵이 표적에게 나아지지 않은 곳이다.

### select

| 맵 | Δm | Δd |
|---|---|---|
| bank/b079_mx_44x28_isl | +0.000 | +0.00 |
| bank/b15_mx_26x18 | +0.000 | +0.00 |
| bank/b184_rot_26x24_isl | +0.000 | +0.00 |
| bank/b216_rot_26x20_isl | +0.000 | +0.00 |
| bank/b266_rot_22x18_isl | +0.000 | +0.00 |
| bank/b282_my_24x18_isl | +0.000 | +0.00 |
| oresund | +0.000 | +0.00 |
| senja | +0.000 | +0.00 |
| bank/b38_my_24x24 | +0.246 | +0.50 |
| bank/b19_rot_28x22 | +0.500 | +1.00 |
| dovre | +0.628 | +1.50 |
| bank/b147_rot_16x16 | +0.723 | +1.50 |
| bank/b093_rot_26x20 | +0.813 | +1.50 |
| fano | +0.981 | +2.00 |
| hallands | +0.982 | +2.00 |

### confirm_new

| 맵 | Δm | Δd |
|---|---|---|
| bank/b126_my_14x14_isl | +0.000 | +0.00 |
| bank/b37_mx_28x28_isl | +0.000 | +0.00 |
| bank/b39_mx_22x22 | +0.000 | +0.00 |
| bank/b267_rot_20x20 | +0.241 | +0.50 |
| bank/b174_my_20x30 | +0.241 | +0.50 |
| bank/b201_mx_23x23 | +0.244 | +0.50 |
| bank/b195_rot_30x28 | +0.487 | +1.00 |
| bank/b111_rot_23x23 | +0.728 | +1.50 |
| bank/b209_rot_22x22 | +0.822 | +2.00 |
| bank/b129_rot_31x31 | +0.922 | +2.00 |
| bank/b21_my_12x8 | +0.969 | +2.00 |
| bank/b40_my_14x14 | +0.981 | +2.00 |

### confirm_pool

| 맵 | Δm | Δd |
|---|---|---|
| inari | +0.000 | +0.00 |
| lofoten | +0.484 | +1.00 |
| tjorn | +0.500 | +1.00 |
| samso | +0.966 | +2.00 |
| heimaey | +0.986 | +2.00 |

## champion_guard

| 맵 | d | m |
|---|---|---|
| bank/b147_rot_16x16 | -1.00 | -0.500 |
| senja | +0.00 | +0.000 |
| oresund | +0.00 | +0.000 |
| fano | +0.00 | +0.000 |
| hallands | +0.00 | +0.000 |
| bank/b079_mx_44x28_isl | +0.00 | +0.000 |
| bank/b093_rot_26x20 | +0.00 | +0.000 |
| bank/b15_mx_26x18 | +0.00 | +0.000 |
| bank/b184_rot_26x24_isl | +0.00 | +0.000 |
| bank/b19_rot_28x22 | +0.00 | +0.000 |
| bank/b216_rot_26x20_isl | +0.00 | +0.000 |
| bank/b266_rot_22x18_isl | +0.00 | +0.000 |
| bank/b282_my_24x18_isl | +0.00 | +0.000 |
| bank/b38_my_24x24 | +0.00 | +0.000 |
| dovre | +0.00 | +0.001 |

## gauntlet (상대별 후보 d와 챔피언 d, 같은 맵)

| 상대 | 맵 | 후보 | 챔피언 | 차이 |
|---|---|---|---|---|
| starter | oresund | +1.00 | +1.00 | +0.00 |
| starter | bank/b282_my_24x18_isl | +1.00 | +1.00 | +0.00 |
| starter | bank/b184_rot_26x24_isl | +1.00 | +1.00 | +0.00 |
| starter | bank/b216_rot_26x20_isl | +1.00 | +1.00 | +0.00 |
| starter | bank/b079_mx_44x28_isl | +1.00 | +1.00 | +0.00 |
| starter | hallands | +1.00 | +1.00 | +0.00 |
| starter | bank/b266_rot_22x18_isl | +1.00 | +1.00 | +0.00 |
| starter | fano | +1.00 | +1.00 | +0.00 |
| starter | dovre | +1.00 | +1.00 | +0.00 |
| starter | bank/b147_rot_16x16 | +1.00 | +1.00 | +0.00 |
| starter | bank/b19_rot_28x22 | +1.00 | +1.00 | +0.00 |
| starter | bank/b38_my_24x24 | +1.00 | +1.00 | +0.00 |
| starter | bank/b093_rot_26x20 | +1.00 | +1.00 | +0.00 |
| starter | senja | +1.00 | +1.00 | +0.00 |
| starter | bank/b15_mx_26x18 | +1.00 | +1.00 | +0.00 |
| rush | oresund | +1.00 | +1.00 | +0.00 |
| rush | bank/b282_my_24x18_isl | +1.00 | +1.00 | +0.00 |
| rush | bank/b184_rot_26x24_isl | +1.00 | +1.00 | +0.00 |
| rush | bank/b216_rot_26x20_isl | +1.00 | +1.00 | +0.00 |
| rush | bank/b079_mx_44x28_isl | +1.00 | +1.00 | +0.00 |
| rush | hallands | +1.00 | +1.00 | +0.00 |
| rush | bank/b266_rot_22x18_isl | +1.00 | +1.00 | +0.00 |
| rush | fano | +1.00 | +1.00 | +0.00 |
| rush | dovre | +1.00 | +1.00 | +0.00 |
| rush | bank/b147_rot_16x16 | +1.00 | +1.00 | +0.00 |
| rush | bank/b19_rot_28x22 | +1.00 | +1.00 | +0.00 |
| rush | bank/b38_my_24x24 | +1.00 | +1.00 | +0.00 |
| rush | bank/b093_rot_26x20 | +1.00 | +1.00 | +0.00 |
| rush | senja | +1.00 | +1.00 | +0.00 |
| rush | bank/b15_mx_26x18 | +1.00 | +1.00 | +0.00 |
| rush6 | oresund | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b282_my_24x18_isl | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b184_rot_26x24_isl | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b216_rot_26x20_isl | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b079_mx_44x28_isl | +1.00 | +1.00 | +0.00 |
| rush6 | hallands | +0.00 | +0.00 | +0.00 |
| rush6 | bank/b266_rot_22x18_isl | +1.00 | +1.00 | +0.00 |
| rush6 | fano | +1.00 | +1.00 | +0.00 |
| rush6 | dovre | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b147_rot_16x16 | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b19_rot_28x22 | +0.00 | +0.00 | +0.00 |
| rush6 | bank/b38_my_24x24 | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b093_rot_26x20 | +1.00 | +1.00 | +0.00 |
| rush6 | senja | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b15_mx_26x18 | +1.00 | +1.00 | +0.00 |
| prev_v1 | oresund | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b282_my_24x18_isl | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b184_rot_26x24_isl | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b216_rot_26x20_isl | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b079_mx_44x28_isl | +1.00 | +1.00 | +0.00 |
| prev_v1 | hallands | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b266_rot_22x18_isl | +1.00 | +1.00 | +0.00 |
| prev_v1 | fano | +1.00 | +1.00 | +0.00 |
| prev_v1 | dovre | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b147_rot_16x16 | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b19_rot_28x22 | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b38_my_24x24 | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b093_rot_26x20 | +1.00 | +1.00 | +0.00 |
| prev_v1 | senja | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b15_mx_26x18 | +1.00 | +1.00 | +0.00 |
| early_sentinel | oresund | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b282_my_24x18_isl | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b184_rot_26x24_isl | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b216_rot_26x20_isl | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b079_mx_44x28_isl | +1.00 | +1.00 | +0.00 |
| early_sentinel | hallands | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b266_rot_22x18_isl | +1.00 | +1.00 | +0.00 |
| early_sentinel | fano | +1.00 | +1.00 | +0.00 |
| early_sentinel | dovre | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b147_rot_16x16 | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b19_rot_28x22 | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b38_my_24x24 | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b093_rot_26x20 | +1.00 | +1.00 | +0.00 |
| early_sentinel | senja | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b15_mx_26x18 | +1.00 | +1.00 | +0.00 |
| spike_mine | oresund | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b282_my_24x18_isl | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b184_rot_26x24_isl | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b216_rot_26x20_isl | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b079_mx_44x28_isl | +1.00 | +1.00 | +0.00 |
| spike_mine | hallands | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b266_rot_22x18_isl | +1.00 | +1.00 | +0.00 |
| spike_mine | fano | +1.00 | +1.00 | +0.00 |
| spike_mine | dovre | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b147_rot_16x16 | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b19_rot_28x22 | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b38_my_24x24 | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b093_rot_26x20 | +1.00 | +1.00 | +0.00 |
| spike_mine | senja | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b15_mx_26x18 | +1.00 | +1.00 | +0.00 |
| prev_v2 | oresund | +1.00 | +1.00 | +0.00 |
| prev_v2 | bank/b282_my_24x18_isl | +1.00 | +1.00 | +0.00 |
| prev_v2 | bank/b184_rot_26x24_isl | +1.00 | +1.00 | +0.00 |
| prev_v2 | bank/b216_rot_26x20_isl | +0.00 | +0.00 | +0.00 |
| prev_v2 | bank/b079_mx_44x28_isl | +0.00 | +0.00 | +0.00 |
| prev_v2 | hallands | +1.00 | +1.00 | +0.00 |
| prev_v2 | bank/b266_rot_22x18_isl | +0.00 | +0.00 | +0.00 |
| prev_v2 | fano | +1.00 | +1.00 | +0.00 |
| prev_v2 | dovre | +1.00 | +1.00 | +0.00 |
| prev_v2 | bank/b147_rot_16x16 | +1.00 | +1.00 | +0.00 |
| prev_v2 | bank/b19_rot_28x22 | +1.00 | +1.00 | +0.00 |
| prev_v2 | bank/b38_my_24x24 | +1.00 | +1.00 | +0.00 |
| prev_v2 | bank/b093_rot_26x20 | +1.00 | +1.00 | +0.00 |
| prev_v2 | senja | +0.00 | +0.00 | +0.00 |
| prev_v2 | bank/b15_mx_26x18 | +1.00 | +1.00 | +0.00 |
| spike_raider | oresund | +1.00 | +1.00 | +0.00 |
| spike_raider | bank/b282_my_24x18_isl | +1.00 | +1.00 | +0.00 |
| spike_raider | bank/b184_rot_26x24_isl | +1.00 | +1.00 | +0.00 |
| spike_raider | bank/b216_rot_26x20_isl | +1.00 | +1.00 | +0.00 |
| spike_raider | bank/b079_mx_44x28_isl | +1.00 | +1.00 | +0.00 |
| spike_raider | hallands | +0.00 | +0.00 | +0.00 |
| spike_raider | bank/b266_rot_22x18_isl | +1.00 | +1.00 | +0.00 |
| spike_raider | dovre | +0.00 | +0.00 | +0.00 |
| spike_raider | bank/b147_rot_16x16 | -1.00 | -1.00 | +0.00 |
| spike_raider | bank/b19_rot_28x22 | +1.00 | +1.00 | +0.00 |
| spike_raider | bank/b38_my_24x24 | +0.00 | +0.00 | +0.00 |
| spike_raider | bank/b093_rot_26x20 | -1.00 | -1.00 | +0.00 |
| spike_raider | senja | +1.00 | +1.00 | +0.00 |
| spike_raider | bank/b15_mx_26x18 | +0.00 | +0.00 | +0.00 |
| spike_raider | fano | +0.00 | -1.00 | +1.00 |
| prev_v3 | oresund | +1.00 | +1.00 | +0.00 |
| prev_v3 | bank/b282_my_24x18_isl | +0.00 | +0.00 | +0.00 |
| prev_v3 | bank/b184_rot_26x24_isl | +0.00 | +0.00 | +0.00 |
| prev_v3 | bank/b216_rot_26x20_isl | +0.00 | +0.00 | +0.00 |
| prev_v3 | bank/b079_mx_44x28_isl | +0.00 | +0.00 | +0.00 |
| prev_v3 | hallands | +0.00 | +0.00 | +0.00 |
| prev_v3 | bank/b266_rot_22x18_isl | +0.00 | +0.00 | +0.00 |
| prev_v3 | fano | +0.00 | +0.00 | +0.00 |
| prev_v3 | dovre | +0.00 | +0.00 | +0.00 |
| prev_v3 | bank/b147_rot_16x16 | +0.00 | +0.00 | +0.00 |
| prev_v3 | bank/b19_rot_28x22 | +0.00 | +0.00 | +0.00 |
| prev_v3 | bank/b38_my_24x24 | +0.00 | +0.00 | +0.00 |
| prev_v3 | bank/b093_rot_26x20 | +0.00 | +0.00 | +0.00 |
| prev_v3 | senja | +0.00 | +0.00 | +0.00 |
| prev_v3 | bank/b15_mx_26x18 | +0.00 | +0.00 | +0.00 |
| entrance_blocker | oresund | +1.00 | +1.00 | +0.00 |
| entrance_blocker | bank/b282_my_24x18_isl | +1.00 | +1.00 | +0.00 |
| entrance_blocker | bank/b184_rot_26x24_isl | +1.00 | +1.00 | +0.00 |
| entrance_blocker | bank/b216_rot_26x20_isl | +1.00 | +1.00 | +0.00 |
| entrance_blocker | bank/b079_mx_44x28_isl | +1.00 | +1.00 | +0.00 |
| entrance_blocker | bank/b266_rot_22x18_isl | +1.00 | +1.00 | +0.00 |
| entrance_blocker | dovre | +0.00 | +0.00 | +0.00 |
| entrance_blocker | senja | +1.00 | +1.00 | +0.00 |
| entrance_blocker | bank/b15_mx_26x18 | +1.00 | +1.00 | +0.00 |
| entrance_blocker | bank/b19_rot_28x22 | +1.00 | +0.00 | +1.00 |
| entrance_blocker | bank/b38_my_24x24 | +1.00 | +0.00 | +1.00 |
| entrance_blocker | hallands | +1.00 | -1.00 | +2.00 |
| entrance_blocker | fano | +1.00 | -1.00 | +2.00 |
| entrance_blocker | bank/b147_rot_16x16 | +1.00 | -1.00 | +2.00 |
| entrance_blocker | bank/b093_rot_26x20 | +1.00 | -1.00 | +2.00 |

