# v110 짓기: 거리 우위 수비 `guard.zone` (2026-12-01)

실험 폴더 `experiments/2026-12-01-v110-zone-guard/`. 올리지 않음(메인 세션이 정함). 출발: 사용자 아이디어 "거리 우위 수비"(출처: 사용자, `docs/RULINGS.md` 2026-12-01 16:1x, 7d1d4735·6ffd100a 기보 리뷰).

## 결과 한 줄

RESULT_LINE

## 1. 사용자 아이디어와 엔진 사실

- 사용자(출처: 사용자): 하베스터가 가장 값진 재산이고, 하나가 깨지면 스노우볼이 구른다. 하베스터의 8이웃과 코어 가까운 줄 칸은 적 빌더가 가시를 심을 수 있는 칸이다. 우리 수비 빌더는 그 칸까지의 택시 거리가 다가오는 적 빌더의 거리보다 멀지 않아야 한다(같거나 작게).
- 사용자 관찰(출처: 사용자): fano A — TF 빌더가 우리 진영 한가운데 오래 서서 (3,7)에 센티넬을 지어도 반응 없음. samso A — 상대 빌더의 템포를 못 따라감. hallands B — Clankers 빌더가 (23,26)에 등을 기둥에 대고 세 면에 가시를 깔아 주 수급로를 막음.
- 엔진(`.venv/lib/python3.13/site-packages/fcode/_types.py`):
  - 빌더는 동서남북으로만 걷는다(`Direction.is_cardinal`: "Builder bots can only move in cardinal directions") → 걷는 거리는 정확히 택시(맨해튼) 거리다. 사용자가 고른 거리가 맞다.
  - 짓기·공격·고치기는 모두 직교 이웃 칸에만(`can_build_spike`, `can_fire`: "Builder bots may only target an orthogonally adjacent tile ... and only damage the building on it"). **빌더의 공격은 건물만 친다** — 적 빌더 자체를 칠 수단은 가시(`SPIKE_DAMAGE` 12, `SPIKE_FIRE_COOLDOWN` 4, 8이웃 모든 적)와 지뢰(`MINE_DAMAGE` 40 = `BUILDER_BOT_MAX_HP`, 숨김, 한 번)뿐이다. 그래서 "공격"은 적 건물(짓는 중인 가시·센티넬)에만 쓸 수 있고, 2/회라 가시(40 HP) 하나에 20번이다 — 이번 짓기에서는 쓰지 않았다.
  - 가시 20 Ti, 지뢰 6 Ti(기본, 서 있는 건물마다 배율이 오름 `get_scale_percent`), 부숴도 돌려받지 않음(`destroy`).

## 2. 바꾼 것

| 파일 | 내용 |
|---|---|
| `bots/v15/zguard.py` (새) | `guard.zone` = (r2, h, keep, cap, n[, z]). 위험 칸 = 내 하베스터의 체비셰프 1 빈칸 + 코어 블록 체비셰프 z(기본 3) 안의 내 컨베이어·분배기의 체비셰프 1 빈칸. 침입자 = 내 코어 r² r2 안이고 **우리 쪽**(내 코어까지 맨해튼 + 2 ≤ 적 코어까지, `mapmem.enemy_guess`)인 적 빌더. 위협 칸 = 침입자에서 맨해튼 h 안의 위험 칸, dE(t) = 가장 가까운 침입자의 거리. 자리 p의 점수 = max_t(\|p−t\|₁ − dE(t)). 내가 보는 내 빌더 중 점수가 낮은 n명이 수비수. **act**(land.intercept 바로 뒤): 급한 침입자(위협 칸 맨해튼 2 안, 또는 지난 턴부터 서 있고 4 안) 옆 빈칸이 내 직교 옆이면 가시, 아니면 침입자의 다음 걸음 칸(가장 가까운 위협 칸으로 한 칸 다가서는 직교 이웃)이 내 직교 옆이면 지뢰. **place**(집 경보·습격 뒤, 펄스·일감 앞): 맨해튼 5 안에서 점수가 가장 낮은 칸으로 걷고, 더 나은 칸이 없으면 선다. 일감이 있는 빌더는 act는 급할 때만, place는 침입자가 위험 칸 2 안이고 내 점수가 0보다 클 때만 걷고, 서지 않는다(경제 빌더를 묶지 않음 — 사용자의 "남는 빌더"). 쓰기마다 keep, R*(`world_econ.hold` 종류 "zguard"), 빌더마다 cap, 2라운드에 하나. 침입자를 못 보면 아무것도 하지 않는다. 표시 `DL guard.zone spike / mine / go / hold` |
| `bots/v15/builder.py` | `zguard.act` 갈래(icpt 다음), `zguard.place` 갈래(raid 다음, else 앞), `zg_*` 상태, STATES에 "zguard" |
| `bots/v15/params.py` | `CFG_LAYOUT` ("guard", ("zone",)), `_g("zguard")`, `guard.zone` 스위치(기본 False), `DL_COLOURS` 네 줄 |
| `bots/v15/mapcfg.py` | MAPCFG_LINE |

