# 마지막 반복의 패배 표 (003)

후보 bots/v3, 챔피언 bots/v2, 판정 통과 (단계 None)

점수가 둘이다. d = 승패 점수의 맵별 평균(후보 대 챔피언, 후보 쪽 시점, -1..1), m = 여유 점수의 맵별 평균(-0.5..0.5, 모은 티타늄의 몫).
고르기·새 맵 확인은 m으로, 풀 확인은 d로 가른다. 음수 맵이 후보가 새는 곳이다(표는 m 순).

## select

| 맵 | d | m |
|---|---|---|
| bank/b099_rot_24x24_isl | -0.50 | -0.027 |
| bank/b083_rot_28x22_isl | +0.00 | -0.003 |
| oresund | +0.00 | +0.000 |
| senja | +1.00 | +0.500 |
| fano | +1.00 | +0.500 |
| dovre | +1.00 | +0.500 |
| hallands | +1.00 | +0.500 |
| bank/b04_rot_22x22 | +1.00 | +0.500 |
| bank/b078_mx_23x23 | +1.00 | +0.500 |
| bank/b08_rot_22x22 | +1.00 | +0.500 |
| bank/b116_my_28x28 | +1.00 | +0.500 |
| bank/b117_my_20x30 | +1.00 | +0.500 |
| bank/b202_rot_18x24 | +1.00 | +0.500 |
| bank/b204_my_16x22 | +1.00 | +0.500 |
| bank/b248_my_20x30 | +1.00 | +0.500 |

## confirm_new

| 맵 | d | m |
|---|---|---|
| bank/b222_mx_22x22_isl | +0.00 | -0.007 |
| bank/b229_mx_30x28_isl | +0.00 | -0.007 |
| bank/b20_mx_18x24_isl | +0.00 | +0.000 |
| bank/b064_mx_38x24_isl | +0.00 | +0.000 |
| bank/b108_rot_10x14 | +0.50 | +0.321 |
| bank/b24_rot_20x30 | +1.00 | +0.500 |
| bank/b239_my_38x24 | +1.00 | +0.500 |
| bank/b163_my_44x28 | +1.00 | +0.500 |
| bank/b217_rot_32x32 | +1.00 | +0.500 |
| bank/b131_mx_48x32 | +1.00 | +0.500 |
| bank/b312_rot_20x30 | +1.00 | +0.500 |
| bank/b271_rot_16x16 | +1.00 | +0.500 |

## confirm_pool

| 맵 | d | m |
|---|---|---|
| inari | +0.00 | -0.000 |
| lofoten | +0.50 | +0.364 |
| tjorn | +1.00 | +0.500 |
| heimaey | +1.00 | +0.500 |
| samso | +1.00 | +0.500 |

## gauntlet (상대별 후보 d와 챔피언 d, 같은 맵)

