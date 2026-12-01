# v104 짓기: `land.intercept`를 지도·자리별로 + 고치는 빌더 먼저 (2026-12-01)

실험 폴더 `experiments/2026-12-01-v104-intercept-all/`. 올리지 않음(메인 세션이 정함). 출발: v99 6절 다음 후보 (1) "고치는 적 빌더 옆 가시"(V99I 6/6), v91 `land.intercept`(`bots/v15/icpt.py`).

## 결과 한 줄

**미완(사용량 한도로 중단, 7절 인계).** 동작 변화 0개 — `bots/v15/mapcfg.py`에는 아무것도 넣지 않았다. `icpt.py`의 `h2`(고치는 빌더 먼저)는 기본 꺼짐이라 지금 봇과 판마다 같다. 지금까지(us W/L): **H(요격 전역 + 고치는 빌더 먼저)는 hallands B에서 RUSHT·거울에 새로 짐(W→L 2, 씨앗 1) → hallands B에는 넣지 않음.** sognefjord A 거울 L→W 1(씨앗 1), sognefjord A·B 인형·RUSHT·CUTT 새 패 0(씨앗 1–3). 고치기만 노리는 X는 hallands B 세 상대 씨앗 1에서 바탕과 같거나 W. 씨앗 6개를 채운 칸이 없어 받아들인 칸 없음.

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

로컬 `--tle 10`, `run104.py`(판마다 우리 자리 기준 승패, 요격 가시 수, 그중 고치는 빌더 먼저(`h=1`), go 표시, 요격 가시 옆에서 20라운드 안에 죽은 적 빌더(`cnt91.py`의 셈), 예외·시간 초과·인형 오류). 바탕 = 이 짓기 커밋의 `bots/v15`를 `mkup.py`로 만든 `v75` 폴더(v101 머지 전), 거울 상대도 그 폴더. 기계 부하(4코어에 load 25–35, 다른 에이전트와 함께)로 판당 3–4분이라, 처음 짠 "22칸 × 세 상대 × 6씨앗"(약 800판)은 불가능했다. 그래서:

- **켜지지 않은 판은 바탕 판이다.** `land.intercept` 갈래는 가시를 짓거나 걸을 때만 차례를 쓰고, 그 전에는 아무것도 바꾸지 않는다(`icpt.py`; 표시는 가시·go마다 남음). 팔 판에서 요격이 한 번도 안 움직였으면 바탕과 같은 판으로 적고(`=`), 바탕은 팔이 움직인 판에만 돌렸다(`addbase.py`). 확인: 움직이지 않은 팔 판 둘을 바탕으로 다시 돌려 승자·라운드·Ti까지 같았다(gotland B 거울 45,550/45,550, sognefjord A RUSHT 15,240/1,410).
- 칸을 줄였다: 씨앗 1 판에서 H가 hallands B를 잃은 뒤(아래), 남은 시간은 sognefjord 두 자리(고치기 판이 가장 많은 칸 중 하나, V99I의 출발점)와 hallands B(사용자가 지켜보라고 한 칸)에 썼다.

(표는 아래에 채움)

## 4. K5

(채움)

## 5. 남은 위험

- **인형은 고치지 않는다**(v99 4절). 그래서 고치는 빌더 먼저의 이득은 로컬 인형으로 보일 수 없다. 로컬에서 고치기를 하는 상대는 SENTRY(달리는 빌더가 우리 코어 곁 센티넬을 짓고 고침)와 우리 거울(빈 빌더의 `heal_adjacent`)뿐이다.
- **hallands B는 v101(`land.ring` + `gate_tur`)이 머지되기 전 바탕에서 시험했다.** v101 문서는 RUSHT·CUTT·거울에서 그 링이 열리지 않아 판마다 바탕과 같다고 적었으므로 그 세 상대의 결과는 이어진다(추론). SPIKER·SENTRY·인형에서 둘을 함께 켠 판은 돌리지 않았다(미확인).
- 고치는 빌더 옆 가시 칸이 적 가시의 옆이면 그 가시에 함께 맞는다(우리 가시 40 HP, 적 가시 12/4라운드). 칸 고르기에서 적 가시 옆을 피하는 것은 넣지 않았다(시험할 상대가 없음 — 다음 후보).

## 6. 명령 (레포 뿌리, S = 스크래치 `v104`, E = experiments/2026-12-01-v104-intercept-all)

```
python3 -I $E/heal104.py $S/heal.jsonl --par 3 ; python3 -I $E/heal104.py --sum $S/heal.jsonl > $E/heal_summary.txt
python3 -I experiments/2026-11-29-v37/mkup.py $S/up --src bots/v15 ; python3 -I bots/arch/mk.py $S/arch
python3 -I $E/mk104.py $S/up/v75 $S/up H I
python3 -I $E/run104.py $S $E/jobs104.txt $S/res.jsonl --par 5        # re-reads the jobs file; addbase.py queues base games
python3 -I $E/addbase.py $S/res.jsonl $E/jobs104.txt
python3 -I $E/summ104.py $E/res104.jsonl H
```

## 7. 인계(handoff) — 2026-12-01 12:2x UTC, 사용량 한도로 중단

