# 판정 엔진 2단계: 실제 판에서 갈래를 쳐서 미결 칸을 닫기

`tools/replay/judge.py`(시험 `tools/replay/test_judge.py`)의 결과다. 숫자는 이 폴더의 `branches.jsonl`, `rows.jsonl`, `verdicts.jsonl`, `cells_chosen.json`에서 `report.py`가 셌다.

## 무엇을 했나

- **칸.** 상황 말뭉치(`experiments/2026-11-20-situations`)에서 미결인 (상황, 우리 행동) 칸 가운데 판 5(= `bots/v4d`)의 해독해도 되는 판에 5판 이상 나온 칸을, 판 수가 많은 순으로 40개 골랐다(칸마다 앞의 15판). 여기에 "적 가시가 r80 전에 우리 코어 4칸 안의 사슬 옆에 섬" 칸(그 판 전부)을 더했다. 판마다 결정 라운드 R은 그 칸이 그 판에 처음 나온 라운드다.
- **갈래.** 우리 쪽은 `bots/_judge/main_branch.py`(v4d + 스위치, 모두 끄면 v4d)로 0라운드부터 둔다(따뜻한 갈래). 상대는 서버 기록을 그대로 두는 인형이다. 기준 갈래(바꿈 없음)와 대안 다섯(R 다음 라운드부터 하나를 켬: local_guard, home_clear, narrow, audit_noidle, lean)을 R+25까지 둔다(우리 코어가 R+26에 기권해 판을 끝낸다).
- **재현.** 기준 갈래가 R+25까지 서버 판과 모든 라운드에서 같아야 그 판을 쓴다: 기준 532개 가운데 532개가 같았다.
- **잰 것**(R → R+25): 이어진 하베스터 변화(d_conn), 그 사이 모은 티타늄의 우리 몫(ti_share), 우리 코어 HP 변화(d_core), 피해를 입고 없어진 우리 개체 수(losses), 적 코어 HP 변화(d_enemy_core, 낮을수록 우리에게 좋음), R+25의 묶음 단계(sq, 판정에 안 씀).
- **판정**(REFUTATION-META M22의 넷): 판마다 짝 차이(대안 − 기준), 지표마다 부호 뒤집기 검정, 모든 (칸, 대안, 지표)에 걸친 Holm. 대안이 한 지표 이상에서 낫고 어느 지표에서도 나쁘지 않으면 기록된 행동은 **범실**, 그 반대면 **잘함**, 모든 지표의 95% 구간이 여유 폭(d_conn 0.5, ti_share 0.03, d_core 10, losses 0.5, d_enemy_core 10) 안이면 **차이 없음**, 나머지는 **미결**이고 다음 시험과 그 값을 붙인다.
- **비용.** 갈래 3192개(기준 532, 대안 2660), 갈래 하나에 평균 1.8초(한 코어), 작업자 4.

## 결과 한눈에

(칸 × 대안) 205개: 잘함 0, 범실 2, 차이 없음 157, 미결 46.

| 대안 | 대안이 나음(기록 = 범실) | 대안이 나쁨(기록 = 잘함) | 차이 없음 | 미결 |
|---|---|---|---|---|
| local_guard | 1 | 0 | 23 | 17 |
| home_clear | 1 | 0 | 34 | 6 |
| narrow | 0 | 0 | 37 | 4 |
| audit_noidle | 0 | 0 | 30 | 11 |
| lean | 0 | 0 | 33 | 8 |

- 다섯 대안 모두 닫힌 칸: 18 / 41. 하나 이상 닫힌 칸: 41.
- "차이 없음" 157개 가운데 136개는 그 스위치가 25라운드 안에 어느 판에서도 아무것도 바꾸지 않은 경우다(그 칸에서 그 스위치는 잠자코 있다). 이것은 "그 상황에서 v4d의 응답이 최선"이라는 뜻이 아니라 "이 대안으로는 바뀌는 것이 없다"는 뜻이다. 나머지 21개는 바뀐 판이 있었지만 차이가 여유 폭 안이었다.
- 미결 46개는 모두 "잡음보다 크지 않고 여유 폭 안도 아님"이다(한쪽은 낫고 다른 쪽은 나쁜 "섞임"은 0개). 다음 시험은 짝 판 수와 그 값이다(아래).