- 첫 판(한 갈래, 경제 빌더도 수비수가 됨, r² 100만 봄)은 fano A 대 RUSHT 씨앗 1을 **W r280 → L r200**으로 잃었다(go 66, hold 22, 우리 하베스터 3·컨베이어 23 잃음). fano는 작아서 r² 100이 판 거의 전부이고, 자기 쪽에서 일하는 적 빌더까지 "침입자"로 보아 빌더 넷이 번갈아 수비수가 됐다. 그래서 (1) 우리 쪽 조건, (2) act/place 두 갈래로 나누고 place를 집 경보(ld)·가시 치우기(unspike) 뒤로, (3) 일감 있는 빌더는 급할 때만으로 고쳤다. 고친 뒤 같은 판 W r222.
- 팔의 흐름(`mk110.py`): **Z**(keep 10, cap 6, 지뢰는 아무 침입자에게나) → fano A clk69 인형 W→L(r8부터 쓰기 16번, 모은 Ti 60) → **Z2**(keep 30, cap 4, 지뢰도 급한 침입자에게만) → fano A RUSHT 씨앗 1 W→L(돌진 중에 hold 13·가시·지뢰로 Ti를 씀) → **Z3**(포탑 위협(class 2) 동안 쓰기는 R*를 더 남기고, place는 쉼; RUSHT fano A 씨앗 1–6 6/6 = 바탕) → **Z4**(조정자 메시지로 받은 격자 게임 조사 `docs/grid-games-research-2026-12-01.md`의 두 점: (a) 내 답(가시·지뢰)은 짓는 데 한 라운드가 들므로 점수 = \|p−t\|₁ − (dE(t) − 1), 즉 사용자 ≤ 규칙보다 한 라운드 엄격; (b) Halite IV 0Zeta의 같은 꼴 수비는 여럿이 함께 오면 깨지므로 침입자마다 수비수 하나(그 침입자가 가장 가까운 위협 칸만으로 점수), n = 2까지). 아래 표는 Z4다. 조사의 "하베스터 하나를 찌르려면 적은 20칸 중 하나에 서야 함"은 가시 칸 t와 dE(t)로 이미 셈에 든다(적은 t의 직교 이웃에서 짓고, 그 칸은 t보다 한 걸음 짧음 — 그래서 −1). "8이웃을 채워 가시 칸을 없앰"은 이번에 짓지 않았다(5절).

## 3. 시험

### 3.1 전제: 사용자가 본 서버 판에서 거리 부등식이 깨져 있었나 (`edge110.py`, 재현)

사용자가 리뷰한 서버 판 다섯(메인 세션 스크래치의 리플레이를 읽기만 함)에서 라운드마다 침입자(우리 코어 r² 100 안 + 우리 쪽), 위험 칸(하베스터 8이웃 + 코어 블록 체비셰프 3 안 줄의 8이웃, 빈칸), 위협 칸(침입자 맨해튼 6 안), gap = min_우리빌더 max_t(\|우리−t\|₁ − dE(t))를 쟀다. gap > 0이면 사용자 부등식이 깨진 라운드다. "적 해로운 짓기" = 위험 칸이나 그 체비셰프 1에 선 적 가시·센티넬·거너·발사대·방벽.