| 상대 | 맵 | 후보 | 챔피언 | 차이 |
|---|---|---|---|---|
| starter | bank/b04_rot_22x22 | +1.00 | +1.00 | +0.00 |
| starter | bank/b204_my_16x22 | +1.00 | +1.00 | +0.00 |
| starter | bank/b116_my_28x28 | +1.00 | +1.00 | +0.00 |
| starter | bank/b078_mx_23x23 | +1.00 | +1.00 | +0.00 |
| starter | oresund | +1.00 | +1.00 | +0.00 |
| starter | fano | +1.00 | +1.00 | +0.00 |
| starter | bank/b202_rot_18x24 | +1.00 | +1.00 | +0.00 |
| starter | bank/b08_rot_22x22 | +1.00 | +1.00 | +0.00 |
| starter | bank/b083_rot_28x22_isl | +1.00 | +1.00 | +0.00 |
| starter | senja | +1.00 | +1.00 | +0.00 |
| starter | hallands | +1.00 | +1.00 | +0.00 |
| starter | bank/b117_my_20x30 | +1.00 | +1.00 | +0.00 |
| starter | bank/b248_my_20x30 | +1.00 | +1.00 | +0.00 |
| starter | bank/b099_rot_24x24_isl | +1.00 | +1.00 | +0.00 |
| starter | dovre | +1.00 | +1.00 | +0.00 |
| rush | bank/b04_rot_22x22 | +1.00 | +1.00 | +0.00 |
| rush | bank/b204_my_16x22 | +1.00 | +1.00 | +0.00 |
| rush | bank/b116_my_28x28 | +1.00 | +1.00 | +0.00 |
| rush | bank/b078_mx_23x23 | +1.00 | +1.00 | +0.00 |
| rush | oresund | +1.00 | +1.00 | +0.00 |
| rush | fano | +1.00 | +1.00 | +0.00 |
| rush | bank/b202_rot_18x24 | +1.00 | +1.00 | +0.00 |
| rush | bank/b08_rot_22x22 | +1.00 | +1.00 | +0.00 |
| rush | bank/b083_rot_28x22_isl | +1.00 | +1.00 | +0.00 |
| rush | senja | +1.00 | +1.00 | +0.00 |
| rush | hallands | +1.00 | +1.00 | +0.00 |
| rush | bank/b117_my_20x30 | +1.00 | +1.00 | +0.00 |
| rush | bank/b248_my_20x30 | +1.00 | +1.00 | +0.00 |
| rush | bank/b099_rot_24x24_isl | +1.00 | +1.00 | +0.00 |
| rush | dovre | +1.00 | +0.00 | +1.00 |
| rush6 | bank/b04_rot_22x22 | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b204_my_16x22 | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b078_mx_23x23 | +1.00 | +1.00 | +0.00 |
| rush6 | oresund | +1.00 | +1.00 | +0.00 |
| rush6 | fano | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b202_rot_18x24 | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b08_rot_22x22 | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b083_rot_28x22_isl | +1.00 | +1.00 | +0.00 |
| rush6 | senja | +1.00 | +1.00 | +0.00 |
| rush6 | hallands | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b117_my_20x30 | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b248_my_20x30 | +0.00 | +0.00 | +0.00 |
| rush6 | bank/b099_rot_24x24_isl | +1.00 | +1.00 | +0.00 |
| rush6 | dovre | +1.00 | +1.00 | +0.00 |
| rush6 | bank/b116_my_28x28 | +1.00 | +0.00 | +1.00 |
| prev_v1 | bank/b04_rot_22x22 | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b204_my_16x22 | +1.00 | +1.00 | +0.00 |
| prev_v1 | oresund | +1.00 | +1.00 | +0.00 |
| prev_v1 | fano | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b202_rot_18x24 | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b083_rot_28x22_isl | +1.00 | +1.00 | +0.00 |
| prev_v1 | hallands | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b248_my_20x30 | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b099_rot_24x24_isl | +1.00 | +1.00 | +0.00 |
| prev_v1 | dovre | +1.00 | +1.00 | +0.00 |
| prev_v1 | bank/b116_my_28x28 | +1.00 | +0.00 | +1.00 |
| prev_v1 | bank/b078_mx_23x23 | +1.00 | +0.00 | +1.00 |
| prev_v1 | bank/b08_rot_22x22 | +1.00 | +0.00 | +1.00 |
| prev_v1 | senja | +1.00 | +0.00 | +1.00 |
| prev_v1 | bank/b117_my_20x30 | +1.00 | +0.00 | +1.00 |
| early_sentinel | bank/b04_rot_22x22 | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b204_my_16x22 | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b116_my_28x28 | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b078_mx_23x23 | +1.00 | +1.00 | +0.00 |
| early_sentinel | oresund | +1.00 | +1.00 | +0.00 |
| early_sentinel | fano | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b202_rot_18x24 | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b08_rot_22x22 | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b083_rot_28x22_isl | +1.00 | +1.00 | +0.00 |
| early_sentinel | senja | +1.00 | +1.00 | +0.00 |
| early_sentinel | hallands | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b117_my_20x30 | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b248_my_20x30 | +1.00 | +1.00 | +0.00 |
| early_sentinel | bank/b099_rot_24x24_isl | +1.00 | +1.00 | +0.00 |
| early_sentinel | dovre | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b04_rot_22x22 | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b204_my_16x22 | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b116_my_28x28 | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b078_mx_23x23 | +1.00 | +1.00 | +0.00 |
| spike_mine | oresund | +1.00 | +1.00 | +0.00 |
| spike_mine | fano | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b202_rot_18x24 | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b08_rot_22x22 | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b083_rot_28x22_isl | +1.00 | +1.00 | +0.00 |
| spike_mine | senja | +1.00 | +1.00 | +0.00 |
| spike_mine | hallands | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b117_my_20x30 | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b248_my_20x30 | +1.00 | +1.00 | +0.00 |
| spike_mine | bank/b099_rot_24x24_isl | +1.00 | +1.00 | +0.00 |
| spike_mine | dovre | +1.00 | +1.00 | +0.00 |

