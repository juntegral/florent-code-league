# 마지막 반복의 패배 표 (007)

후보 bots/v5b, 챔피언 bots/v3, 판정 통과 (단계 None)

점수가 둘이다. d = 승패 점수의 맵별 평균(후보 대 챔피언, 후보 쪽 시점, -1..1), m = 여유 점수의 맵별 평균(-0.5..0.5, 모은 티타늄의 몫).
고르기·새 맵 확인은 m으로, 풀 확인은 d로 가른다. 음수 맵이 후보가 새는 곳이다(표는 m 순).

## 표적 상대 모드: bots/_probe/spike_raider.py (local_target: true, 로컬 시험 봇이라 실제 상대의 근거가 아니다)

표의 값은 Δ = (후보 대 표적) - (챔피언 대 표적), 같은 맵·seed. 음수 맵이 표적에게 나아지지 않은 곳이다.

### select

| 맵 | Δm | Δd |
|---|---|---|
| bank/b123_rot_30x24_isl | +0.000 | +0.00 |
| bank/b144_mx_20x14_isl | +0.000 | +0.00 |
| bank/b172_mx_36x36_isl | +0.000 | +0.00 |
| senja | +0.000 | +0.00 |
| oresund | +0.001 | +0.00 |
| dovre | +0.001 | +0.00 |
| bank/b084_rot_27x27 | +0.010 | -0.50 |
| hallands | +0.194 | +0.50 |
| bank/b298_rot_48x32 | +0.217 | +1.00 |
| bank/b175_my_30x30 | +0.242 | +0.50 |
| bank/b287_mx_28x24 | +0.398 | +1.00 |
| bank/b207_rot_30x30 | +0.481 | +1.00 |
| bank/b088_mx_28x28 | +0.519 | +1.00 |
| bank/b241_rot_10x10 | +0.629 | +1.50 |
| fano | +0.925 | +2.00 |

### confirm_new

| 맵 | Δm | Δd |
|---|---|---|
| bank/b079_mx_44x28_isl | +0.000 | +0.00 |
| bank/b184_rot_26x24_isl | +0.000 | +0.00 |
| bank/b216_rot_26x20_isl | +0.000 | +0.00 |
| bank/b266_rot_22x18_isl | +0.000 | +0.00 |
| bank/b282_my_24x18_isl | +0.000 | +0.00 |
| bank/b57_my_28x28_isl | +0.000 | +0.00 |
| bank/b19_rot_28x22 | +0.301 | +1.00 |
| bank/b093_rot_26x20 | +0.331 | +0.50 |
| bank/b15_mx_26x18 | +0.494 | +1.00 |
| bank/b147_rot_16x16 | +0.638 | +1.50 |
| bank/b47_mx_14x14 | +0.735 | +1.50 |
| bank/b38_my_24x24 | +0.758 | +1.50 |

### confirm_pool

| 맵 | Δm | Δd |
|---|---|---|
| samso | -0.043 | +0.00 |
| inari | +0.000 | +0.00 |
| lofoten | +0.461 | +1.00 |
| tjorn | +0.482 | +1.00 |
| heimaey | +0.504 | +1.00 |

## champion_guard

| 맵 | d | m |
|---|---|---|
| senja | +0.00 | +0.000 |
| fano | +0.00 | +0.000 |
| hallands | +0.00 | +0.000 |
| bank/b084_rot_27x27 | +0.00 | +0.000 |
| bank/b088_mx_28x28 | +0.00 | +0.000 |
| bank/b123_rot_30x24_isl | +0.00 | +0.000 |
| bank/b144_mx_20x14_isl | +0.00 | +0.000 |
| bank/b172_mx_36x36_isl | +0.00 | +0.000 |
| bank/b175_my_30x30 | +0.00 | +0.000 |
| bank/b207_rot_30x30 | +0.00 | +0.000 |
| bank/b287_mx_28x24 | +0.00 | +0.000 |
| bank/b298_rot_48x32 | +0.00 | +0.000 |
| oresund | +1.00 | +0.001 |
| dovre | +0.50 | +0.167 |
| bank/b241_rot_10x10 | +0.50 | +0.250 |

## gauntlet (상대별 후보 d와 챔피언 d, 같은 맵)

