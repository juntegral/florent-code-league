# 논증 9 서버 시험 재료 (1단계 기계 일, 판정 없음)

만든 날 2026-11-25. 근거 계획: `docs/selection-argument-9.md` §13, §13′(이 절이 이긴다), §8.1, §10.2. 아래는 세고 읽은 것뿐이고 적중·빗나감·넣음은 적지 않았다. 판단은 메인 세션이 한다. 보내기·활성은 하지 않았다. `bots/`는 건드리지 않았다. 리플레이와 로컬 판은 모두 레포 밖 스크래치(`$FLORENT_SCRATCH`의 `replays/`, `arg9mat/`)에 있다. 따로 둔 판 0(두 팀 id로 `Holdout.why` 확인), 금지 맵 여덟은 assert로 막았고 나타나지 않았다. `ops/cache/match_info*`는 출력하지 않았다(씨 `mapSeed`만 프로그램 안에서 읽음).

## 확인한 것 (보내기 전·후)

- 올린 폴더 해시(정렬한 모든 .py 이어 붙인 sha256 앞 16자)를 다시 셈: base 4594b530eda167e0, holdn e70c7c4e0b7d9ec2, ring 70784389b789afff, fold 2db942725e1442f3. `experiments/2026-11-25-arg9-send/upload.md`와 같다.
- `python3 -I experiments/2026-11-25-arg9-send/verify_versions.py`: 20경기 모두 우리 쪽 버전 = 창 버전(19/20/21/22) = 보낸 때 버전, 상대 팀 id·상대 쪽 sourceMatch id = 논증 8 같은 PIN과 같음(상대 쪽 버전은 플랫폼이 기록하지 않음, null). `VERDICT: all pass`, EXIT 0.

## 무엇을 돌렸나 (명령은 각 `*_log.txt`, 실패한 명령은 `EXIT n`; 이번 실행에서 `EXIT n` 0건. 두 판이 로컬에서 서버와 갈렸으나 다시 돌리면 같았음: 아래)

| 일 | 명령 | 결과 |
|---|---|---|
| 1 서버 리플레이 140판 받기 | `python3 -I experiments/2026-11-25-arg9-material/dl9.py` | `dl9.txt` (이미 있던 58, 새로 받음 82, 실패 0, 따로 둔 판 0) |
| 1 판마다 따뜻한 다시 두기 | `python3 -I experiments/2026-11-25-arg9-material/run9.py --jobs 4` | `runs/<판>.json`, `run9_log.txt` |
| 같지 않은 판의 DL 줄 처리 | `python3 -I experiments/2026-11-25-arg9-material/fixdl.py` | `fixdl_log.txt` |
| 같지 않은 두 판 다시 돌리기 | 인라인 (파일 `rerun_diverged.txt` 첫 줄에 설명) | `rerun_diverged.txt` |
| 2·6 같은 칸 짝(상대 r_opp ≥ r_div) | `python3 -I experiments/2026-11-25-arg9-material/pairs9.py` | `pairs9.md`, `pairs9.json`, `pairs9_log.txt` |
| 3·5 반사실 바탕(기록 인형 → react from r_div−1) | `python3 -I experiments/2026-11-25-arg9-material/cf9.py --jobs 4` | `cf/<판>.json`, `cf9_log.txt` |
| 반사실 store 갈림 슬롯 | `python3 -I experiments/2026-11-25-arg9-material/storediff9.py` | `storediff9.json`, `storediff9_log.txt` |
| 4 H1 곁·첫 컨베이어 곁 가시(세기 2 정의 그대로) | `python3 -I experiments/2026-11-25-arg9-material/h1_9.py` | `h1_9.json`, `h1_9_log.txt` |
| 3·4·5 판마다 측정 | `python3 -I experiments/2026-11-25-arg9-material/measure9.py --jobs 4` | `meas/<판>.json`, `measure9_log.txt` |
| 표 | `python3 -I experiments/2026-11-25-arg9-material/summarize9.py > summary.md` | `summary.md` (전체 표) |