## 칸마다

칸 이름은 `국면|이어진 하베스터|위협|적 빌더|묶음 단계|코어 :: 기록된 행동`이다. 칸 안의 글: 대안마다 판정(판 수, 그 가운데 대안이 무엇이든 바꾼 판 수).

| 칸 | 판 | local_guard | home_clear | narrow | audit_noidle | lean |
|---|---|---|---|---|---|---|
| open|c1-2|thr-none|en-none|sq0|core-full :: expand | 15 | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) |
| open|c3-5|thr-none|en-none|sq0|core-full :: expand | 15 | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) |
| r100|c6+|thr-none|en-none|sq0|core-full :: idle | 15 | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) |
| r50|c6+|thr-none|en-none|sq0|core-full :: idle | 15 | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) |
| open|c6+|thr-none|en-none|sq0|core-full :: idle | 15 | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) |
| r400|c6+|thr-none|en-none|sq0|core-full :: expand | 15 | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) |
| open|c1-2|thr-none|en-far|sq0|core-full :: expand | 15 | 미결 (1/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (1/15) | 차이 없음 (0/15) |
| open|c1-2|thr-none|en-none|sq0|core-full :: chain | 15 | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) |
| open|c1-2|thr-none|en-far|sq0|core-full :: chain | 15 | 차이 없음 (1/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) |
| open|c3-5|thr-none|en-none|sq0|core-full :: strike | 15 | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) |
| r50|c3-5|thr-none|en-far|sq0|core-full :: expand | 15 | 미결 (2/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) | 차이 없음 (0/15) |
| open|c0|thr-none|en-far|sq0|core-full :: expand | 15 | 미결 (5/15) | 미결 (2/15) | 차이 없음 (0/15) | 미결 (2/15) | 차이 없음 (0/15) |
| r50|c1-2|thr-none|en-far|sq0|core-full :: expand | 15 | 미결 (5/15) | 차이 없음 (0/15) | 차이 없음 (1/15) | 차이 없음 (0/15) | 차이 없음 (0/15) |
| open|c1-2|thr-none|en-near|sq0|core-full :: counter | 14 | 미결 (12/14) | 차이 없음 (3/14) | 차이 없음 (0/14) | 미결 (5/14) | 차이 없음 (0/14) |
| open|c6+|thr-none|en-none|sq0|core-full :: strike | 14 | 차이 없음 (0/14) | 차이 없음 (0/14) | 차이 없음 (0/14) | 차이 없음 (0/14) | 미결 (1/14) |
| r100|c6+|thr-none|en-none|sq3|core-full :: strike | 14 | 차이 없음 (0/14) | 차이 없음 (0/14) | 차이 없음 (1/14) | 차이 없음 (0/14) | 차이 없음 (0/14) |
| r200|c0|thr-near|en-near|sq0|core-full :: counter | 14 | 미결 (5/14) | 차이 없음 (2/14) | 차이 없음 (2/14) | 미결 (4/14) | 차이 없음 (0/14) |
| r50|c6+|thr-none|en-none|sq0|core-full :: expand | 14 | 차이 없음 (1/14) | 차이 없음 (0/14) | 차이 없음 (0/14) | 차이 없음 (0/14) | 차이 없음 (0/14) |
| open|c1-2|thr-none|en-near|sq0|core-full :: expand | 13 | 미결 (7/13) | 차이 없음 (0/13) | 차이 없음 (0/13) | 미결 (7/13) | 차이 없음 (0/13) |
| r100|c6+|thr-none|en-far|sq1|core-full :: strike | 13 | 차이 없음 (0/13) | 차이 없음 (0/13) | 차이 없음 (0/13) | 차이 없음 (0/13) | 미결 (7/13) |
| r100|c6+|thr-none|en-none|sq2|core-full :: strike | 13 | 차이 없음 (0/13) | 차이 없음 (0/13) | 차이 없음 (1/13) | 차이 없음 (0/13) | 차이 없음 (0/13) |
| r50|c1-2|thr-none|en-near|sq0|core-full :: expand | 13 | 미결 (6/13) | 차이 없음 (0/13) | 차이 없음 (0/13) | 미결 (5/13) | 차이 없음 (0/13) |
| r100|c6+|thr-none|en-far|sq0|core-full :: strike | 12 | 차이 없음 (1/12) | 차이 없음 (0/12) | 차이 없음 (0/12) | 차이 없음 (0/12) | 차이 없음 (0/12) |
| r100|c6+|thr-none|en-none|sq0|core-full :: chain | 12 | 차이 없음 (0/12) | 차이 없음 (0/12) | 차이 없음 (0/12) | 차이 없음 (0/12) | 차이 없음 (0/12) |
| r50|c3-5|thr-none|en-near|sq0|core-full :: expand | 12 | 미결 (3/12) | 차이 없음 (0/12) | 차이 없음 (0/12) | 차이 없음 (1/12) | 차이 없음 (0/12) |
| r50|c6+|thr-none|en-none|sq1|core-full :: expand | 12 | 차이 없음 (1/12) | 차이 없음 (0/12) | 차이 없음 (0/12) | 차이 없음 (0/12) | 미결 (8/12) |
| r100|c6+|thr-none|en-near|sq3|core-full :: strike | 11 | 차이 없음 (1/11) | 차이 없음 (0/11) | 차이 없음 (0/11) | 차이 없음 (0/11) | 차이 없음 (0/11) |
| r100|c6+|thr-none|en-none|sq0|core-full :: expand | 11 | 차이 없음 (0/11) | 차이 없음 (0/11) | 차이 없음 (0/11) | 차이 없음 (0/11) | 차이 없음 (0/11) |
| r200|c0|thr-none|en-near|sq0|core-full :: counter | 11 | 미결 (1/11) | 차이 없음 (0/11) | 차이 없음 (2/11) | 차이 없음 (1/11) | 차이 없음 (0/11) |
| r400|c0|thr-near|en-near|sq0|core-full :: idle | 11 | 미결 (4/11) | 미결 (2/11) | 미결 (2/11) | 미결 (1/11) | 차이 없음 (0/11) |
| r50|c3-5|thr-cut|en-near|sq0|core-full :: counter | 11 | 미결 (4/11) | 차이 없음 (1/11) | 차이 없음 (0/11) | 차이 없음 (1/11) | 미결 (1/11) |
| open|c0|thr-none|en-near|sq0|core-full :: counter | 10 | 미결 (8/10) | 미결 (3/10) | 미결 (1/10) | 미결 (7/10) | 차이 없음 (0/10) |
| open|c3-5|thr-none|en-near|sq0|core-full :: strike | 10 | 미결 (7/10) | 차이 없음 (0/10) | 차이 없음 (0/10) | 미결 (3/10) | 미결 (1/10) |
| r100|c0|thr-near|en-near|sq0|core-full :: counter | 10 | 미결 (5/10) | 미결 (3/10) | 미결 (2/10) | 미결 (3/10) | 차이 없음 (0/10) |
| r100|c6+|thr-none|en-none|sq1|core-full :: strike | 10 | 차이 없음 (1/10) | 차이 없음 (0/10) | 차이 없음 (0/10) | 차이 없음 (0/10) | 미결 (7/10) |
| r200|c0|thr-near|en-near|sq0|core-full :: heal | 10 | 미결 (6/10) | 미결 (3/10) | 차이 없음 (3/10) | 미결 (5/10) | 차이 없음 (0/10) |
| r400|c0|thr-near|en-near|sq0|core-full :: counter | 10 | 미결 (2/10) | 미결 (3/10) | 차이 없음 (1/10) | 차이 없음 (1/10) | 차이 없음 (0/10) |
| r50|c3-5|thr-none|en-none|sq0|core-full :: expand | 10 | 차이 없음 (0/10) | 차이 없음 (0/10) | 차이 없음 (0/10) | 차이 없음 (0/10) | 차이 없음 (0/10) |
| r50|c6+|thr-none|en-none|sq1|core-full :: strike | 10 | 차이 없음 (0/10) | 차이 없음 (0/10) | 차이 없음 (0/10) | 차이 없음 (0/10) | 미결 (8/10) |
| open|c6+|thr-none|en-none|sq0|core-full :: expand | 9 | 차이 없음 (0/9) | 차이 없음 (0/9) | 차이 없음 (0/9) | 차이 없음 (0/9) | 차이 없음 (0/9) |
| spike_chain_core<r80 | 23 | 범실 (21/23) | 범실 (18/23) | 미결 (3/23) | 미결 (10/23) | 미결 (1/23) |

