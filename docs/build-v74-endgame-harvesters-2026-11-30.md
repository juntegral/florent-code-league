# v74 짓기: 끝판 하베스터 쏟기 `end.dump` (2026-11-30)

올리지 않음. 입구 `V74 = dict(V65, **{"end.dump": True})`, 올림 입구 `bots/v15/main_v74.py`, 세는 입구 `c_log_v74.py`, `mkup.py`의 `v74`·`v74log`.

## 결과 한 줄

**동작 변화 1개(`end.dump`, varanger 순서 교체 포함).** TF 인형 상대 varanger A·B 6판 모두 하베스터 동점 깨기로 이김(26 대 25, 26 대 24; 모은 Ti 64,430 같음). **oresund A는 여전히 동전**(아래 3절: 규칙 안에서 닿을 길을 못 찾음). inari는 늘릴 수 없음(빈 광석 0, 구덩이 너비 6). 다른 12지도 60판: V65와 승자 같음 60/60, 예외·Traceback·시간 초과 0.

## 1. 무엇을 하나 (`bots/v15/enddump.py`)

- 동점 깨기: 모은 Ti → 살아 있는 하베스터 수 → 남은 Ti(`experiments/2026-11-30-tiebreak/README.md` 1절). 쓴 Ti는 점수에서 빠지지 않으므로, 배달을 잃지 않는 한 끝의 재고는 하베스터로 바꾸는 편이 낫다.
- 일꾼이 r999까지 닿는 빈 광석(지도 정적 판 `enddump_data.BOARD` − 두 자리 경주 순서의 하베스터 칸 − 본 건물)으로 걸어가 재고가 되면 하베스터를 짓는다. 일꾼은 한 라운드에 걷기와 행동 중 하나만 한다(`docs/florent-docs.md:990`, `:1440`): 마지막 걸음 다음 라운드에 짓는다. 첫 자리는 "r999까지 지을 수 있는 수(탐욕 순회) 최대 → 첫 짓기가 이른 것" 순으로 고른다.
- 떠나는 때:
  - 경주 순서가 살아 있고(S_CTRL ≠ DROP) 제 순서가 끝난 일꾼: 바로 걷는다. 짓기는 **그 자리 순서 전체의 마지막 op 다음 라운드부터**(펄스의 값·재고를 건드리지 않음). 닿는 짓기가 없으면 원래대로(자폭 등).
  - 접촉 지도·보통 놀이: `end.contact_from`(980) 전에는 떠나지 않고, 걸음이 딱 맞을 때(r ≥ 999 − 거리 − 2)만 떠난다. r996 전 짓기는 `end.keep`(30)을 남긴다.
- 코어의 쏟기 일꾼 하나(`end.spawn`): 경주는 순서 끝 뒤, 접촉 지도는 980부터, 빈 자리에 가장 가까운 소환 칸에, 걸음+짓기가 r999 안에 끝날 때만. 새 id ^ MAGIC을 S_NEWID에 써서 그 일꾼은 태어날 때부터 쏟기 일꾼(경주 번호·보통 일꾼이 되지 않음).
- varanger 순서(`race_sched_v74.py`, `end.dump`일 때만 `race_sched.seat_for_cfg`가 고름): TF의 새 자리 B 순서(인형 `tf_varanger_A` 리플레이를 `extract_sched.py`·`make_data.py`로 뽑음; 자리 A는 점대칭). 일꾼 3 펄스 r85–995, 일꾼 4 소환 r900, 펄스 r917–970·r975, **일꾼 4는 죽지 않음**(v63의 r983 자폭 꼬리를 대신함). 모은 Ti는 두 자리 모두 64,430 그대로(`tailprobe.py`).
- 표시(debug.mark): `end-dump b r<라운드> plan n=… first=x,y t1=… d=… race=…`, `end-dump b r<라운드> harvester x,y`, `end-dump core r<라운드> spawn-plan …`, `end-dump core … spawn x,y d=…`.

## 2. 결과 (seed 1–3, `--tle 10`; `experiments/2026-11-30-v74-enddump/res_tb.jsonl`)

| 칸 | V65 | V74 | 모은 Ti | 하베스터 | 재고 |
|---|---|---|---|---|---|
| varanger A vs TF 인형 | 패·패·패(harvesters 24/25) | **승·승·승 harvesters** | 64,430 / 64,430 | **26** / 25 | 237 / 310 |
| varanger B vs TF 인형 | 승(stored) | 승·승·승 harvesters | 64,430 / 64,430 | 26 / 24 | 237 / 422 |
| oresund A vs TF 인형 | 동전 | 동전(패·패·승) | 25,330 / 25,330 | 8 / 8 | 226 / 226 |
| oresund B vs TF 인형 | 승(Ti; 인형 신뢰 불가) | 승·승·승 Ti | 25,330 / 24,980 | 8 / 7 | 226 / 42 |
| varanger 거울 v74 | 24/24 | 동전, **26/26** | 64,430 | 26 / 26 | |
| varanger v74 A vs V65 | | 승 harvesters | 64,430 | 26 / 24 | |
| oresund·inari 거울 | 8/8, 50/50 | 그대로 | | | |