방법은 논증 8 재료(`experiments/2026-11-25-arg8-material/`, `experiments/2026-11-25-arg8-cf/`)와 같다. 바뀐 것: 폴더는 올린 `up9/<창>`, 바탕은 `up9/base`(v19), 측정은 서버 리플레이(참값), DL 줄은 로컬 재현의 `params.py`(올린 폴더 것)로 읽음, 진단 복사본(`<창>_log`: main.py에 `debug.log`만 켬, fold 복사본은 `dec_strike.fold_step`에 FOLDDBG stderr 한 줄을 더함; 스크래치 `arg9mat/up/`)의 V3LOG·FOLDDBG를 읽음. 진단 복사본의 로컬 재현도 105판 모두 서버 판과 같다(`run9_log.txt` logdiv).

## 요약 (표는 `summary.md`, 짝은 `pairs9.md`)

1. **같음.** 올린 폴더 그대로 140판: 서버 판과 같음 138, 처음 돌릴 때 같지 않음 2(base Pantheon tjorn r141, ring Cookie SE tjorn r830; 둘 다 한 빌더의 칸 하나 차이). 같은 명령으로 두 번씩 다시 돌리면 둘 다 null(`rerun_diverged.txt`). 처음 돌린 때는 다른 작업(최대 4개 병렬 + 짝 계산)이 같이 돌고 있었다(서버 CPU 예산·시간에 걸린 분기 후보, 원인은 확인하지 않음). 그래서 ring Cookie tjorn의 DL 줄은 진단 복사본의 같은 판(서버와 같음)에서 읽었고(`fixdl_log.txt`), base Pantheon tjorn은 base라 DL을 쓰지 않는다. 판 결과(승자) 다른 판 0.
2. **새 바탕 대 논증 8 v15 바탕.** 같은 칸(35) 모두 자리 B(새 바탕 판은 35판 모두 자리 B): 대 base1 같은 자리 35, 대 base5 같은 자리 28(7칸 자리 다름). 우리 r_div 없음 7/5, 있음 28/23. 씨가 같은 짝 0(모든 짝에서 씨가 다름, 논증 8과 같은 사정). 먼저 갈린 쪽(대 base1): 상대 24, 우리 5, 끝까지 같음 6. 위약(v15 base5 대 base1): 같은 자리 28, 우리 r_div 없음 6, 우리 먼저 7, 상대 먼저 15. 칸별 표는 `pairs9.md` 앞부분.
3. **C1n(v20).** 켜진 판 2/35(잡기 줄 3, Cookie SE senja r120에서 같은 H를 두 유닛이 같은 라운드에 잡음; Pantheon tjorn r44). 참값 장면 에피소드 4(판 3), 참값+앎 3, 켜짐 빠짐 1(Cookie SE hallands r187, 앎 빌더는 그 3라운드 걷고 있었음; 공격조·비상 여부는 리플레이로 볼 수 없음). 잡기 3의 잘못 켜짐(참값, 두 스냅숏) 0, 앎 갈래 0, 기간 0. 처음 잡기 반사실 2판: r_div = r_fire(둘 다 같은 라운드, 유닛 걸음 하나만 다름), 두 판 다 §13′ 5 적중 조건의 사실이 선다(팔 H 삶, 바탕 H 죽음, 줄 이어짐, 가시 s+9까지 삶). 서로 다른 상대 2(Cookie SE, Pantheon). 분류는 판단이므로 `summary.md`의 사실 열을 본다. 장면이 서지 않은 에피소드 108의 이유 분포는 `summary.md`.
4. **B1(v21).** dovre 5판 모두 r1에 고리를 계획하고 4칸 모두 r7에 완성(≤ r20). 고리 칸이 모두 선 채 H 곁에 적 가시가 선 판 0, 고리 미완성 중 H 곁 가시 0. 적이 옴(빌더 체비쇼프 2 또는 가시 3 안): 5판 모두(r41 EMPEROR, r44 Pantheon, r48 Erebus, r67 Torsko, r104 Cookie). 같은 자리(B) 바탕 판이 있는 dovre는 3판(EMPEROR, Erebus, Torsko): 바탕 H 잃음 r70, r54, r100, 팔 H는 +9에 살아 있음 3/3(팔이 그 H를 끝까지 잃지 않은 판 EMPEROR, Torsko; Erebus는 r154에 잃음). 자리 A인 dovre 2판(Cookie, Pantheon)은 바탕이 자리 B뿐이라 이 비교를 잴 수 없음. 줄1곁 이동(첫 컨베이어 곁, H1 곁 아님, ≤ r150): 바탕 창 2/34, ring 창 2/33(dovre만 0/5, 바탕 창 dovre 0/5); 기준 4/130. dovre 밖 켜짐 2(Cookie SE heimaey r500, Pantheon tjorn r361; 둘 다 자리 A, 같은 광석의 plan 줄은 그 전(r426, r353)에 있고 고리는 광석을 본 뒤에 결정됨: `ring_later` 경로로 읽힘(추론), 고리 칸은 켜진 뒤 60라운드 안에 지은 장벽이 없어 비어 있음). 기대는 0이었다.
5. **E3(v22).** 접은 판 16/35(상대 다섯 모두), 접기 시작 22(끝 12). 시작 잘못 켜짐(참값 내 ≥ 적, 스냅숏 r) 0 (r−1에서도 0). 기간 잘못 켜짐(접힌 채 내가 4라운드 넘게 앞섬) 4판: 접기 4건(첫 접기 3, Pantheon fano의 둘째 접기 1), 앞선 구간 5–7라운드, 원인은 봇의 설치 셈이 참값보다 2–4라운드 늦게 같아짐 + FLOW_WINDOW 4 (R_DONE 지연에 따른 동률 갈래 4/4). 다른 두 갈래(다시 지은 하베스터에 R_DONE 없음, 죽은 적 하베스터가 셈에 남음)는 시작·기간 모두 0건; 시작 때 봇 내 < 참값 내인 접기 2건: Pantheon fano r16(R_DONE 지연 갈래), EMPEROR heimaey r175(셋 어느 갈래에도 안 들어감, 'other'). 첫 접기 반사실 16판: r_div < r_fire 14판(코어 store 슬롯 12·13만 다름, 행동 같음; 팔의 하트비트가 적 Ti 수를 싣는 것으로 읽힘, 추론), 바탕이 접힌 창 안에 출발한 판 1(Torsko tjorn r56, 팔은 r80 출발, 바탕 판은 PLACE r120, FIRE r129, 적 코어 파괴로 이김: 공격 실패 후보 아님), 나머지는 창 안 출발 없음. 팔이 창에서 티타늄 하베스터를 바탕보다 더 지은 판 3.
6. **상대의 답(같은 자리 경기 사이 짝, r_opp ≥ r_div, 새 바탕 v19 대 팔).** holdn 1(EMPEROR), ring 6(상대 3: EMPEROR, Erebus, Torsko), fold 3(상대 2: Erebus, Torsko). 같은 자리 칸은 holdn 28, ring 21, fold 21(나머지는 팔 쪽 자리 A여서 바탕 B와 자리 다름). 대부분의 칸에서 상대가 r3–r60에 먼저 갈린다(씨가 짝마다 다르고 상대 자체가 비결정): 표는 `pairs9.md` 6절.

