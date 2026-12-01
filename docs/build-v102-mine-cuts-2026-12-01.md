# v102 짓기: 죽이지 않는 미리 깐 지뢰 줄이기 (2026-12-01, 중간 — 사용량 한계로 멈춤)

실험 폴더 `experiments/2026-12-01-v102-mine-cuts/`. **올리지 않음.** 활성 봇 동작 변화 **0개**(스위치 둘을 지었으나 기본 꺼짐, MAPCFG에 아직 넣지 않음).

## 1. 지은 것 (기본 꺼짐 — 다른 지도 그대로)

| 파일 | 내용 |
|---|---|
| `bots/v15/landmine.py`, `builder.py` | `land.mines` 자리 옵션 `"cap": N`(한 칸을 한 판에 N번까지만 깖), `"capx"`(cap 면제 칸 = 킬 근거 칸). 표시 `DL land.mines cap at=x,y n=N` |
| `bots/v15/race_sched.py`, `params.py` | 스위치 `race.skip_mines`(칸 튜플): 경주 순서(gotland TF 순서)의 지뢰 짓기를 그 칸에서 뺌. DL 색 `("land.mines","cap")` |
| `experiments/.../audit102.py` | (지도, 자리, 칸)별: 지금 MAPCFG 목록 출처, 깐 판, 깐 수, 다시 깐 수, 킬, Ti(6×깐 수, 하한), 첫 깖 라운드, 우리 빌더 길(step%), 광석 이웃. 결과 `audit102.txt/.json` |
| `mk102.py` | 팔 FB1 FB2(fano B) HA1 HA2(hallands A) HB1(hallands B) SA1 SB1(samso) HE1(heimaey A) LB1(lofoten B) AL1(aland choke) SN1(senja B choke) GT1(gotland skip) |
| `g102.py` | `tools/gate.py` + r200 Ti, 우리 지뢰 수 |
| `b1.sh`, `b2.sh`, `tab102.py` | 판 묶음(관문 RUSHT·CUTT·거울 씨앗 1–3, SPIKER·SENTRY 씨앗 1, 인형 씨앗 1–2), 짝 표 |

비용 근거: 지뢰 6 Ti × 배율, 그리고 **서 있는 동안 비용 배율 +1 %**(docs/design-v0.md 67줄). 다시 깔기가 많은 칸은 우리 줄이 그 칸에 서려고 지뢰를 부순다(`builder.py` "mine_yield", 1161줄) → 다시 깖 → 되풀이.

## 2. 서버 감사 (v55–71, `audit102.txt`)

판당 지뢰·킬 %: hallands A 33.8 / 1.6 %, samso A·B 43.2 / 3.6·5.5 %, fano B 23.8 / 5.3 %, gotland A·B 19.5·18.8 / 1.3·2.4 %, heimaey A 16.6 / 3.8 %, lofoten B 25.4 / 17.7 %, senja 30.7·23.7 %, andoya 26.7·16.7 %.
낭비 칸(목록 칸, 깐 수 / 판 / 킬): fano B (13,10) 608/63/0(우리 길 100 %), (8,12) 265/43/9, (14,8) 168/64/3, **(12,5) 84/64/1(광석 이웃), (11,4) 67/64/6**; hallands A (9,3) 556/46/1, (4,12) 428/46/0, (5,3) 174/39/2, (6,13) 70/45/0; hallands B (20,25) 712/68/7(3판); samso A (9,4) 638/49/5, (6,5) 443/47/6, (10,4) 136/49/0; samso B (18,20) 343/1, (18,21) 259/0, (17,17) 148/0; heimaey A (10,3) 205/43/6(2판), (8,4) 151/5(1판); lofoten B (25,19) 141/52/1; aland choke (4,9)(4,10)(9,4)/(22,27)(21,27)(27,22) 각 42–58판 0킬; senja B choke (22,25)(22,24) 55판 0킬; gotland TF 순서 지뢰 19칸 중 A 16칸·B 14칸 0킬.
주의: 서버 판은 판마다 그때의 목록이었다(v72+ 목록은 서버 판 없음).