- 켜짐 확인: varanger 모든 판에서 일꾼 4가 r976에 `plan n=2 first=20,7 t1=996 d=19 race=1`(자리 B `16,27`), r996·r998에 하베스터 (20,8)·(21,8)(자리 B (15,27)·(15,26)). 빈 광석은 모두 2×2 덩이라 한 자리 옆에 둘이 없고, 걷기·짓기 배타 때문에 r996–999에 둘이 최대다.
- 다른 12지도(aland andoya dovre fano gotland hallands heimaey lofoten samso senja sognefjord tjorn × {거울, RUSHT·CUTT 두 자리}, seed 1, 60판 + V65 같은 60판; `res_other.jsonl`, `cmp_other.txt`): **승자 같음 60/60**, 우리 쪽 예외·Traceback·시간 초과 0. r1000 판에서 하베스터 +1: gotland A vs CUTT 21(V65 20), senja A vs CUTT 14(13), sognefjord 거울 11(10). 가장 긴 턴 6,401 µs(andoya B vs RUSHT; V65 같은 판 3,683 µs) — 계획 BFS가 보통 턴 위에 얹힌 것으로 봄(추론), 10 ms 아래.
- 검사: `tools/upload_lint.py` 0 문제, `tools/params_lint.py` 0 위반.

## 3. 안 된 칸과 까닭

- **oresund A(동전).** 이기려면 하베스터 9 또는 재고 ≥ 227. 빈 광석(12칸)에 가장 가까운 소환 칸 (5,8)에서 6걸음(`ring.py`), 일꾼 1(펄스 r231–993)은 (2,15)에서 11걸음. 짓기를 r999에 하려면 r993에 소환해야 하는데 그때 재고 52 < 일꾼 값 55이고 같은 라운드 펄스(36)도 치러야 한다. 마지막 펄스 하나를 빼면 모은 Ti가 10 준다(`tailprobe.py`: 펄스 끝 992 → 25,320, 991 → 25,310, 시작 232 → 25,320). 일찍 소환하면 일꾼 +20%로 펄스마다 +4 Ti가 들어 r993 재고 36이 바닥난다. 컨베이어를 부숴 축척을 내리는 길(펄스 값 36 → 35면 재고 227)은 지울 수 있는 컨베이어가 펄스꾼 옆에 없어 닿지 않음(미시험). 
- **inari.** 광석 100칸을 두 자리가 50씩 다 쓰고 가운데에 너비 6의 구덩이(VOID 144칸)가 있어 걸어서 상대 쪽으로 못 간다. 하베스터 수를 올릴 길이 없음(상대 하베스터를 부수고 차지하는 안을 짓다가 구덩이를 확인하고 뺌).

## 4. 명령 (레포 뿌리에서; S = 스크래치, `S/cur` = 고치기 전 `bots/v15`의 mkup, `S/g/pup` = 인형)

```
python3 -I tools/enddump_build.py                                   # bots/v15/enddump_data.py
python3 -I experiments/2026-11-29-v61-race/extract_sched.py S/tb/rep/varanger_A_tf_s1.replay26 B S/tfb.json
python3 -I experiments/2026-11-29-v61-race/make_data.py S/tfb_data.py varanger:S/tfb.json
python3 -I experiments/2026-11-30-v74-enddump/mk_sched.py S/tfb_data.py   # bots/v15/race_sched_v74.py
python3 -I experiments/2026-11-29-v37/mkup.py S/new --src bots/v15
python3 -I experiments/2026-11-30-v74-enddump/mkjobs.py E/jobs_tb.txt E/jobs_other.txt
PAR=4 python3 -I experiments/2026-11-30-v74-enddump/rungames.py S S/tb E/jobs_tb.txt > res_tb.jsonl
PAR=4 python3 -I experiments/2026-11-30-v74-enddump/rungames.py S S/ot E/jobs_other.txt > res_other.jsonl
python3 -I experiments/2026-11-30-v74-enddump/cmp.py res_other.jsonl
python3 -I experiments/2026-11-30-v74-enddump/ana.py DECODED.json A 982 995   # 빈 광석·일꾼 거리
python3 -I experiments/2026-11-30-v74-enddump/ring.py DECODED.json A 995       # 소환 칸 거리
```

주의: `rungames.py`의 표시 수는 `decode.py`의 stdout 200건 상한에 잘려 접촉 지도에서는 `end-dump` 표시가 빠진다(그래서 2절의 접촉 지도 숫자는 하베스터 수로 셌다).
