# 동점 깨기 시험: 경주 지도에서 TF 인형에게 왜 지나 (2026-11-30)

봇 코드는 바꾸지 않았다. 올리지 않았다. 활성 봇 = `bots/v15`(입구 v65, `mkup.py --src bots/v15`), 상대 = 인형 관문(`experiments/2026-11-30-gauntlet/`)의 `tf_oresund_{A,B}`·`tf_varanger_{A,B}` 칸과 거울(v65 대 v65). seed 1–3, `--tle 10`, 판 30개(`res.jsonl`).

## 1. 엔진의 동점 깨기 순서

- 순서(1000라운드까지 코어가 안 깨졌을 때): **① 모은 티타늄(titanium_collected) → ② 하베스터 수(harvesters) → ③ 남은 티타늄(titanium_stored) → ④ 동전(coinflip).** 근거: `docs/florent-docs.md:21`, `:813`, `:1676`; 결과 JSON의 `win_condition` 이름은 `.venv/.../fcode/commands/run.py:23-26`(엔진은 컴파일된 `.so`라 소스 없음).
- **모은 티타늄** = 코어에 배달된 것(`a_titanium_collected`). 패시브 수입은 안 셈(`docs/rules-audit.md:309`, g1).
- **하베스터 수** = 살아 있는 하베스터 전부(코어에 안 이어진 것·볼티움 하베스터 포함; `rules-audit.md:294,308,426`, g2·g3). 결과 JSON에는 수가 없고 리플레이(`decode.py`의 `kinds.harvester`)에서 센다.
- **남은 티타늄** = r1000 끝의 재고(`a_titanium`). 짓기·고치기로 쓰면 줄어든다.
- 동전은 seed의 함수다(거울 oresund A: seed 1·2 상대, seed 3 우리). 우리가 못 고른다.

## 2. 결과 (v65 대 …; 모은 Ti 우리/상대, 재고 우리/상대; 전체 줄은 `res.jsonl`)