## 3. 결과 (us W/L, 짝 씨앗, base = 지금 bots/v15의 v75)

fano B (`res/tab_fano_B.txt`): 관문+인형 23짝.

| 팔 | 승 | Ti r200 평균 | 지뢰/판 | L→W | W→L |
|---|---|---|---|---|---|
| base | 17/23 | 663 | 20.3 | – | – |
| FB1 ((13,10)(12,5) 뺌, 나머지 cap 2, (8,8)(11,4) 면제) | 15/23 | 627 | 14.5 | 0 | 2 (CUTT s3, clk69 s2) |
| FB2 (FB1 + (11,4)도 뺌) | 17/23 | **775** | 14.0 | 1 (CUTT s1) | 1 (CUTT s2: base W r1000 → L r199) |

FB2: 지뢰 −6.3/판, r200 Ti +17 %, 인형 12/12 그대로(clk69만 승자 충실, v93). 판정 기준(새 패 0)에 **CUTT s2 하나가 걸려 아직 통과 못 함** — 다시 돌려도 같았다(s1 base L r296 / FB2 W r235, s2 base W r1000 / FB2 L r199): **결정적인 새 패, FB2는 지금 꼴로는 불합격.** 다음 후보: FB2에서 (8,12)·(14,8) cap을 빼고 (13,10)·(12,5)·(11,4) 빼기만 남긴 변형. hallands A는 관문 일부만 돌았다(`res/gate_hallands_A.jsonl`). 나머지 칸은 안 돌았다. 예외·시간 초과 0, `params_lint`·`upload_lint` 0.

## 4. 인계(handoff)

- **끝남:** 감사, 스위치 둘(기본 꺼짐), 팔 12개, fano B 관문+인형 씨앗 1–2.
- **반쯤:** fano B CUTT s1·s2 혼자 다시 돌리기(결정성 확인), b1.sh의 hallands A 이후 칸(samso B, samso A, hallands B, heimaey A), b2.sh(gotland GT1).
- **다음(레포 뿌리, S = 스크래치 `v102`):**
  1. `python3 -I bots/arch/mk.py $S/ar && python3 -I experiments/2026-12-01-v102-mine-cuts/mk102.py $S/ar/v75 $S/ar FB1 FB2 HA1 HA2 HB1 SA1 SB1 HE1 LB1 AL1 SN1 GT1`; 인형 묶음은 `b1.sh`/`b2.sh` 머리 주석의 퍼펫을 `$S/pups`, `$S/pups2`에 복사(복사 명령은 이 문서 1절 목록 그대로: v93 fano, v86 tfn, v95 clm*, v94 clk/pan/tf, v77 tf, gauntlet merch/clankers, v88 hallands B).
  2. `python3 -I experiments/2026-12-01-v102-mine-cuts/g102.py --us base=$S/ar/v75 --us FB2=$S/ar/FB2 --opp cutt=$S/ar/cutt --cells fano:B --seeds 1-2 --par 1 --out $S/rerun.jsonl --scratch $S/gr` (혼자, 같으면 FB2 W→L 확정 → FB2 버림 또는 (11,4)만 남긴 변형).
  3. `bash experiments/2026-12-01-v102-mine-cuts/b1.sh $S 4`(이미 한 판은 jsonl에서 건너뜀), 이어서 `b2.sh $S 4`. 표: `python3 -I experiments/2026-12-01-v102-mine-cuts/tab102.py $S MAP SEAT ARM...`.
  4. 통과한 팔(새 패 0, Ti r200·끝 안 줄어듦)은 새 씨앗 7–12(인형·거울)로 다시 재고, `python3 -I mk102.py --print ARM`의 줄을 `bots/v15/mapcfg.py` 끝에 붙인 뒤 다른 지도 같음(2판) 확인.
  5. 이 문서에 지도별 표(지뢰·Ti 절약, 전/후, K5)를 채운다.
- K5 뒤집힐 확률: 아직 없음(활성 변화 0).