### 닫힌 판정의 크기(짝 차이 평균과 95% 구간, 대안 − 기준; 부호는 우리에게 좋은 쪽이 +)

- **spike_chain_core<r80** × home_clear → 범실: the alternative is better on losses (Holm p < 0.05), worse on none. d_conn +0.348 [+0.0411, +0.654] (dz 0.487, Holm p 1); ti_share -0.008 [-0.0564, +0.0404] (dz -0.071, Holm p 1); d_core +3.57 [-1.87, +9] (dz 0.282, Holm p 1); losses +2.74 [+1.55, +3.93] (dz 0.99, Holm p 0.0154); d_enemy_core +0 [+0, +0] (dz 0.0, Holm p 1)
- **spike_chain_core<r80** × local_guard → 범실: the alternative is better on losses (Holm p < 0.05), worse on none. d_conn +0.261 [-0.277, +0.798] (dz 0.209, Holm p 1); ti_share -0.0361 [-0.119, +0.0472] (dz -0.186, Holm p 1); d_core +2.96 [-2.69, +8.61] (dz 0.225, Holm p 1); losses +4.22 [+2.82, +5.61] (dz 1.299, Holm p 0.00512); d_enemy_core +0 [+0, +0] (dz 0.0, Holm p 1)

## 적 가시가 r80 전에 코어 근처 사슬 옆에 섰을 때 (25라운드 안에서 어떤 응답이 나은가)

