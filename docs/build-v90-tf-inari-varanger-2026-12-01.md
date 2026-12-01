# v90 짓기: 새 TF 상대 inari·varanger (2026-12-01)

올리지 않음. 바뀐 것은 경주 순서 데이터 하나(`bots/v15/race_sched_v90.py`, `race_sched.py`가 마지막에 읽음)와 `MAPCFG["varanger"]`의 `race.die_now` 한 줄이다. 두 지도에만 걸린다. `mkup.py --src bots/v15`의 v75 폴더 hash `308c4f5be8e284c8`.

## 결과 한 줄

**동작 변화 2개(inari·varanger 두 자리에서 TF의 12-01 순서, varanger `race.die_now`). 새 TF 상대 두 지도는 "확정 패 → 동전"이다. 확정 승(진짜 차이)은 찾지 못했다.** 서버에서 TF가 우리 쪽과 닿지 않으므로(두 지도 모두 걸어서 건널 길 없음, 아래 3절) 판은 각자의 숫자로만 갈리고, 우리 숫자는 이제 서버 TF 숫자와 세 기준 모두 같다.

## 1. 서버 판 해독 (v63–v69, TF, inari·varanger)

`ops/cache/match_info`는 프로그램 안에서만 읽었다(지도·자리·판·승패 열만 꺼냄, 출력 없음). 리플레이는 이미 받아 둔 54판(`$FLORENT_SCRATCH/replays`)을 `tools/replay/decode.py --entities`로 풀었다. 지도별로 모든 판의 끝 숫자가 **라운드 단위로 같았다**(결정적 경주).

| 지도 | 판 수 (v63+) | 결과 | 끝 판정 | 우리 (모은 Ti / 산 하베스터 / 재고) | TF |
|---|---|---|---|---|---|
| inari | 21 | 1승 20패 | v63 g1(02:35Z)만 `coinflip` 승, v64(02:50Z)부터 `titanium_collected` 패 | 75,280 / 50 / 73,205 | **75,310** / 50 / 73,236 |
| varanger | 17 | 0승 17패 | 모두 `harvesters` 패 | 64,440 / 25 / 373 | 64,440 / **27** / 231 |
| (oresund) | 16 | 8승 8패 | 모두 `coinflip` | 25,340 = 25,340 | v83이 노린 대로 동전 |

- 판정 순서(엔진 `fcode/commands/run.py` 이름표, `enddump.py` 머리글): 모은 Ti → 산 하베스터(광석 종류·연결 무관) → 재고 Ti → 동전.
- **TF는 또 바꿨다(12-01 02:35Z–02:50Z 사이).** 우리 v83 순서는 쓴 대로 돌았다(우리 숫자가 v83 로컬 값과 같음).
  - inari: `extract_sched.py`로 새 순서를 뽑아 11-30 순서와 견주면 일꾼 0–3의 수가 1–2라운드씩 당겨짐(예: 일꾼 0 컨베이어 (5,19) r29→r22, 하베스터 (5,20) r31→r30; 일꾼 1 (7,3) r53→r52; 일꾼 3 (8,2) r60→r58). 모은 Ti가 +30.
  - varanger: 일꾼 4가 r904에 나서(전 r908) 펄스 (8,1) r921–975 뒤 r976–995에 (20,8)까지 걸어가 **Voltium 2×2 덩이**에 하베스터 셋(r996 (21,8), r997 (20,9), r999 (20,8); 자리 B는 점대칭). 우리 v83(11-30 순서)은 (12,16) 하나라 25 대 27.
- 자리 차이 아님(두 자리 숫자 같음), 동점 규칙 문제 아님(규칙대로 갈림).

## 2. 고침과 숫자 (빈 봇 상대 로컬, `eval90.py`; 경주는 상대와 닿지 않으므로 이것이 서버 숫자를 그대로 낸다)

- 새 TF 순서를 그대로 재생하면 서버 TF 숫자가 나온다: inari 75,310 / 50 / 73,236(두 자리), varanger 64,440 / 27 / **226**(서버 231).
- varanger의 5 차이는 TF가 일꾼을 마지막 수의 그 턴에 없애기 때문(r71: TF 일꾼 3개, 우리 4개, 재고 1 차; 일꾼 하나가 값 +20%). `race.die_now`(v77, inari·oresund에 이미 켬)를 varanger에도 켜면 **231 = TF**.

| 지도·자리 | 전 (v69 = v83 순서) | 후 (v90) | 서버 TF | 판정 전 → 후 |
|---|---|---|---|---|
| inari A | 75,280 / 50 / 73,205 | 75,310 / 50 / 73,236 | 75,310 / 50 / 73,236 | 모은 Ti 패 → 동전 |
| inari B | 75,280 / 50 / 73,205 | 75,310 / 50 / 73,236 | 75,310 / 50 / 73,236 | 모은 Ti 패 → 동전 |
| varanger A | 64,440 / 25 / 373 | 64,440 / 27 / 231 | 64,440 / 27 / 231 | 하베스터 패 → 동전 |
| varanger B | 64,440 / 25 / 373 | 64,440 / 27 / 231 | 64,440 / 27 / 231 | 하베스터 패 → 동전 |

스위치 표시: 경주 순서의 기존 표시 `race <map> core r<round> src=v90 TF12-01 ...`가 리플레이에 남는다(src에 v90).

## 3. 넘으려던 시도 — 실패 또는 미완