**한 것**
- `bots/v15/icpt.py`: `land.intercept` 여섯째 값 `h2`(고치는 빌더 먼저; 다섯째 `None` = 두 자리). `h2` 없으면 v91과 같은 코드 경로·순서(andoya A·aland A 살아 있는 설정 영향 없음). `params.py` 설명. params_lint 위반 0, upload_lint 0(H·X 폴더).
- 서버 세기: `heal_summary.txt`(고치기 있는 판 260/320, 진 판 211/248), `healpos_summary.txt`(고치는 빌더 r² 50 안 83%, 98 안 94%, 머묾 가운데 11라운드).
- 판 결과 `res104.jsonl`(31판), 요약 `summary.txt`(`summ104.py`). 같은 판 확인 4번(팔이 안 움직인 판 = 바탕 판, 승자·라운드·Ti 같음).

**지금까지 결과 (us W/L, 팔/바탕, `*` = 요격이 움직임, `=` = 안 움직여 바탕 판)**

| 칸 | 상대 | H | X | 판정 |
|---|---|---|---|---|
| hallands B | RUSHT s1 | **L*/W** (Ti 300 vs 3,500) | W/W (같은 판) | H 새 패 |
| hallands B | 거울 s1 | **L*/W** (750 vs 2,920) | W*/W (go 4, 가시 0) | H 새 패 |
| hallands B | CUTT s1 | W*/W (가시 9, 죽인 것 0) | W/W | |
| sognefjord A | 거울 s1 | **W*/L** (17,130 vs 8,080; 가시 5, 죽인 적 빌더 3) | L/L | H L→W |
| sognefjord A | clk62a 인형(충실) s1–3 | W/W ×3 (바탕도 V99F로 이미 이김) | – | 해 없음 |
| sognefjord A | RUSHT·CUTT s1 | W/= | – | 같음 |
| sognefjord B | 거울 s1 | W*/W (가시 3, 죽인 것 1) | W/W | |
| sognefjord B | clk69b 인형 s1–3 | W* ×3 (가시 2, go 9, 죽인 것 2), 바탕 대기 중 | – | 바탕 미확인 |
| sognefjord B | RUSHT·CUTT s1 | W/= | – | 같음 |
| gotland B | 거울·RUSHT·CUTT s1 | W/= (안 움직임) | – | 같음 |

고치는 빌더 먼저(`h=1`) 가시: 지금까지 0개(로컬 상대가 거의 안 고침). 예외 0, 시간 초과 0, 인형 오류 0.

**반쯤 한 것**: 큐 `jobs104.txt`(우선순위 순; `queue104.py`가 다시 씀) — SENTRY(빌더가 센티넬을 고침 → `h2` 시험)·SPIKER, sognefjord A·B 거울 s2–6(+바탕), 인형 s4–6, RUSHT·CUTT s2–6, X hallands B s2–6, 인형 새 씨앗 7–12, 다른 칸 X 씨앗 1.

**다음 할 일(명령, 레포 뿌리, S = 새 스크래치)**
```
python3 -I experiments/2026-11-29-v37/mkup.py $S/up --src bots/v15 ; python3 -I bots/arch/mk.py $S/arch
python3 -I experiments/2026-12-01-v104-intercept-all/mk104.py $S/up/v75 $S/up H X
cp experiments/2026-12-01-v104-intercept-all/res104.jsonl $S/res.jsonl
python3 -I experiments/2026-12-01-v104-intercept-all/queue104.py $S/res.jsonl experiments/2026-12-01-v104-intercept-all/jobs104.txt
python3 -I experiments/2026-12-01-v104-intercept-all/run104.py $S experiments/2026-12-01-v104-intercept-all/jobs104.txt $S/res.jsonl --par 5   # 백그라운드 하나
python3 -I experiments/2026-12-01-v104-intercept-all/addbase.py $S/res.jsonl experiments/2026-12-01-v104-intercept-all/jobs104.txt   # 팔이 움직인 판의 바탕을 앞에
python3 -I experiments/2026-12-01-v104-intercept-all/summ104.py $S/res.jsonl H ; ... X
python3 -I experiments/2026-12-01-v104-intercept-all/mk104.py --write H sognefjord:A    # 받아들일 때만(씨앗 6 + 새 씨앗 7–12, 새 패 0)
```
주의: 바탕이 v101(hallands B `land.ring`) 머지로 바뀌었다 — 새 스크래치에서 다시 만들면 hallands B 판은 새 바탕이다(이전 hallands 결과와 섞지 말 것). 받기 후보 1순위: sognefjord A H(거울 L→W, 새 패 0 — 씨앗 2–6·7–12 필요). hallands B는 H 금지, X만 후보.

### v105 (2026-12-01 16:0x UTC, docs/build-v105-heimaey-orth-sogn-h-2026-12-01.md)

sognefjord A H(SH, 씨앗 2–12): 거울 4/11 → 11/11, RUSHT·CUTT·clk62a 같은 판, SPIKER 11/11 = 11/11(Ti 판당 −3.7k), **SENTRY 5/11 → 3/11(W→L 3)** → MAPCFG에 넣지 않음. `h2` 없는 SI도 SENTRY 씨앗 6을 짐(요격 자체의 해). 서버 sognefjord A 12판 모두에 고치는 빌더가 시야에 들지만 TF 빌더는 r8부터 r² 50 안이라 `h2`의 몫은 순서뿐(`srvheal.txt`, `srvheal_all.txt`).
