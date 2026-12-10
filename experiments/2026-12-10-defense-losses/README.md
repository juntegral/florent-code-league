# 수비가 약해서 진 서버 판 세기 (2026-12-10)

질문: 우리가 서버에서 진 판 가운데 "수비가 약해서" 진 것이 얼마인가. 지금까지는 작업 기록(`docs/retro-2026-12-sprint.md`)에만 있던 진단이라 디스크에 남은 판 기록으로 다시 센다.

## 자료와 한계

- 읽은 자료는 12-04(마지막 날)의 서버 판 해독 결과 세 묶음이다. 우리 판 기준 진 판 80개를 전부 읽었다.
  - A: `experiments/2026-12-04-weak/feat_ladder.jsonl` 래더 판(우리 v130–v140), 진 판 47개. 이 파일의 `x*` 줄은 다른 팀끼리의 판이라 뺐다.
  - B: `experiments/2026-12-04-weak/feat_top5_v139.jsonl` 상위 5팀 35판 가운데 진 판. 일곱째 TF 판 둘은 A의 TF139와 같은 판이라 한 번만 셌다. 15개.
  - C: `experiments/2026-12-04-v149health/loss.jsonl` v149 대 상위 5팀 진 판 18개(양식이 달라 A/B와 같은 열이 아니다. 적 가시 목록으로 같은 규칙을 맞췄다).
- **8강 0-7(potionarcher)의 판은 디스크에 없다.** 리플레이도 판 기록도 없고 `ops/results.jsonl`은 11-29에서 끝난다. 동결 뒤 래더(v161)도 같다. 그래서 본선 8강은 세지 못했다.
- 리플레이 원본은 이 컨테이너에 없다. 쓴 것은 이미 해독해 둔 체크포인트 열(r50–r200의 Ti 수입, 이은 수확기, 줄 손실, 우리 쪽 적 가시, 코어 타격)이다. 판을 장면으로 다시 읽은 것이 아니다.
- 서버 접속과 `ops/cache/match_info*` 열람은 하지 않았다.

## 먼저 적은 규칙 (`RULE.txt`, 계산 전)

순서대로 처음 맞는 것. 진 판만 센다.

| 분류 | 조건 |
|---|---|
| 시간/버그 (T) | 끝난 방식이 코어 파괴·티타늄 수집이 아님. 이 기록에는 TLE·예외 열이 없어 **볼 수 없음**(0이라고 단정하지 않음) |
| 수비-코어 (D1) | 끝난 방식 core_destroyed, 첫 코어 피격이 기록됨(우리 코어가 적 공격에 무너짐) |
| 수비-줄 (D2) | r1000 티타늄 판정패 + r200까지 접촉(우리 쪽 적 가시 3개 이상 또는 우리 줄 조각 20개 이상 손실) + r200 Ti 비(우리/상대) 0.8 미만 |
| 공격 실패 (A) | 판정패, D2 아님, 우리 습격이 적 코어를 한 번 이상 침 |
| 경제 (E) | 판정패, D2·A 아님, r200까지 접촉 없음(공격 없이 수입이 뒤처짐) |
| 불명 (U) | 나머지(접촉이 있지만 r200 Ti 비 0.8 이상, r200 체크포인트 없음 등) |

수비 몫 = (D1+D2)/진 판 수, 좁은 몫 = D1/진 판 수. 문턱(3, 20, 0.8)은 이 규칙을 쓰기 전에 정한 어림이라 아래에서 느슨한 문턱(가시 2, 줄 10, 비 1.0)으로 다시 센다.

## 합계 (진 판 80개)

| 분류 | 개수 | 몫 |
|---|---|---|
| 수비-코어 D1 | 26 | 32% |
| 수비-줄 D2 | 28 | 35% |
| 경제 E | 18 | 22% |
| 불명 U | 7 | 9% |
| 공격 실패 A | 1 | 1% |
| 시간/버그 T | 0(볼 수 없음) | - |