- **경주 밖 수단(습격·가시)은 불가.** 두 지도 모두 우리 코어에서 상대 코어로 걷는 길이 없다(BFS, `enddump_data.BOARD`: varanger 닿는 칸 496, inari 456, 상대 쪽 0). inari 구덩이는 너비 6(빈 칸 x19–24)이라 발사대 던지기(r² 26, 최대 5칸)로도 못 건넌다. varanger 대각 벽도 같음(추론: 9칸 두께).
- **varanger 넷째 Voltium 하베스터 (21,9)**: 동·남이 벽이라 (21,8)·(20,9)에서만 지을 수 있고, 그러려면 일꾼 4가 3라운드 일찍 와야 한다. `var_varanger.py four<k>`(펄스 (8,1)을 k라운드 일찍 끝냄): k=3 → 64,410 / **28** / 333, k=4..8 → 모은 Ti −10씩. 펄스 한 번이 모은 Ti +10이라 첫 기준에서 진다. 버림.
- 펄스 끝 ±(일꾼 3): −1 → 64,430, +1 → 64,440 / 27 / 156(r996 펄스는 코어에 못 닿음). 일꾼 3 죽음 당기기: 같음. 늦은 수 오르기(`opt90.py --only pulse,death,spawn,drop`, 151변이): 64,440 / 27 / 226을 넘는 것 0.
- 남은 재고 231로 일꾼을 더 내어 다른 Voltium(V2 덩이 (8–9,20–21), (12,16), (16,12))에 짓는 길: 일꾼 값 ≈111 + 살아 있는 동안 짓기마다 +4라 r976 재고 117(펄스가 맞춰 다 씀)에서 펄스가 굶는다(셈, 시험 안 함 — 미확인).
- **inari 모은 Ti 오르기**(`opt90.py`, 1,832변이, 목적 (모은 Ti, 하베스터, 재고)): 시간 안에 첫 회차를 끝내지 못해 멈춤(부모 프로세스의 리플레이 해독이 GIL에 묶여 느림). 결과 없음 — 미확인. inari는 r101부터 코어 입구 8칸 상한 80/라운드라 차이는 r0–100 열기에서만 난다.

## 4. 시험 (짝 시드, 같은 시드로 전 `up0/v75`와 후 `up2/v75`)

- 거울(V75 전판)·RUSHT·CUTT, inari·varanger 두 자리 시드 1–6(144판) + fano·senja·dovre 대 RUSHT 두 자리 시드 1–2(24판) = 168판(`safety90.py`, `summ90.py`):
  - W→L **0**. L→W 12(거울 동전이 확정 승으로: inari A 1, B 5; varanger A 4, B 2).
  - 다른 지도 12칸: 승자·라운드·숫자 모두 같음.
  - 예외·Traceback·시간 초과 0.
- 인형 관문(`experiments/2026-11-30-gauntlet/run.py`, 시드 1–6):
  - v83 인형(옛 TF `tfo`, 11-30 TF `tf`, Clankers, Coreflood; 두 지도 두 자리) 96판: 전 90/96(진 6판은 `tf_varanger` 동전) → **후 96/96**. Clankers(+9,5k–14k)·Coreflood(+290–430) 전승 그대로.
  - 새 TF 인형 `tfn`(`mkpup90.py`, v65 서버 판 4개에서) 24판: 전 12/24 → 후 24/24. **다만 이 인형은 충실하지 않다**(inari 75,300·varanger 64,190으로 서버보다 낮음). 새 TF에 대한 판정은 위 2절의 정확한 숫자(동전)로 한다.
- `tools/upload_lint.py` 0건, `tools/params_lint.py` 종료 0.

## 5. 올려도 되나

- 안전하다(새 패 0, 다른 지도 같음, 오류 0, 검사 깨끗).
- 이득: 새 TF 상대 inari·varanger는 확정 패 → 동전(기대값 판당 +0.5). 옛 TF·거울에는 확정 승. **새 TF에게 이긴다고 보면 안 된다.**
- TF가 다시 한 수를 당기면 다시 진다. TF는 11-30과 12-01에 같은 꼴로 두 번 바꿨다.

## 다시 돌리기

```
S=<스크래치>; E=experiments/2026-12-01-v90-tf-inari-varanger; R=<리플레이 폴더>; X=experiments/2026-11-29-v61-race
python3 -I $E/mkpup90.py $R
python3 -I $X/extract_sched.py $R/<a6cfad9f..>_game_4.replay26 B $S/ex/inari_A_tfn.json   # 4판: inari A/B, varanger A/B (TF 쪽)
python3 -I $X/make_data.py $S/ex/inari_A_tfn_data.py inari:$S/ex/inari_A_tfn.json
python3 -I $E/mk90.py $S/ex/{inari,varanger}_{A,B}_tfn_data.py
python3 -I experiments/2026-11-29-v37/mkup.py $S/up2 --src bots/v15
DIE=1 PAR=2 python3 -I $E/var_varanger.py $S/up2/v75 $S/ev $S/ex/varanger_B_tfn_data.py $S/ex/varanger_A_tfn_data.py - - tf four3 p3-1
python3 -I $E/safety90.py $S/safe.jsonl $S/rep $S/up0/v75 $S/up0 $S/up0/v75 $S/up2/v75 --par 3
python3 -I $E/summ90.py $S/safe.jsonl up0/v75 up2/v75
python3 -I experiments/2026-11-30-gauntlet/run.py $S/up2 v75 $S/g --base v75 --maps inari varanger --seeds 1 2 3 4 5 6 --pupdir experiments/2026-12-01-v83-tf-races/puppets
```