| 상대 | 맵 | 후보 | 챔피언 | 차이 |
|---|---|---|---|---|
| starter | hallands | +1.00 | +1.00 | +0.00 |
| starter | bank/b123_rot_30x24_isl | +1.00 | +1.00 | +0.00 |
| starter | bank/b298_rot_48x32 | +1.00 | +1.00 | +0.00 |
| starter | oresund | +1.00 | +1.00 | +0.00 |
| starter | bank/b172_mx_36x36_isl | +1.00 | +1.00 | +0.00 |
| starter | bank/b175_my_30x30 | +1.00 | +1.00 | +0.00 |
| starter | dovre | +1.00 | +1.00 | +0.00 |
| starter | bank/b144_mx_20x14_isl | +1.00 | +1.00 | +0.00 |
| starter | bank/b207_rot_30x30 | +1.00 | +1.00 | +0.00 |
| starter | bank/b241_rot_10x10 | +1.00 | +1.00 | +0.00 |
| starter | bank/b287_mx_28x24 | +1.00 | +1.00 | +0.00 |
| starter | bank/b084_rot_27x27 | +1.00 | +1.00 | +0.00 |
| starter | fano | +1.00 | +1.00 | +0.00 |
| starter | bank/b088_mx_28x28 | +1.00 | +1.00 | +0.00 |
| starter | senja | +1.00 | +1.00 | +0.00 |
| rush | hallands | +1.00 | +1.00 | +0.00 |
| rush | bank/b123_rot_30x24_isl | +1.00 | +1.00 | +0.00 |
| rush | bank/b298_rot_48x32 | +1.00 | +1.00 | +0.00 |
| rush | oresund | +1.00 | +1.00 | +0.00 |
| rush | bank/b172_mx_36x36_isl | +1.00 | +1.00 | +0.00 |
| rush | bank/b175_my_30x30 | +1.00 | +1.00 | +0.00 |
| rush | dovre | +1.00 | +1.00 | +0.00 |
| rush | bank/b144_mx_20x14_isl | +1.00 | +1.00 | +0.00 |
| rush | bank/b207_rot_30x30 | +1.00 | +1.00 | +0.00 |
| rush | bank/b241_rot_10x10 | +1.00 | +1.00 | +0.00 |
| rush | bank/b287_mx_28x24 | +1.00 | +1.00 | +0.00 |
| rush | bank/b084_rot_27x27 | +1.00 | +1.00 | +0.00 |
| rush | fano | +1.00 | +1.00 | +0.00 |
| rush | bank/b088_mx_28x28 | +1.00 | +1.00 | +0.00 |
| rush | senja | +1.00 | +1.00 | +0.00 |
| rush6 | hallands | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b123_rot_30x24_isl | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b298_rot_48x32 | +1.00 | +1.00 | +0.00 |
| rush6 | oresund | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b172_mx_36x36_isl | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b175_my_30x30 | +1.00 | +1.00 | +0.00 |
| rush6 | dovre | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b144_mx_20x14_isl | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b207_rot_30x30 | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b241_rot_10x10 | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b287_mx_28x24 | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b084_rot_27x27 | +1.00 | +1.00 | +0.00 |
| rush6 | fano | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b088_mx_28x28 | +1.00 | +1.00 | +0.00 |
| rush6 | senja | +1.00 | +1.00 | +0.00 |
| prev_v1 | hallands | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b123_rot_30x24_isl | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b298_rot_48x32 | +1.00 | +1.00 | +0.00 |
| prev_v1 | oresund | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b172_mx_36x36_isl | +0.00 | +0.00 | +0.00 |
| prev_v1 | bank/b175_my_30x30 | +1.00 | +1.00 | +0.00 |
| prev_v1 | dovre | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b144_mx_20x14_isl | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b207_rot_30x30 | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b241_rot_10x10 | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b287_mx_28x24 | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b084_rot_27x27 | +1.00 | +1.00 | +0.00 |
| prev_v1 | fano | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b088_mx_28x28 | +1.00 | +1.00 | +0.00 |
| prev_v1 | senja | +1.00 | +1.00 | +0.00 |
| early_sentinel | hallands | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b123_rot_30x24_isl | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b298_rot_48x32 | +1.00 | +1.00 | +0.00 |
| early_sentinel | oresund | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b172_mx_36x36_isl | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b175_my_30x30 | +1.00 | +1.00 | +0.00 |
| early_sentinel | dovre | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b144_mx_20x14_isl | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b207_rot_30x30 | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b241_rot_10x10 | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b287_mx_28x24 | +0.00 | +0.00 | +0.00 |
| early_sentinel | bank/b084_rot_27x27 | +1.00 | +1.00 | +0.00 |
| early_sentinel | fano | +1.00 | +1.00 | +0.00 |
| early_sentinel | senja | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b088_mx_28x28 | +1.00 | +0.00 | +1.00 |
| spike_mine | hallands | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b123_rot_30x24_isl | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b298_rot_48x32 | +1.00 | +1.00 | +0.00 |
| spike_mine | oresund | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b172_mx_36x36_isl | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b175_my_30x30 | +1.00 | +1.00 | +0.00 |
| spike_mine | dovre | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b144_mx_20x14_isl | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b207_rot_30x30 | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b241_rot_10x10 | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b287_mx_28x24 | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b084_rot_27x27 | +1.00 | +1.00 | +0.00 |
| spike_mine | fano | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b088_mx_28x28 | +1.00 | +1.00 | +0.00 |
| spike_mine | senja | +1.00 | +1.00 | +0.00 |
| prev_v2 | hallands | +1.00 | +1.00 | +0.00 |
| prev_v2 | bank/b123_rot_30x24_isl | +0.00 | +0.00 | +0.00 |
| prev_v2 | bank/b298_rot_48x32 | +1.00 | +1.00 | +0.00 |
| prev_v2 | bank/b172_mx_36x36_isl | +0.00 | +0.00 | +0.00 |
| prev_v2 | bank/b175_my_30x30 | +1.00 | +1.00 | +0.00 |
| prev_v2 | dovre | +1.00 | +1.00 | +0.00 |
| prev_v2 | bank/b144_mx_20x14_isl | +0.00 | +0.00 | +0.00 |
| prev_v2 | bank/b207_rot_30x30 | +1.00 | +1.00 | +0.00 |
| prev_v2 | bank/b241_rot_10x10 | +1.00 | +1.00 | +0.00 |
| prev_v2 | bank/b287_mx_28x24 | +1.00 | +1.00 | +0.00 |
| prev_v2 | bank/b084_rot_27x27 | +1.00 | +1.00 | +0.00 |
| prev_v2 | fano | +1.00 | +1.00 | +0.00 |
| prev_v2 | bank/b088_mx_28x28 | +1.00 | +1.00 | +0.00 |
| prev_v2 | senja | +1.00 | +1.00 | +0.00 |
| prev_v2 | oresund | +1.00 | +0.00 | +1.00 |
| spike_raider | bank/b084_rot_27x27 | +0.00 | +1.00 | -1.00 |
| spike_raider | hallands | +0.00 | +0.00 | +0.00 |
| spike_raider | bank/b123_rot_30x24_isl | +1.00 | +1.00 | +0.00 |
| spike_raider | oresund | +1.00 | +1.00 | +0.00 |
| spike_raider | bank/b172_mx_36x36_isl | +1.00 | +1.00 | +0.00 |
| spike_raider | bank/b175_my_30x30 | +0.00 | +0.00 | +0.00 |
| spike_raider | bank/b144_mx_20x14_isl | +1.00 | +1.00 | +0.00 |
| spike_raider | bank/b088_mx_28x28 | +0.00 | +0.00 | +0.00 |
| spike_raider | senja | +1.00 | +1.00 | +0.00 |
| spike_raider | dovre | +1.00 | +0.00 | +1.00 |
| spike_raider | bank/b207_rot_30x30 | +0.00 | -1.00 | +1.00 |
| spike_raider | bank/b241_rot_10x10 | +0.00 | -1.00 | +1.00 |
| spike_raider | bank/b298_rot_48x32 | +1.00 | -1.00 | +2.00 |
| spike_raider | bank/b287_mx_28x24 | +1.00 | -1.00 | +2.00 |
| spike_raider | fano | +1.00 | -1.00 | +2.00 |