- **수비(D1+D2) = 54/80 = 68%**, 코어만 26/80 = 32%.
- 묶음별: A 47(D1 17, D2 19, E 6, U 5), B 15(D1 3, D2 10, E 1, U 1), C 18(D1 6, D2 11, U 1).
- 느슨한 문턱: D1 26, D2 40, E 7, U 7 → 수비 66/80 = **82%**. 즉 수비가 원인인 몫은 **68–82%**.
- 경제 18개 가운데 많은 수가 줄 손실 10–19개의 경계다(예: T5Fable lofoten r200 Ti 비 0.27, 우리 이은 수확기 0 대 8, 줄 17개 손실). 이것을 줄 방어 실패로 읽으면 82% 쪽이다.

## 한계와 읽는 법

- D1은 거의 전부 적 센티넬이 코어를 쏜 판이다(26개 중 25개가 센티넬, 1개가 일꾼 타격). 사용자가 꼽은 "수비 준비 부족"과 맞는 가장 깨끗한 근거다.
- D2는 "접촉이 있고 수입이 뒤처졌다"까지만 본다. 줄이 끊긴 원인이 적의 우세한 공격인지 우리가 막을 수 있었는데 못 막은 것인지는 이 열로 가를 수 없다(수비로 센 것은 규칙의 정의다).
- 래더 판은 v130–v149에서 나왔고, 마지막 날 쌓은 수비 패치 대부분(v150–v161)은 들어가기 전이다. 그래서 "지금 수비가 약하다"가 아니라 "그 시점의 수비가 졌다"의 집계다.

## 수비 패치가 켜졌나

- 이 판 기록에는 패치 표시(`DEF.*` 로그)가 없다. 리플레이 원본이 없어서 센 값이 아니다. 패치 4개(초반 지뢰, 일꾼 옆 지뢰, 위험한 맞서기, 센티넬 처치)는 대부분 12-04 17:3x–22:xx 커밋이라 래더 판(v130–v140)에는 들어 있지 않다(v149는 일부, 센티넬 처치 `DEF.mob`는 v152 이후). **켜진 횟수: 셀 수 없음.**
- 가까운 대용 수치(패치 때문이 아니다): A+B 진 판 62개 중 지뢰를 한 개라도 지은 판 55, r100 안에 첫 지뢰를 지은 판 46, 우리 지뢰로 적 일꾼이 죽은 판 9. D1(코어 파괴) 20판에서는 지뢰를 지은 판 20, r100 안 18, 적 일꾼이 지뢰로 죽은 판 3. 지뢰가 있었는데도 코어는 센티넬에 죽었다.

## 가장 강한 예

Pantheon130(B): 7판 가운데 코어 파괴로 진 판이 5(andoya r256, dovre r251, hallands r624, lofoten r410, sognefjord r244)이고 모두 적 센티넬의 코어 사격이었다. 첫 사격은 r115–r601이고 r200 Ti 비는 0.12–0.56이다. 나머지 aland도 줄 손실 22, 이은 수확기 0 대 10으로 D2다. 7판 중 6판이 수비 분류다. 또 TF139 andoya(A)는 첫 피격 r64, r103에 코어가 죽었다.

## 판별표