## 잴 수 없었던 것·한계

- 바탕 창 35판이 모두 자리 B라, 팔 쪽이 자리 A인 판(holdn 7, ring 14, fold 14)은 같은 자리 경기 사이 짝이 없다(B1 H 잃음+9, 답 짝).
- C1n 앎 조건 가운데 "빌더가 공격조·비상이 아님"은 리플레이로 알 수 없다(참값+앎 열은 이 조건을 뺀 것). 켜짐 빠짐 1건은 그 조건 때문일 수 있다(미확인).
- E3의 "공격 실패" 판별은 내가 기계 식으로 둔 것이다(`strike_lost_candidate` = FIRE에 못 닿았거나 출발 뒤 적 코어 hp가 500 미만으로 안 내려감). 상위 표의 사실 열(출발, PLACE, FIRE, 복귀, 적 코어 hp 최소, 승자)을 같이 본다. 사전 등록에는 정의가 없다.
- 반사실 바탕의 r_div가 r_fire보다 앞선 판(fold 14/16)은 §13′ 1에 따라 효과 판정에서 빼는 판이다. 바탕이 판 끝까지 같은 판은 0.
- 로컬 판은 서버 CPU 예산(5000 µs)과 다르다. 두 판이 처음 같지 않았던 것이 그 분기 후보다(원인 미확인).
- 장벽 그림(frames)은 만들지 않았다(요청 밖).
