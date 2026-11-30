# v69 짓기: 포탑 없는 상대 끝내기 계획(tl.plan, Clankers 겨냥) (2026-11-30)

목표(메인 세션 지시): Clankers(#4)는 Ti 경주로 우리를 이긴다(fano·tjorn·lofoten 서버 20연패, gotland 0–15). 포탑을 짓지 않고 Ti를 쌓으며, 상위 팀은 코어를 부숴서만 이긴다. 판 안에서 포탑 없는 상대를 알아보고 코어를 빨리 부수는 계획을 짓는다. 올리지 않음. andoya·sognefjord MAPCFG는 건드리지 않음.

**한 줄:** `V69 = dict(V65, **{"tl.plan": (30, 120, 3, 10, 400)})`. 로컬 판정(시드 1, 15지도 × 두 자리): Clankers 대리 23/30(V65 23/30, 코어 파괴 14 대 12), V65·RUSHT·CUTT 상대 69/90(V65 68/90). V65·RUSHT·CUTT 상대로 새로 진 판 0, 뒤집혀 이긴 판 1(tjorn A 대 V65). 대리 상대 뒤집힘 +1(fano B) −1(heimaey B).

## 1. 해독: Clankers는 어떻게 생겼고, 무엇이 그를 죽였나

도구 `experiments/2026-11-30-v69-anticlankers/`(holdout 거름 `tools/replay/holdout.py`, 걸린 판 0; `ops/cache/match_info*`는 읽지 않음).

- **포탑 0.** `fluid_sides.jsonl`(상위 7 연구, 660쪽)에서 Clankers의 포탑 최대 수는 134판 모두 0. 다른 팀이 포탑을 한 번이라도 세운 판: TF 56%, O(1) 58%, Pantheon 69%, Merch 47%, Fable 30%, Erebus 32%. 상대가 r60까지 그 포탑을 **본** 판은 TF 23%, O(1) 31%, Pantheon 3%, 나머지 0%(재현, 같은 파일). 즉 "포탑을 못 봤다"만으로는 r30–60에 Clankers와 Fable·Merch·Erebus를 가를 수 없다. 가르는 것은 **적 코어 곁을 직접 본 것**이다.
- **r60 서명**(우리 서버 판 v46–49 대 Clankers 61판, `ourgames.txt`): 일꾼 4(가끔 5), 컨베이어 19–56, 하베스터 1–16, 가시 0–9, 런처는 andoya·samso·sognefjord·heimaey에서만 1–4, 센티넬·총은 61판 모두 0. 우리 첫 하베스터·줄 곁 가시 r11–45(v68 문서 1). 상대 쪽 첫 가시 중앙 r34(`fluid_sides`, 70%가 r60 안).
- **죽인 방법**(`killers.jsonl`, Clankers 코어 파괴 14판): 모두 센티넬(O(1) 한 판은 총). 첫 타격 r63–631, 놓을 때 탄약 90–1,850, 체비셰프 2–5. 코어에 쏜 수 28–89발(28발 = 500 HP, 치료가 없을 때).
- **Clankers의 답**(`sentfate.txt`): 우리 센티넬 곁에 가시 하나 + 일꾼 공격으로 센티넬을 10–40라운드에 죽이고, 코어를 고친다(센티넬 하나가 사는 동안 코어 치료 8–190번, 라운드당 2–3번 = 8–13 HP). 그래서 이긴 판은 센티넬을 **여럿 이어서** 세웠다: 우리 senja v48 B 승(r64–88에 7개, 탄약 376–516, r102 파괴), TF senja(r83–172에 7개, 탄약 560–710).
- **우리가 못 한 까닭**(`ourgames.txt`): 대 Clankers 15지도 가운데 9지도에서 우리 탄약이 r300까지 0(볼티움 광석은 지도 가운데라 Clankers가 먼저 가시를 놓음, fano B 첫 하베스터 (9,8)이 볼티움이었고 r25에 잃음). `strike.finish`는 탄약 140과 Ti ≥ 센티넬 + 40이 있어야 켜지므로 켜질 수 없었다. 서버 판 리플레이에는 우리 DL 표시가 없다(v46–49 판).

## 2. 지은 것: `tl.plan (r0, ammo, cap, keep, vgoal)` (`bots/v15/params.py`)

| 곳 | 내용 |
|---|---|
| 알아보기(`spikes.finish_gate`) | 원정 일꾼의 끝내기 문이 "tl"(적 코어를 직접 봤고 적 센티넬·총을 한 번도 모름)이면 코어에 알린다: `R_ENEMY_CORE` 보고, 도장 `comms.TL_STAMP`(511), 코어의 계획 비트가 켜질 때까지 다시 보냄(`builder.effect`) |
| 닫기(`builder.report_turrets`) | 계획이 켜진 판에서는 일꾼이 본 적 센티넬·총을 거리와 상관없이 `R_ETURRET`로 보고(전: 내 코어 r²100 안만). 원정 일꾼이 적 코어 곁 포탑을 보면 코어가 안다 |
| 코어(`core_unit.tl_step`) | r ≥ r0, 알림을 받음, 적 센티넬·총을 한 번도 모름(코어 시야나 보고), 경제 지도 아님 → 켜짐(`S_ENEMY` 31번 비트, `comms.pack_tl`). 한 번 보면 끝까지 꺼짐. 표시 `DL tl.plan on|off|volt` |
| 탄약(`dec_claim.key0`, `assign_greedy`) | 켜져 있고 탄약 + 2V < vgoal(400)이면 열린 볼티움 광석이 판의 맨 앞(곁 기다림 없음). V65는 이미 `volt.first`라 fano·lofoten(v68이 끈 곳)에서만 순서가 바뀐다 |
| 예비금(`world_econ.b_reserve`) | 켜져 있고 탄약 + 2V ≥ ammo(120)이면 일꾼의 작업 짓기가 센티넬 값 + keep(10)을 남김(원정 일꾼은 뺌) |
| 끝내기(`spikes.fin_need`) | 문 "tl" + 계획 비트일 때 끝내기 센티넬 문턱이 탄약 120(전 140), Ti 센티넬 + 10(전 + 40), 동시에 3개까지(전 2) |

입구: `bots/v15/entries.py` `V69`, 올림 입구 `bots/v15/main_v69.py`(+ MARK, 지도 플레이어), 세는 사본 `c_log_v69.py`(+ LOG), `experiments/2026-11-29-v37/mkup.py` ENT에 `v69`·`v69log`·`clxt`. 올림 폴더 `mkup.py OUT --src bots/v15`의 `v69`: 40 파일, hash **a409f9bcdbb4d648**.

### 시험 상대 CLXT(Clankers 대리, `bots/v15/c_log_clxt.py`, 올리지 않음)
V65의 경제와 지도 정석(gotland는 Clankers의 순서 그대로) + CUTT의 원정(낳은 일꾼이 우리 코어 가까운 줄부터 가시) + 줄 출발 없음 + 센티넬·총 짓기를 막은 컨트롤러(`can_build_*` False, `build_*` 아무것도 안 함). 코어 치료는 V65 그대로. **한계:** 경제가 진짜 Clankers보다 훨씬 약하다(대리 Ti 1–30k, Clankers 10.9–46.9k). 그래서 로컬은 "계획이 켜지고 코어를 더 빨리 부수나"만 보여 주고, Ti 경주의 압박은 재현하지 못한다.

## 3. 시도하고 뺀 것

- **켜기를 "r30까지 적 포탑을 못 봄"만으로**(`res_r2.jsonl`, `compare_r2_ungated.txt`): V65·RUSHT·CUTT 상대 65/90(V65 68/90), 새로 진 판 hallands A 대 RUSHT, senja B 대 CUTT, tjorn B 대 RUSHT, sognefjord B 대 V65. 이 상대들은 집 포탑을 늦게 짓거나 안 보여 줘서 계획이 30판 중 21–24판에서 켜졌다. → 원정 일꾼이 적 코어를 직접 본 뒤에만 켜짐(지금 판). 같은 판에서 원정 일꾼 이름 짓기의 λ 문 건너뛰기도 뺐다(sognefjord B Ti 18,280 대 19,410).
- 첫 판(`res_c1.jsonl`의 v69log)은 예비금 없이, 켜기 문 없이 돌린 판이다(대리 24/30, 코어 파괴 15).

## 4. 잰 것 (시드 1, `--tle 10`, 15지도 × 두 자리; `res_r3.jsonl` 대 기준 `base.jsonl`; 셈 `compare.py`, `tally.py`)

| 상대 | V69 이김 (코어 파괴) | V65 이김 (코어 파괴) | 계획이 켜진 판 / 끝까지 켜진 판 |
|---|---|---|---|
| CLXT | 23/30 (14) | 23/30 (12) | 17 / 17 |
| CUTT | 26/30 (15) | 26/30 (13) | 12 / 7 |
| RUSHT | 27/30 (13) | 27/30 (12) | 16 / 8 |
| V65 | 16/30 (8) | 15/30 (7) | 14 / 8 |

- 뒤집힘(`compare_r3.txt`): fano B 대 CLXT L→W(r286 파괴), tjorn A 대 V65 L→W(r590), heimaey B 대 CLXT W→L(계획 r242, Ti 1,290 대 4,890; 끝내기 센티넬 1 대 9).
- 대리 상대 코어 파괴가 빨라진 판: samso A r138(기준 r695), lofoten A r206(r454), dovre A·B r528·577(기준 r1000 Ti), aland B r353(r409). 늦어진 판: tjorn B r320(r225), fano A r610(r528).
- 같은 W/L에서 값을 치른 판: samso B 대 RUSHT 진 라운드 r108(기준 r782), fano B 대 CUTT r250(r574), gotland(Ti 경주 지도) V65 상대 Ti 30,100/16,390(기준 32,500/24,550). gotland는 대 Clankers 서버 0–15라 Ti를 잃어도 잃을 판이 없지만, 다른 상대에서는 값이다.
- 켜짐 확인: 경제 지도(inari·varanger·oresund)에서는 켜지지 않음(정석 경로). 켜진 뒤 꺼진 라운드는 적 포탑을 처음 안 때(예: fano A 대 V65 on r30 off r43, tjorn A 대 V65 on r58 off r215).

## 5. 안전

- 이 짓기의 판 384개(`res_c1`, `res_r2`, `res_r3`, `res_fix`, `res_fin`): EXIT 0, Traceback 0, V3 errors 0, over10 0. 시간 초과 둘: sognefjord CLXT 대 V65(우리 판 아님), aland CUTT 대 V69log 자리 B 1턴 → 같은 판을 다시 돌리니 0, 결과 같음(`res_fix.jsonl`).
- 같은 수 확인(`res_fix.jsonl`): 고친 코드의 V65(계획 꺼짐)가 고치기 전(커밋 8d009b8) V65와 fano·lofoten·tjorn·heimaey에서 승자·라운드·Ti까지 같다.
- 최종 폴더 확인(`res_fin.jsonl`): fano B 대 CLXT W r286 Ti 890, tjorn A 대 V65 W r590 Ti 4,090 — `res_r3`와 같다.
- 합친 뒤(v67 throw-map 덮어쓰기, 활성 v51 포함) 확인 8판(`res_m.jsonl`): andoya·sognefjord 두 자리에서 V69는 계획이 켜지지 않고 V65와 같은 수, fano B·tjorn A·samso A 대 CLXT·lofoten A 대 RUSHT는 `res_r3`와 같은 수. 합친 올림 폴더 `v69` 42 파일, hash **9d3c3a9fcd214093**.
- `tools/upload_lint.py` 0 문제, `tools/params_lint.py` EXIT 0. 올리지 않음.

## 6. 서버에서 볼 것(예측, 틀릴 수 있게)

- 대 Clankers: `DL tl.plan on`이 원정 일꾼이 적 코어를 본 라운드(로컬 r30–250)에 서고 끝까지 꺼지지 않는다(Clankers 포탑 0). 끝내기 센티넬(적 코어 체비셰프 ≤4)이 서는 판이 지금(v46–49: senja만)보다 는다. 그러나 탄약이 0인 지도(볼티움을 Clankers가 먼저 끊는 곳)에서는 여전히 서지 않을 것이다. 판정: Clankers 상대 코어 파괴 ≥ 1판, 아니면 이 계획은 탄약 문제를 못 푼 것.
- 대 TF·O(1): 그들의 센티넬을 r60 안에 보는 판(23–31%)은 켜지지 않는다. 나머지는 원정 일꾼이 적 코어 곁 포탑을 보기 전까지 켜질 수 있다(값: 볼티움 순서, 예비금 센티넬 한 값, 끝내기 문턱).
- 대 Fable·Merch·Erebus·Pantheon: 포탑이 없는 판(53–70%)에서는 켜진다. 그들은 Clankers처럼 코어 곁 포탑이 없으므로 끝내기 시도가 맞는 수다(가설).

## 7. 남은 것

- 탄약이 핵심이다. 볼티움 광석이 지도 가운데이고 Clankers의 첫 가시가 거기 선다. 계획이 켜지기 전(r30–250)에 이미 볼티움 줄을 잃는다. 다음: 원정 일꾼이 알기 전에도 Clankers 서명(포탑 0 + 가시 r11–45가 우리 첫 하베스터 곁)으로 볼티움 줄에 지뢰 고리(`chain.ring` "mine")를 거는 것.
- 끝내기 일꾼이 하나뿐이다. Clankers는 가시 하나로 센티넬을 죽인다. 원정 일꾼 둘(하나는 고치기)이 다음 표적.
- 시드 1뿐. 대리 상대는 진짜 Clankers의 경제를 재현하지 못한다.

## 8. 명령 (레포 뿌리에서, SCR = 스크래치)

- 해독: `python3 -I experiments/2026-11-30-v69-anticlankers/ourgames.py 46 > .../ourgames.txt`, `python3 -I .../sentfate.py senja Clank 46`, `... senja Clank 0 TF`, `... heimaey Clank 0 Panth`.
- 폴더: `python3 -I experiments/2026-11-29-v37/mkup.py SCR/up --src bots/v15`(기준 사본은 `mkup.py SCR/up0 8d009b8`).
- 판: `python3 -I experiments/2026-11-30-v69-anticlankers/run69.py SCR/up SCR/rep jobs_r3.txt 4 > res_r3.jsonl`; 셈 `python3 -I .../compare.py v69log v65log base.jsonl res_r3.jsonl`, `python3 -I .../tally.py v69log res_r3.jsonl`.