| src | match | file | map | opponent | our ver | class | evidence |
|---|---|---|---|---|---|---|---|
| A | 2ec20f1a | wDAO139_gotland_A | gotland | DAO | wDAO139 | D1 | core dead r574, first hit r298 by builder; Ti@200 1.11 [our core killed] |
| A | 2ec20f1a | wDAO139_sognefjord_A | sognefjord | DAO | wDAO139 | E | r200 Ti 0.95, enemy spikes on our half 0, lines lost 11, our linked 11 vs 12 |
| A | acb695ee | jazz140_gotland_B | gotland | jazz 2 | jazz140 | D1 | core dead r714, first hit r618 by sentinel; Ti@200 1.00 [our core killed] |
| A | acb695ee | jazz140_senja_B | senja | jazz 2 | jazz140 | D2 | r200 Ti 0.07, enemy spikes on our half 8, lines lost 29, our linked 0 vs 9 |
| A | acb695ee | jazz140_sognefjord_B | sognefjord | jazz 2 | jazz140 | D2 | r200 Ti 0.64, enemy spikes on our half 3, lines lost 43, our linked 4 vs 8 |
| A | 839ba221 | Leviathan139_andoya_A | andoya | Leviathan | Leviathan139 | U | r200 Ti 1.05, enemy spikes on our half 0, lines lost 41, our linked 10 vs 7 [contact, ratio>=0.8] |
| A | acb695ee | jazz140_varanger_B | varanger | jazz 2 | jazz140 | E | r200 Ti 0.81, enemy spikes on our half 0, lines lost 14, our linked 21 vs 24 |
| A | 839ba221 | Leviathan139_sognefjord_A | sognefjord | Leviathan | Leviathan139 | E | r200 Ti 0.88, enemy spikes on our half 0, lines lost 4, our linked 12 vs 8 |
| A | 839ba221 | Leviathan139_inari_A | inari | Leviathan | Leviathan139 | E | r200 Ti 1.03, enemy spikes on our half 0, lines lost 4, our linked 32 vs 40 |
| A | 839ba221 | Leviathan139_varanger_A | varanger | Leviathan | Leviathan139 | E | r200 Ti 1.03, enemy spikes on our half 0, lines lost 17, our linked 19 vs 24 |
| A | e9ad725c | TF139_andoya_A | andoya | TF | TF139 | D1 | core dead r103, first hit r64 by sentinel; Ti@200 - [our core killed] |
| A | e9ad725c | TF139_dovre_A | dovre | TF | TF139 | A | r200 Ti 0.87, enemy spikes on our half 1, lines lost 10, our linked 4 vs 7; our raid hit enemy core r276 |
| A | e9ad725c | TF139_heimaey_A | heimaey | TF | TF139 | D1 | core dead r188, first hit r69 by sentinel; Ti@200 - [our core killed] |
| A | e9ad725c | TF139_lofoten_A | lofoten | TF | TF139 | D1 | core dead r435, first hit r165 by sentinel; Ti@200 0.47 [our core killed] |
| A | 9b566511 | Coreflood138_andoya_A | andoya | Coreflood | Coreflood138 | U | r200 Ti 1.08, enemy spikes on our half 0, lines lost 40, our linked 10 vs 7 [contact, ratio>=0.8] |
| A | 9b566511 | Coreflood138_hallands_A | hallands | Coreflood | Coreflood138 | D2 | r200 Ti 0.55, enemy spikes on our half 2, lines lost 44, our linked 0 vs 2 |
| A | 9b566511 | Coreflood138_oresund_A | oresund | Coreflood | Coreflood138 | E | r200 Ti 0.94, enemy spikes on our half 0, lines lost 2, our linked 8 vs 8 |
| A | 9b566511 | Coreflood138_samso_A | samso | Coreflood | Coreflood138 | D2 | r200 Ti 0.32, enemy spikes on our half 5, lines lost 64, our linked 0 vs 3 |
| A | 9b566511 | Coreflood138_senja_A | senja | Coreflood | Coreflood138 | D2 | r200 Ti 0.13, enemy spikes on our half 0, lines lost 31, our linked 0 vs 6 |
| A | 9b566511 | Coreflood138_varanger_A | varanger | Coreflood | Coreflood138 | E | r200 Ti 0.57, enemy spikes on our half 0, lines lost 17, our linked 19 vs 24 |
| A | 9dc75d15 | wSS137_aland_A | aland | SS_bots | wSS137 | U | r200 Ti 0.96, enemy spikes on our half 4, lines lost 10, our linked 5 vs 6 [contact, ratio>=0.8] |
| A | fa9b2304 | jazz136_andoya_A | andoya | jazz 2 | jazz136 | D2 | r200 Ti 0.27, enemy spikes on our half 10, lines lost 55, our linked 0 vs 7 |
| A | fa9b2304 | jazz136_hallands_A | hallands | jazz 2 | jazz136 | D1 | core dead r853, first hit r830 by sentinel; Ti@200 0.36 [our core killed] |
| A | fa9b2304 | jazz136_gotland_A | gotland | jazz 2 | jazz136 | D2 | r200 Ti 0.75, enemy spikes on our half 0, lines lost 27, our linked 15 vs 15 |
| A | fa9b2304 | jazz136_lofoten_A | lofoten | jazz 2 | jazz136 | D1 | core dead r687, first hit r642 by sentinel; Ti@200 0.53 [our core killed] |
| A | fa9b2304 | jazz136_samso_A | samso | jazz 2 | jazz136 | D1 | core dead r538, first hit r509 by sentinel; Ti@200 0.31 [our core killed] |
| A | fa9b2304 | jazz136_senja_A | senja | jazz 2 | jazz136 | D1 | core dead r873, first hit r738 by sentinel; Ti@200 0.05 [our core killed] |
| A | 56799621 | wSheeesh135_sognefjord_B | sognefjord | Sheeesh--- | wSheeesh135 | D1 | core dead r185, first hit r153 by sentinel; Ti@200 - [our core killed] |
| A | 311c1809 | wAlpha134_andoya_A | andoya | AlphaDuck | wAlpha134 | E | r200 Ti 0.43, enemy spikes on our half 0, lines lost 19, our linked 1 vs 9 |
| A | 64754fe4 | O1v130_andoya_B | andoya | O(1) | O1v130 | D1 | core dead r383, first hit r48 by sentinel; Ti@200 0.20 [our core killed] |
| A | 64754fe4 | O1v130_oresund_B | oresund | O(1) | O1v130 | E | r200 Ti 1.03, enemy spikes on our half 0, lines lost 0, our linked 8 vs 8 |
| A | 64754fe4 | O1v130_gotland_B | gotland | O(1) | O1v130 | D2 | r200 Ti 0.57, enemy spikes on our half 3, lines lost 41, our linked 4 vs 12 |
| A | 64754fe4 | O1v130_sognefjord_B | sognefjord | O(1) | O1v130 | D1 | core dead r292, first hit r203 by sentinel; Ti@200 0.56 [our core killed] |
| A | 558db636 | Coreflood130_aland_A | aland | Coreflood | Coreflood130 | E | r200 Ti 0.92, enemy spikes on our half 2, lines lost 19, our linked 4 vs 7 |
| A | 558db636 | Coreflood130_andoya_A | andoya | Coreflood | Coreflood130 | U | r200 Ti 1.07, enemy spikes on our half 0, lines lost 34, our linked 10 vs 7 [contact, ratio>=0.8] |
| A | 64754fe4 | O1v130_varanger_B | varanger | O(1) | O1v130 | U | r200 Ti 1.09, enemy spikes on our half 0, lines lost 32, our linked 22 vs 20 [contact, ratio>=0.8] |
| A | 558db636 | Coreflood130_fano_A | fano | Coreflood | Coreflood130 | D2 | r200 Ti 0.09, enemy spikes on our half 2, lines lost 20, our linked 0 vs 3 |
| A | 558db636 | Coreflood130_gotland_A | gotland | Coreflood | Coreflood130 | E | r200 Ti 0.80, enemy spikes on our half 0, lines lost 1, our linked 16 vs 17 |
| A | 558db636 | Coreflood130_hallands_A | hallands | Coreflood | Coreflood130 | E | r200 Ti 0.80, enemy spikes on our half 0, lines lost 19, our linked 1 vs 4 |
| A | 558db636 | Coreflood130_lofoten_A | lofoten | Coreflood | Coreflood130 | D2 | r200 Ti 0.27, enemy spikes on our half 2, lines lost 48, our linked 0 vs 3 |
| A | 7b7b3357 | Pantheon130_andoya_B | andoya | Pantheon | Pantheon130 | D1 | core dead r256, first hit r115 by sentinel; Ti@200 0.14 [our core killed] |
| A | 7b7b3357 | Pantheon130_dovre_B | dovre | Pantheon | Pantheon130 | D1 | core dead r251, first hit r209 by sentinel; Ti@200 0.52 [our core killed] |
| A | 7b7b3357 | Pantheon130_aland_B | aland | Pantheon | Pantheon130 | D2 | r200 Ti 0.20, enemy spikes on our half 2, lines lost 22, our linked 0 vs 10 |
| A | 7b7b3357 | Pantheon130_hallands_B | hallands | Pantheon | Pantheon130 | D1 | core dead r624, first hit r601 by sentinel; Ti@200 0.56 [our core killed] |
| A | 7b7b3357 | Pantheon130_lofoten_B | lofoten | Pantheon | Pantheon130 | D1 | core dead r410, first hit r370 by sentinel; Ti@200 0.14 [our core killed] |
| A | 7b7b3357 | Pantheon130_sognefjord_B | sognefjord | Pantheon | Pantheon130 | D1 | core dead r244, first hit r143 by sentinel; Ti@200 0.12 [our core killed] |
| A | 61ad22d9 | wJuusto130_fano_B | fano | Juusto | wJuusto130 | E | r200 Ti 0.04, enemy spikes on our half 0, lines lost 1, our linked 0 vs 4 |
| B |  | T5Clankers_dovre_B | dovre | T5Clankers | t5 | U | r200 Ti 0.99, enemy spikes on our half 4, lines lost 31, our linked 1 vs 6 [contact, ratio>=0.8] |
| B |  | T5Clankers_aland_B | aland | T5Clankers | t5 | D2 | r200 Ti 0.31, enemy spikes on our half 3, lines lost 25, our linked 0 vs 10 |
| B |  | T5Clankers_fano_B | fano | T5Clankers | t5 | D2 | r200 Ti 0.09, enemy spikes on our half 4, lines lost 14, our linked 0 vs 5; our raid hit enemy core r483 |
| B |  | T5Clankers_hallands_B | hallands | T5Clankers | t5 | D2 | r200 Ti 0.61, enemy spikes on our half 5, lines lost 30, our linked 2 vs 3 |
| B |  | T5Clankers_lofoten_B | lofoten | T5Clankers | t5 | D2 | r200 Ti 0.33, enemy spikes on our half 3, lines lost 19, our linked 0 vs 7 |
| B |  | T5Clankers_tjorn_B | tjorn | T5Clankers | t5 | D2 | r200 Ti 0.48, enemy spikes on our half 4, lines lost 17, our linked 2 vs 5 |
| B |  | T5Cookie_lofoten_B | lofoten | T5Cookie | t5 | D1 | core dead r429, first hit r335 by sentinel; Ti@200 0.19 [our core killed] |
| B |  | T5Fable_aland_A | aland | T5Fable | t5 | E | r200 Ti 1.04, enemy spikes on our half 1, lines lost 12, our linked 5 vs 5 |
| B |  | T5Fable_dovre_A | dovre | T5Fable | t5 | E | r200 Ti 0.36, enemy spikes on our half 0, lines lost 6, our linked 2 vs 3 |
| B |  | T5Fable_lofoten_A | lofoten | T5Fable | t5 | E | r200 Ti 0.27, enemy spikes on our half 2, lines lost 17, our linked 0 vs 8 |
| B |  | T5Fable_samso_A | samso | T5Fable | t5 | D2 | r200 Ti 0.45, enemy spikes on our half 2, lines lost 27, our linked 5 vs 9; our raid hit enemy core r794 |
| B |  | T5Merch_dovre_B | dovre | T5Merch | t5 | E | r200 Ti 0.35, enemy spikes on our half 2, lines lost 12, our linked 1 vs 4 |
| B |  | T5Merch_aland_B | aland | T5Merch | t5 | D1 | core dead r894, first hit r848 by sentinel; Ti@200 0.51 [our core killed] |
| B |  | T5Merch_hallands_B | hallands | T5Merch | t5 | D2 | r200 Ti 0.22, enemy spikes on our half 6, lines lost 19, our linked 0 vs 4 |
| B |  | T5TF_fano_A | fano | T5TF | t5 | D1 | core dead r96, first hit r37 by sentinel; Ti@200 - [our core killed] |
| C |  | Coreflood_aland_A | aland | Coreflood | 149 | D2 | r200 Ti 0.49, enemy spikes (born<=200) 7 killing 24 of ours, our linked 6 vs 8 |
| C |  | Coreflood_dovre_A | dovre | Coreflood | 149 | D2 | r200 Ti 0.30, enemy spikes (born<=200) 9 killing 23 of ours, our linked 0 vs 6 |
| C |  | Coreflood_hallands_A | hallands | Coreflood | 149 | D2 | r200 Ti 0.28, enemy spikes (born<=200) 9 killing 34 of ours, our linked 0 vs 2 |
| C |  | Coreflood_lofoten_A | lofoten | Coreflood | 149 | D2 | r200 Ti 0.45, enemy spikes (born<=200) 12 killing 38 of ours, our linked 0 vs 5 |
| C |  | Coreflood_samso_A | samso | Coreflood | 149 | D2 | r200 Ti 0.25, enemy spikes (born<=200) 12 killing 44 of ours, our linked 0 vs 7 |
| C |  | Fable_aland_B | aland | Fable | 149 | E | r200 Ti 0.95, enemy spikes (born<=200) 2 killing 9 of ours, our linked 3 vs 2 |
| C |  | Fable_dovre_B | dovre | Fable | 149 | D2 | r200 Ti 0.21, enemy spikes (born<=200) 7 killing 9 of ours, our linked 3 vs 8 |
| C |  | Fable_fano_B | fano | Fable | 149 | D1 | core dead r195, first core dmg r159 ['sentinel'] [our core killed] |
| C |  | Fable_lofoten_B | lofoten | Fable | 149 | D2 | r200 Ti 0.47, enemy spikes (born<=200) 3 killing 14 of ours, our linked 0 vs 6 |
| C |  | Merch_aland_B | aland | Merch | 149 | D1 | core dead r565, first core dmg r541 ['sentinel'] [our core killed] |
| C |  | Merch_dovre_B | dovre | Merch | 149 | D1 | core dead r727, first core dmg r350 ['sentinel'] [our core killed] |
| C |  | Merch_hallands_B | hallands | Merch | 149 | D2 | r200 Ti 0.21, enemy spikes (born<=200) 9 killing 28 of ours, our linked 0 vs 7 |
| C |  | Merch_lofoten_B | lofoten | Merch | 149 | D1 | core dead r499, first core dmg r444 ['sentinel'] [our core killed] |
| C |  | Merch_tjorn_B | tjorn | Merch | 149 | D2 | r200 Ti 0.24, enemy spikes (born<=200) 6 killing 22 of ours, our linked 0 vs 1 |
| C |  | TF_samso_A | samso | TF | 149 | D1 | core dead r151, first core dmg r53 ['sentinel'] [our core killed] |
| C |  | jazz_aland_B | aland | jazz | 149 | D2 | r200 Ti 0.47, enemy spikes (born<=200) 6 killing 25 of ours, our linked 0 vs 8 |
| C |  | jazz_hallands_B | hallands | jazz | 149 | D1 | core dead r599, first core dmg r568 ['sentinel'] [our core killed] |
| C |  | jazz_lofoten_B | lofoten | jazz | 149 | U | r200 Ti 1.32, enemy spikes (born<=200) 3 killing 16 of ours, our linked 8 vs 5 [contact, ratio>=0.8] |


## 쓴 명령 (모두 저장소 루트에서, 종료 코드 0)

```
python3 experiments/2026-12-10-defense-losses/classify.py > experiments/2026-12-10-defense-losses/table.md
python3 experiments/2026-12-10-defense-losses/classify.py sens | tail -6      # 느슨한 문턱
```

- 판 기록을 불러온 파일: `experiments/2026-12-04-weak/{feat_ladder,feat_top5_v139,meta_ours}.jsonl`, `experiments/2026-12-04-v149health/loss.jsonl`(읽기만).
- 실패한 명령: 재현 명령은 0. 자료 찾기 중 `grep -r`/`find /` 전체 탐색 3건이 시간 제한(120초)에 걸려 백그라운드로 넘어갔고 결과를 쓰지 않았으며, 열 이름을 보려던 한 줄이 KeyError 하나를 냈다(분류와 무관).
