# v104 짓기: `land.intercept`를 지도·자리별로 + 고치는 빌더 먼저 (2026-12-01)

실험 폴더 `experiments/2026-12-01-v104-intercept-all/`. 올리지 않음(메인 세션이 정함). 출발: v99 6절 다음 후보 (1) "고치는 적 빌더 옆 가시"(V99I 6/6), v91 `land.intercept`(`bots/v15/icpt.py`).

## 결과 한 줄

(아래 4절 뒤에 채움)

## 1. 왜: 적은 우리 쪽 반에서 자기 건물을 고친다 — 서버 판 세기 (`heal104.py`, `heal_summary.txt`)

서버 판 v66 이상, 상위 팀(TF·Clankers·Pantheon·Cookie SE·Fable Maximus) 320판(봉인 지도 빼고, 정찰 캐시에 리플레이가 있는 것 전부). 판마다 우리 쪽 반(우리 코어 중심에 더 가까운 칸)에 선 적 건물의 +4 HP 걸음(= 고치기 한 번)을 셌다.

- **고치기가 있는 판 260/320, 진 판 248 중 211(85%).** 고치기가 없는 칸은 gotland A(0/8)뿐이다. 고치기 걸음이 많은 칸: fano B 5,507(20판 모두 패), sognefjord B 4,912(23판 모두 패), hallands B 2,249(24패), fano A 1,815, tjorn B 1,743(24패), sognefjord A 1,540, lofoten A 1,417.
- 첫 고치기의 가운데 라운드는 r101.
- 고친 건물 중 가장 먼 것의 우리 코어에서의 r²(판마다): p25 32, 가운데 50, p75 90, p90 317. r² 50 안은 144/260판, **r² 98 안은 197/260판**. 그래서 고치는 빌더를 보는 반경 h2 = 98(= 대각 체비셰프 7; v95 1.2의 Clankers 가시 거리 p75 7과 같음)으로 했다. v91의 r² 50만으로는 고치는 빌더의 반쯤을 못 본다.
- **고치는 빌더가 선 자리**(`healpos104.py`, `healpos_summary.txt`; 고치기가 있는 진 판 211판, 적 빌더의 `builder_heal` 27,736번): 고치는 빌더의 우리 코어 칸(`core_xy`)에서의 r²는 p25 13, 가운데 25, p75 40, p90 65 — **r² 50 안 83%, r² 98 안 94%**. 같은 빌더·같은 칸에서 4라운드 안 간격으로 이어 고친 "머묾" 1,435번, 길이 가운데 11라운드(p75 34), 8라운드 이상 902번(그중 r² 50 안 710, r² 98 안 808). 즉 고치는 빌더는 v91 `land.intercept`의 "머무는 적 빌더" 조건에 대개 이미 든다. 고치는 빌더 먼저(`h2`)가 더하는 것은 순서와 r² 50–98 띠(+11%p)다.
- 셈 (v99 6절): 고치는 빌더 하나 +4/라운드, 우리 맞가시 하나 −3/라운드(12/4) → 맞가시 하나로는 못 이긴다. 고치는 빌더(40 HP)는 옆 가시 하나에 4번(16라운드) 맞으면 죽는다(R-SPK-01·05).

## 2. 바꾼 것

- `bots/v15/icpt.py`: `land.intercept`에 여섯째 값 `h2`(다섯째 `None` = 두 자리). `h2`가 있으면 내 코어 r² `h2` 안의 적 빌더 중 **적의 다친 건물(hp < max)의 직교 옆칸에 선 빌더**(고치기는 직교 4칸만 닿음)를 "고치는 빌더"로 보고, r2 밖이거나 두 번 보이지 않았어도 대상으로 넣고, 후보 칸을 고칠 때 그 빌더 옆 칸부터, 걸어갈 대상도 그 빌더부터 고른다. 표시 `DL land.intercept spike ... h=1`, `go ... h=1`. `h2`가 없으면 코드 경로·순서가 v91과 같다(andoya A·aland A의 살아 있는 설정은 그대로).
- `bots/v15/params.py`: `land.intercept` 설명 줄.
- 팔(`mk104.py`): **I** = 12개 지도 두 자리 `land.intercept (50, 10, 3, 6)`(aland r2 64), **H** = I + `h2` 98. 봉인 지도(inari·oresund·varanger)는 건드리지 않는다.

## 3. 시험

(채움)

## 4. K5

(채움)

## 5. 남은 위험

(채움)

## 6. 명령 (레포 뿌리, S = 스크래치 `v104`, E = experiments/2026-12-01-v104-intercept-all)

```
python3 -I $E/heal104.py $S/heal.jsonl --par 3 ; python3 -I $E/heal104.py --sum $S/heal.jsonl > $E/heal_summary.txt
python3 -I experiments/2026-11-29-v37/mkup.py $S/up --src bots/v15 ; python3 -I bots/arch/mk.py $S/arch
python3 -I $E/mk104.py $S/up/v75 $S/up H I
python3 -I $E/run104.py $S $E/jobs104.txt $S/res.jsonl --par 5        # re-reads the jobs file; addbase.py queues base games
python3 -I $E/addbase.py $S/res.jsonl $E/jobs104.txt
python3 -I $E/summ104.py $E/res104.jsonl H
```