| 판(우리 자리) | 침입자 라운드 | gap > 0 | gap ≥ 3 | 첫 gap > 0 | 적 해로운 짓기 (gap > 0일 때 / ≤ 0일 때) |
|---|---|---|---|---|---|
| 7d1d4735 g1 sognefjord A (TF) | 131 | 9 | 4 | r20 | 0 / 0 |
| 7d1d4735 g2 samso A (TF) | 96 | 89 | 38 | r20 | 3 / 0 |
| 7d1d4735 g3 fano A (TF) | 161 | 109 | 63 | r8 | 7 / 1 |
| 6ffd100a g6 hallands B (Clankers) | 143 | 121 | 84 | r43 | 11 / 0 |
| 6ffd100a g2 sognefjord B (Clankers, 이김) | 552 | 508 | 439 | r53 | 14 / 1 |
| 합 | 1,083 | 836 (77%) | 628 | | **35 / 2** |

같은 셈을 v70 이상 서버 패 중 대상 지도·자리마다 가장 새 판 3개(리플레이가 있는 것, 26판)에 돌렸다(`edgeall110.py ... 3 70`; heimaey·andoya·gotland는 v70 이상 패 리플레이가 없음):

| 지도 자리 | 판 | 침입자 라운드 | gap > 0 | 적 해로운 짓기 (gap > 0 / ≤ 0) |
|---|---|---|---|---|
| fano A | 3 | 932 | 312 | 19 / 9 |
| fano B | 3 | 1,050 | 518 | 32 / 4 |
| hallands A | 1 | 137 | 117 | 6 / 0 |
| hallands B | 3 | 831 | 757 | 27 / 0 |
| samso A | 3 | 746 | 532 | 22 / 1 |
| samso B | 1 | 142 | 114 | 9 / 1 |
| sognefjord A | 3 | 1,303 | 1,119 | 36 / 1 |
| sognefjord B | 3 | 1,287 | 1,031 | 37 / 4 |
| tjorn A | 3 | 1,403 | 688 | 24 / 3 |
| tjorn B | 3 | 307 | 231 | 6 / 2 |
| 합 | 26 | 8,138 | 5,419 (67%) | **218 / 25** |

v55 이상, 칸마다 4판(56판, `edgeall110.py ... 4 55`, 출력 스크래치 `edgeall55.txt`): 침입자 라운드 16,588 중 gap > 0 11,516(69%), 적 해로운 짓기 **511 / 43**. 칸별 gap > 0일 때 / ≤ 0일 때: andoya A 57/1, andoya B 36/0, fano A 22/10, fano B 42/4, hallands A 47/1, hallands B 35/0, heimaey A 30/3, heimaey B 56/2, samso A 29/1, samso B 30/1, sognefjord A 42/2, sognefjord B 42/6, tjorn A 32/6, tjorn B 11/6 (gotland: 리플레이 있는 패 없음).

- 사용자의 관찰은 숫자로 선다: 침입자가 우리 위험 칸 6칸 안에 있던 라운드의 77%에서 우리 빌더 누구도 사용자 부등식을 지키지 못했고, 위험 칸 곁에 선 적 해로운 건물 37개 중 35개가 그 라운드에 섰다. 다만 이것은 시간의 겹침이지 인과가 아니다(부등식이 지켜진 라운드가 적어 2개라는 몫도 작음).

## 4. K5

K5_SECTION

## 5. 남은 위험

RISK_SECTION

## 6. 명령 (레포 뿌리, S = 스크래치 `v110`, E = experiments/2026-12-01-v110-zone-guard)

```
python3 -I experiments/2026-11-29-v37/mkup.py $S/up --src bots/v15 ; python3 -I bots/arch/mk.py $S/arch
python3 -I $E/mk110.py $S/up/v75 $S/up Z                     # arm Z: guard.zone on the 8 target maps, both seats
python3 -I $E/jobs110.py Z 1 > $S/jobs.txt                    # (trimmed by hand to the cells in 3)
python3 -I $E/run110.py $S $S/jobs.txt $S/res.jsonl --par 2   # re-reads the jobs file; replays deleted after decoding
python3 -I $E/summ110.py $S/res.jsonl Z v75 [--md]            # before/after per cell, us W/L
```
