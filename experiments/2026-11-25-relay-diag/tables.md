# 표 (classify.py 출력, 87쌍, 41판)

명령: `python3 -I experiments/2026-11-25-relay-diag/classify.py > experiments/2026-11-25-relay-diag/tables.md`

## 1. 가시가 사라진 순간 d의 첫 실패 조건 (쌍 단위)

열: 쌍 수, 서로 다른 장면(base1·base5가 같은 상대·맵에서 똑같이 둔 판이 있어 같은 (상대, 맵, H, k, d)는 하나로 셈), 그중 새 적 가시가 d+5 안에 죽은 칸이나 H의 체비쇼프 1에 선 쌍(재점유, 결함 아님), 창 안(d…min(d+60, H 죽기 전)) 새 가시가 선 쌍, 그 뒤 다시 이어진 쌍(cut_b rec).

| 첫 실패 조건 | n | 서로 다른 장면 | 재점유 d+5 | 재점유 창 안 | 나중에 다시 이어짐 |
|---|---|---|---|---|---|
| (b) B4 closed but off the board | 20 | 16 | 11 | 14 | 0 |
| open at d; not given: no free worker | 17 | 13 | 3 | 4 | 0 |
| (b) B2 | 13 | 13 | 5 | 8 | 0 |
| (b) B3 | 8 | 8 | 0 | 1 | 0 |
| claimed at d; claimant on the task | 7 | 6 | 3 | 5 | 2 |
| claimed at d; claimant skips it (b.finished) | 5 | 4 | 0 | 3 | 0 |
| open at d; not given: no free worker (a busy worker skips its claim) | 5 | 5 | 1 | 2 | 1 |
| (b) B5 queued, not yet received | 3 | 3 | 1 | 1 | 1 |
| (b) passed, ore closed again before d | 2 | 2 | 0 | 0 | 0 |
| claimed at d; claimant on another branch | 2 | 2 | 0 | 0 | 0 |
| (b) B4 closed on the board after the builder read it (lag) | 2 | 1 | 0 | 2 | 0 |
| (b) passed, ore closed again before d (finish typ=3) | 1 | 1 | 1 | 1 | 0 |
| (b) B1 | 1 | 1 | 0 | 1 | 0 |
| open at d; not given: claimed ore within Manhattan 2 | 1 | 1 | 1 | 1 | 0 |
| 합 | 87 | 74 | 26 | 43 | 4 |

## 2. (a) rebuild 길

| 항목 | 쌍 |
|---|---|
| A1 죽을 때 그 칸에 b.ld를 쥔 빌더가 있음 | 2 |
| 창 안 어느 때든 죽은 칸에 b.ld (줄 알림·듀얼 알림 포함) | 18 |
| ld rebuild가 죽은 칸에 놓음 | 0 |

죽은 칸 b.ld를 놓은 이유(사건 수): {'duel2 dueled': 4, 'enemy spike gone': 1, 'no duel spot': 3, 'healed': 2, 'k>=3 alone': 1}

## 3. (b) reopen_check 길의 첫 실패, 창 끝까지(k−1 … min(d+60, H 죽기 전))

| (b) 첫 실패 | 쌍 |
|---|---|
| B1 | 2 |
| B2 | 8 |
| B3 | 3 |
| B4 closed but off the board | 24 |
| B4 closed on the board after the builder read it (lag) | 2 |
| B4 ore was claimed, not closed | 5 |
| B4 ore was open, not closed | 2 |
| B5 queued, not yet received | 1 |
| reopened | 40 |

## 4. d 뒤 라운드(…min(d+60, H 죽기 전))의 광석 H 상태 (쌍-라운드 합)

| 상태 | 쌍-라운드 |
|---|---|
| open | 1151 |
| closed off board | 826 |
| closed | 807 |
| claimed: claimant skips | 320 |
| claimed: claimant does ld | 208 |
| claimed: claimant on the task | 188 |
| claimed: claimant does defend | 56 |
| claimed: claimant does emergency | 23 |
| claimed: claimant does explore | 2 |
| claimed: claimant does ? | 2 |

열림인 라운드의 배정 안 된 이유(dec_claim.assign 로그): {'no free worker': 796, 'no free worker (a busy worker skips its claim)': 297, 'claimed ore within Manhattan 2': 35, 'free workers used up before H': 23}

'빈 일꾼 없음' 라운드의 바쁜 일꾼(클레임 쥔 일꾼)의 턴 쓰임(빌더-라운드): {'task/own': 2072, 'emergency/own': 768, 'ld/own': 525, 'explore+skip': 382, 'ld': 105, '?': 43, 'task': 38, 'defend/own': 21, 'guard+skip': 7, 'defend': 3}

(/own = 그 턴에 그 빌더의 b.task가 있음, +skip = 그 턴에 PT skip finished)

## 5. d 뒤 끊긴 자리(죽은 칸 체비쇼프 2) 안 우리 빌더의 턴 쓰임 (빌더-라운드)

| Builder.turn 가지 | 빌더-라운드 |
|---|---|
| task | 1533 |
| ld | 677 |
| emergency | 545 |
| explore | 423 |
| guard | 135 |
| defend | 123 |
| squad | 122 |
| sweep | 8 |

## 6. 상대·맵별 쌍 수와 첫 실패(약칭)

| 상대 | 쌍 | 판 | (b) B1 | (b) B2 | (b) B3 | (b) B4 closed but off the bo | (b) B4 closed on the board a | (b) B5 queued, not yet recei | (b) passed, ore closed again | claimed at d | open at d |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | 13 | 7 | 0 | 2 | 0 | 2 | 0 | 1 | 0 | 4 | 4 |
| EMPEROR Tung | 16 | 10 | 0 | 0 | 0 | 6 | 2 | 0 | 0 | 2 | 6 |
| Erebus | 17 | 10 | 0 | 1 | 2 | 5 | 0 | 1 | 1 | 5 | 2 |
| Pantheon | 11 | 6 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 1 | 8 |
| Torsko | 30 | 8 | 1 | 10 | 5 | 6 | 0 | 1 | 2 | 2 | 3 |

맵: {'fano': 18, 'hallands': 20, 'tjorn': 14, 'heimaey': 18, 'dovre': 9, 'senja': 8}