판 5의 판 23개에서 이 장면이 나왔고, 기준 갈래가 재현된 판은 23개다. 기준(v4d가 실제로 한 것)의 R → R+25: d_conn 평균 -1.09, ti_share 평균 0.37, d_core 평균 -10.3, losses 평균 7.96, d_enemy_core 평균 -21.7.

| 대안 | 판정 | 바꾼 판 | d_conn | ti_share | d_core | losses | d_enemy_core |
|---|---|---|---|---|---|---|---|
| audit_noidle | 미결 | 10/23 | +0.217 [-0.3, +0.735] | -0.0257 [-0.0911, +0.0398] | +0.348 [-0.369, +1.06] | +1.74 [+0.565, +2.91] | +0 [+0, +0] |
| home_clear | 범실 | 18/23 | +0.348 [+0.0411, +0.654] | -0.008 [-0.0564, +0.0404] | +3.57 [-1.87, +9] | +2.74 [+1.55, +3.93] | +0 [+0, +0] |
| lean | 미결 | 1/23 | +0.0435 [-0.0461, +0.133] | +0.0033 [-0.0035, +0.0101] | +0 [+0, +0] | +0.304 [-0.323, +0.931] | +21.7 [-23, +66.5] |
| local_guard | 범실 | 21/23 | +0.261 [-0.277, +0.798] | -0.0361 [-0.119, +0.0472] | +2.96 [-2.69, +8.61] | +4.22 [+2.82, +5.61] | +0 [+0, +0] |
| narrow | 미결 | 3/23 | +0.13 [-0.138, +0.399] | +0.0122 [-0.0075, +0.032] | +0 [+0, +0] | +0.696 [-0.118, +1.51] | +0 [+0, +0] |

- audit_noidle: no metric beyond noise and not inside the margins; 다음 시험: about 60 paired games (now 23) to resolve losses's observed difference; 215 s of branch time at 4 workers is about 1 min
- home_clear: the alternative is better on losses (Holm p < 0.05), worse on none
- lean: no metric beyond noise and not inside the margins; 다음 시험: about 551 paired games (now 23) to resolve ti_share's observed difference; 1976 s of branch time at 4 workers is about 8 min
- local_guard: the alternative is better on losses (Holm p < 0.05), worse on none
- narrow: no metric beyond noise and not inside the margins; 다음 시험: about 178 paired games (now 23) to resolve losses's observed difference; 638 s of branch time at 4 workers is about 3 min