| 지도 | 자리 | 상대 | seed 1/2/3 | 결정 기준 | 모은 Ti | 재고 | 하베스터(리플레이) | 건물 |
|---|---|---|---|---|---|---|---|---|
| oresund | A | TF 인형 | 패·패·승 | coinflip | 25,330/25,330 | 226/226 | 8/8 | 38/38 |
| oresund | A | 거울 | 패·패·승 | coinflip | 25,330 | 226/226 | - | 38/38 |
| oresund | B | TF 인형 | 승·승·승 | titanium_collected | 25,330/**24,980** | 226/42 | 8/**7** | 38/37 |
| oresund | B | 거울 | 승·승·패 | coinflip | 25,330 | 226/226 | - | 38/38 |
| varanger | A | TF 인형 | **패·패·패** | **harvesters** | 64,430/64,430 | 438/310 | **24/25** | 129/130 |
| varanger | A | 거울 | 패·승·승 | coinflip | 64,430 | 438/438 | - | 129/129 |
| varanger | B | TF 인형 | 승·승·승 | titanium_stored | 64,430/64,430 | 438/422 | 24/24 | 129/129 |
| varanger | B | 거울 | 승·패·패 | coinflip | 64,430 | 438/438 | - | 129/129 |
| inari | A / B | 거울 | A 패·패·승, B 승·승·패 | coinflip | 75,260 | 73,048/73,048 | - | 175/175 |

inari에는 TF 인형 칸이 없다(인형 관문은 우리가 진 칸만 만든다). 그래서 inari의 "재고 73,048 대 TF 72,933"은 이번에도 확인하지 못했다(미확인; v63 문서의 추정).

## 3. 칸별 판정과 고칠 수

- **varanger A: 확실히 진다(3/3, 하베스터 24 대 25).** 인형(TF 자리 B 대본)의 둘째 일꾼(b4)이 **r999에 (23,19)에 하베스터를 하나 더 짓는다**(재고 438 → 310, 하베스터 24 → 25; 리플레이 이벤트 r999 `place harvester 23,19`). 우리는 v63에서 b4를 r983에 자폭시켜(`bots/v15/race_sched_data.py:14`) 이 하베스터가 없다. v63 문서의 "TF 하베스터 24"(`docs/build-v62-race-opt-2026-11-29.md:47,65`)는 TF 자리 A 대본에서만 맞고, 자리 B의 TF는 25다. v63 직전 판(`5b79e8f^`)도 같은 칸에서 하베스터로 진다(재고 422/310).
  - 정확한 숫자: 이기려면 **하베스터 ≥ 26**, 또는 **하베스터 25이고 재고 ≥ 311**. TF의 25번째를 같이 지으면(r999, 128 Ti) 재고는 438 − 128 = **310 = TF의 310**이라 **동전**이 된다(짓기 전 재고가 같다는 것은 r999 행에서 읽은 계산; 추론). 결정적으로 이기려면 짓기 전 재고가 439 이상이거나(예: 펄스 값 하나를 1 싸게) 하베스터를 하나 더(26) 지어야 한다. 26번째는 b3(펄스 r89–995)이 r996–999에 지을 빈 광석이 닿아야 하는데 v63 기록(`…:46`)의 가장 가까운 빈 광석은 19–20걸음이다. 어느 쪽도 시험하지 않았다(코드 변경 금지).
- **varanger B: 이긴다(3/3, titanium_stored 438 대 422).** TF 자리 A 대본은 하베스터 24 / 재고 422라 v63의 +16이 맞게 작동한다. 서버에서 v46이 동전으로 졌던 것(재고 같음)과 맞는다.
- **oresund A: 동전(거울과 같이 seed 3개 중 1승).** 모은 Ti·하베스터(8/8)·건물(38/38)·재고(226/226) 모두 같아 ④까지 간다. 이기려면 **재고 ≥ 227** 또는 **하베스터 ≥ 9**. v62가 oresund에서 약 284판 변이로 모은 Ti(25,330)를 못 올렸고, 재고를 올리는 길은 모은 Ti를 잃는지 봐야 한다(미시험).
- **oresund B: 이 인형은 믿을 수 없다.** 인형은 모은 Ti가 24,980(서버의 TF는 25,330), 하베스터 7이라 titanium_collected로 우리가 이기지만, 인형이 서버 판을 못 재현한 결과다(`gauntlet/README.md` §3: Ti 차 350). 거울은 동전이다. 서버의 TF 재고가 226이면 동전, 더 많으면 진다(미확인). 이기려면 재고가 TF 서버 재고보다 커야 한다.

## 4. 요약 (결정적으로 이기는 칸은 varanger B뿐)

| 칸 | 결과 | 바꿀 숫자 |
|---|---|---|
| varanger A | 진다(harvesters 24 대 25) | 하베스터 26, 또는 25와 재고 ≥ 311(= 짓기 전 439) |
| varanger B | 이긴다(stored 438 대 422) | 없음 |
| oresund A | 동전 | 재고 ≥ 227 또는 하베스터 ≥ 9 |
| oresund B | 동전 추정(인형 신뢰 불가) | 재고 > TF 서버 재고(미확인) |
| inari | 인형 없음, 거울 동전 | v63 숫자(73,048 > 72,933)는 미확인 |

## 5. 명령 (레포 뿌리에서; S는 스크래치)

```
S=<스크래치>; E=experiments/2026-11-30-gauntlet; D=experiments/2026-11-30-tiebreak
python3 -I experiments/2026-11-29-v37/mkup.py $S/up --src bots/v15
python3 -I $E/run.py $S/up v65 $S/g --maps oresund varanger inari --teams tf --seeds 1 2 3 --par 6   # 인형 폴더 $S/g/pup/<칸>
python3 -I $D/run.py $S/up $S/g $S/tb                    # 인형·거울 30판, 결과 JSON 전체 -> $S/tb/res.jsonl
python3 -I tools/replay/decode.py $S/tb/rep/varanger_A_tf_s1.replay26 --out $S/tb/v.json
python3 -I $D/harv.py $S/tb/v.json                        # 하베스터 수가 갈리는 라운드와 재고
python3 -I experiments/2026-11-29-v37/mkup.py $S/up_old '5b79e8f^'   # v63 직전 판
```