**답(25라운드, 고정된 상대 아래).** v4d가 실제로 한 응답은 home_clear · local_guard에 견주어 범실이다. 둘 다 우리 손실(피해로 없어진 개체)을 줄였다. 손실을 가장 많이 줄인 것은 **local_guard**다(판당 4.22개 적음, 95% 구간 [2.82, 5.61]). home_clear는 이어진 하베스터도 구간이 0 위에 있다(+0.35 [0.04, 0.65]). 티타늄 몫의 차이는 둘 다 잡음 안이다. 상대가 기록대로만 움직이므로, 상대가 우리 가시에 맞대응하는 경우(예: 자기 가시를 고침)는 이 근거에 들어 있지 않다.

## 서버 거르기 후보

여러 칸에서 "잘함"(대안이 나음)을 받은 스위치는 없다. 그래서 규칙대로의 후보 목록은 비어 있다. 다만 가시 칸 하나에서 두 스위치가 확실히 나았고 어느 칸에서도 나쁘지 않았으므로, 그 칸을 겨눈 서버 거르기의 첫 후보로 적는다(아래 둘).
- **home_clear**: 나은 칸 1개, 나쁜 칸 0개. 한 칸뿐이라 후보로 올리지 않음.
- **local_guard**: 나은 칸 1개, 나쁜 칸 0개. 한 칸뿐이라 후보로 올리지 않음.

이 판정은 로컬의 짧은 지평(25라운드) 근거다. 관문이 아니다. 서버 거르기에서 다시 잰다.

## 미결 칸과 다음 시험

- 3개: about 241 paired games (now 10)
- 3개: about 265 paired games (now 11)
- 2개: about 216 paired games (now 15)
- 2개: about 107 paired games (now 10)
- 2개: about 78 paired games (now 10)
- 1개: about 106 paired games (now 15)
- 1개: about 85 paired games (now 10)
- 1개: about 54 paired games (now 10)
- 1개: about 359 paired games (now 15)
- 1개: about 114 paired games (now 14)
- 1개: about 43 paired games (now 14)
- 1개: about 51 paired games (now 13)
- 칸마다의 다음 시험과 값은 `verdicts.jsonl`의 `next_test`에 있다.

## 한계

- 상대는 기록을 그대로 두는 인형이라 갈래가 갈라진 뒤에는 반응하지 않는다(갈라진 뒤 기록이 깨지기 시작하는 데 중앙값 24.5라운드, `experiments/2026-11-20-branch-feasibility/record.json`). 그래서 지평을 25라운드로 묶었다. 이 지평 안에서도 상대의 응답이 빠진 만큼 대안이 좋아 보일 수 있다(특히 적 코어를 치는 lean).
- 갈래는 판 안의 개입이라 상관이 아니라 그 지평의 인과 효과다. 다만 상대가 고정된 조건의 인과다.
- 칸은 상황 말뭉치의 거친 열쇠(key2)이고, 결정 라운드는 그 칸이 판에 처음 나온 라운드 하나다.
- 미결의 "짝 판 N개"는 판 5의 판이 그만큼 더 있어야 한다는 뜻이다. 지금 쓸 수 있는 판 5의 판보다 많으면, 판 5와 똑같이 재현되는 다른 판(예: 서버의 v4d 판이 더 쌓이거나, 다른 판의 봇 폴더가 서버 판을 재현함을 먼저 확인)으로 늘려야 한다. 값은 갈래 하나의 잰 시간(평균 1.8초)으로 셌다.

---

> **정오표 (메인 세션, 2026-11-20).** 가시 칸의 "범실" 판정 2개는 반박 회로에서 살아남지 못해 거두었다(`docs/decisions.md`의 같은 날 항목, `experiments/2026-11-20-judge-review/`). 기록만 따라 두는 인형은 대안 갈래에서 행동의 11%가 깨지고, 가시가 쏘지 않는다. 가시가 반응하는 인형에서는 둘 다 "미결"이다. 줄어든 손실의 대부분도 사슬을 덜 지은 데서 왔다.
