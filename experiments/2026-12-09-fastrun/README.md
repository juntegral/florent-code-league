# 2026-12-09 fastrun: 로컬 대전 처리량

목표: 결과를 바꾸지 않고 로컬 대전(`fcode run`)을 빠르게 한다. 대회는 동결됐으므로 실험 처리량과 MIT Battlecode 2027 예행연습이 목적이다.
도구는 `tools/fastrun/`에 있다(`.venv` 안은 고치지 않음). 임시 출력은 scratchpad `fastrun/`(레포 밖)에 두었다. 아래에서 `S=`는 그 폴더다.
기계: 4 vCPU(`lscpu`: Intel Xeon @ 2.10GHz, 소켓당 코어 4, 코어당 스레드 1), fcode 2.6.0, Python 3.13, 봇 `bots/v16`(A쪽 "us") 대 `bots/v15`.

## 1. 요약

| 측정 (bench24: 지도 6 × seed 2 × 자리 2, v16 대 v15) | 벽시계 | games/min | turns/s | TLE 난 판 |
|---|---|---|---|---|
| `fcode run` 1개씩 (par 1) | 220.3 s | 6.54 | 55.8 | 0 |
| `fcode run` 4개 동시 (par 4, `tools/gate.py` 방식) | 57.2 s | 25.15 | 194.7 | 7 |
| fastrun 따뜻한 일꾼 4개 (par 4) | 55.9 s | 25.77 | 220.1 | 2 |
| fastrun par 4 + 코어 고정(`--pin`) | 57.6 s | 25.00 | 213.5 | 3 |
| 2회차 `fcode run` par 4 (호스트가 느려진 때) | 71.0 s | 20.27 | 159.6 | 3 |
| 2회차 fastrun par 4 (바로 뒤) | 70.9 s | 20.32 | 170.9 | 2 |
| fastrun `batch.py`, 같은 24판을 캐시로 다시 | 0.1 s | — | — | — |
| verify48 `fcode run` par 1 (48판, 21,164턴) | 423.1 s(판 벽시계 합) | 6.81 | 50.0 | 0 |
| verify48 fastrun par 1 (같은 48판) | 363.8 s | 7.92 | 58.2 | 1 |

- 판 수 기준 games/min은 거의 같다(25.15 → 25.77). 판이 TLE 때문에 서로 달라져서(아래 4절) 판 길이가 다르기 때문이다. **같은 판끼리 견주면**(최종 상태 해시가 같은 판, `$S/pair.py`) 판당 벽시계 합이 줄었다:
  - par 4 1회차: 15판 118.1 s → 102.5 s, 비 0.867(판별 비 중앙값 0.851)
  - par 4 2회차: 19판 187.5 s → 170.6 s, 비 0.910(중앙값 0.867)
  - par 1 verify48: 47판 418.6 s → 359.6 s, 비 0.859(중앙값 0.845). 코어 하나당 6.81 → 7.92 games/min.
  - 즉 **새로 두는 판은 약 9–15% 빠르다**(1.10–1.16배). 2회차 두 줄은 이 VM의 호스트가 느려진 때라 1회차와 절대값을 견주면 안 된다(같은 코드의 cli가 57.2 s → 71.0 s).
- 다시 돌리는 판은 캐시로 0초다(같은 엔진·같은 봇 코드·같은 지도·같은 seed·같은 tle).
- **판 하나의 엔진 시간(약 7 s, 그 대부분)은 이 레포에서 줄일 수 없다.** 시간은 닫힌 Rust 엔진 안(유닛마다 새 하위 인터프리터, CPU 시계 시스템 호출)과 봇 코드에 있다(2절).
- **정확성:** verify48(지도 8 × seed 3 × 자리 2, par 1)에서 `fcode run`과 따뜻한 일꾼이 48판 중 **47판의 턴별 상태 해시가 모두 같다**. 다른 1판은 일꾼 쪽에 TLE 1번(턴 52)이 난 판이고 승자·턴 수·결과 dict는 같다. 그 판을 다시 두 경로로 5번씩 두면 10번 모두 같은 해시(`5bac2841`, TLE 0)였다. 승자가 바뀐 판은 모든 비교에서 0이다.
- **가장 큰 발견:** 공식 경로 자체가 부하에 따라 결과가 달라진다. 같은 24판을 `fcode run` par 1과 par 4로 돌리면 7판이 다르고, 7판 모두 par 4에서 TLE가 난 판이다(승자는 안 바뀜, 판 길이·승리 조건이 바뀜). TLE는 스레드 CPU 시간으로 재고(`CLOCK_THREAD_CPUTIME_ID`), 4개 동시 실행에서 판당 CPU가 늘어 10 ms 근처의 턴이 넘친다. 우리 봇은 `ct.get_cpu_time_elapsed()`로 자기 행동을 바꾸므로(`bots/v16/builder.py:474`, `bots/v16/hop.py:404`) 시간이 결과에 들어간다.

## 2. 시간은 어디에 쓰이나 (프로파일)

### 2.1 프로세스 시작

```
$ time .venv/bin/python -c "import fcode.cli"        real 0m0.157s
$ time .venv/bin/fcode run bots/v16 bots/v15 maps/dev/gen_mx_16x16.map26 --seed 1 --tle 10 --json --mark 0 --replay $S/r1.replay26
real 0m7.177s  user 0m6.645s   (두 번째: real 7.347s user 6.854s; 첫 실행은 디스크 캐시가 비어 real 18.7s user 6.8s)
```
시작 비용은 판당 약 0.16 s(2–3%)다.

### 2.2 py-spy (`py-spy record --native -r 200`, 위 판 하나, 1713 표본)

엔진은 `fcode/fcode_engine.cpython-313-x86_64-linux-gnu.so`(Rust, pyo3) 하나이고 `run_game(a, b, engine_root, map, replay, seed, tle, mark)` 하나만 내보낸다(`.venv/.../fcode/commands/run.py:173`). 포함 비율(그 프레임이 스택에 있는 표본):

| 부분 | 비율 | 무엇 |
|---|---|---|
| `pyo3 PyModule::import` (엔진 안) | 32.1% | 유닛마다 만드는 하위 인터프리터의 표준 라이브러리·`fcode`·봇 모듈 가져오기 |
| `PyAnyMethods::call` (엔진→봇 `run`) | 25.7% | 봇의 턴 코드 |
| `Python::run_code` (엔진의 내장 파이썬 조각) | 17.0% | 그중 `ast.parse`+`ast.walk` 봇 소스 검사가 약 15%(`<string>:28–32`) |
| `clock_gettime` | 11.1% | 컨트롤러 API 호출마다 CPU 시계 읽기 |
| `GameRunner::run_turn` | 7.6% | 엔진 자체 규칙 |

- 하위 인터프리터 수: `strace -f -e trace=openat`로 판 하나에서 `inspect.cpython-313.pyc`, `typing`, `ast`, `random`, `fcode/__pycache__/_types`, `zipfile/__init__`가 각 **76번** 열렸다(`pickle`, `decimal`, `csv`는 1번). 즉 유닛 76개가 저마다 새 인터프리터를 만들고 `importlib.abc`(→ zipfile, urllib …), `fcode`(→ `importlib.metadata.version`)를 다시 가져온다. 엔진에 박힌 문자열(`strings fcode_engine*.so`)에 그 코드(`_BytecodeFinder`, `importlib.import_module('main')`)와 "Py_NewInterpreterFromConfig failed"가 있다.
- 같은 일을 손으로 재면(`_interpreters`, 30회 평균): 빈 인터프리터 생성+파괴 11.1 ms, `importlib.abc` 가져오기까지 40.8 ms, `fcode`까지 60.4 ms. 76 × ≈ 35–60 ms ≈ 판당 2.5–4.5 s(추론: 위 32%와 맞는 크기).
- `strace -f -c`: `clock_gettime` 540,446회(시스템 호출의 85%), `-e trace=clock_gettime`로 보면 `CLOCK_THREAD_CPUTIME_ID` 180,208회, `CLOCK_PROCESS_CPUTIME_ID` 3회. CPU 시간 시계는 vDSO로 안 가고 매번 시스템 호출이다(추론: 리눅스에서 CPUTIME 시계의 일반적 동작). TLE도 이 스레드 CPU 시간으로 잰다.
- 봇 소스 검사: 엔진은 판마다 **주 인터프리터**에서 두 봇의 모든 모듈을 `ast.parse` 하고 `ast.walk` 한다(`finally`, 맨 `except:`, 허용 밖 예외 이름 금지). 주 인터프리터의 `ast.parse`를 감싸 세면 v16–v15 판 하나에 265회, parse만 0.60 s였다(`$S/t_ast.py`, 출력 `game s 8.17 360 parse calls 265 distinct 260 parse s 0.6`).
- 리플레이 쓰기(Rust protobuf, 약 300 KB)는 프로파일에서 보이지 않을 만큼 작다. 리플레이 해독(`tools/replay/decode.py`)은 판당 0.17 s(시작 포함).

### 2.3 줄일 수 있는 것과 없는 것

| 부분 | 레포 밖에서 줄이나 | 판단 |
|---|---|---|
| CLI 시작(click, rich, fcode 가져오기) ≈ 0.16 s | 예 | 따뜻한 일꾼이 한 번만 가져옴 |
| 봇 소스 검사(parse+walk) ≈ 0.6–1.0 s | 예 | 주 인터프리터의 `ast.parse`/`ast.walk` 메모(3.2절) |
| 유닛별 하위 인터프리터 ≈ 32–37% | 아니오 | 엔진 설계. `python -S`/`-I`로 인터프리터당 45.6 → 37 ms까지 줄었지만 봇이 보는 환경(`site` 모듈, `sys.path`)이 바뀌어 쓰지 않음. `PYTHONMALLOC=malloc`은 더 느림(60.8 → 82.7 ms) |
| `clock_gettime` 시스템 호출 ≈ 11–12% | 아니오 | TLE 측정 자체. 가로채면 TLE가 바뀜 |
| 봇 턴 코드 ≈ 26–30% | 아니오(이 일의 범위 밖) | 봇을 고치면 결과가 바뀜 |
| 4개 동시 실행의 판당 CPU 증가(≈ 15%: par 1 220.3 s/12,298턴 = 17.9 ms/턴, par 4 4×57.2 s/11,145턴 = 20.5 ms/턴) | 아니오 | 코어 고정(`--pin`)으로도 안 줄었음(1절 표) |

## 3. 만든 것 (`tools/fastrun/`)

| 파일 | 하는 일 |
|---|---|
| `worker.py` | 따뜻한 일꾼. 엔진을 한 번 가져와 stdin의 JSON 작업을 차례로 둔다. 호출은 `fcode run`과 같은 `run_game(a, b, engine_root, map, replay, seed, tle, 0)`. 리플레이는 `/dev/shm`에 쓰고 상태 해시를 낸 뒤 지운다. 엔진·봇의 fd 1 출력은 stderr로 돌려 프로토콜과 섞이지 않게 함. 끝은 `os._exit(0)`(`run.py`와 같은 이유) |
| `patches.py` | 주 인터프리터의 `ast.parse`/`ast.walk` 메모(파일 이름이 `<bot>/`로 시작할 때만) |
| `statehash.py` | 리플레이의 턴별 상태 해시(모든 Update, `BotOutput.exec_time_us`만 뺌), 팀별 TLE 수, 봇 출력의 Traceback 수 |
| `common.py` | 경로, 봇 코드 해시(폴더의 모든 `.py`), 지도 해시, 엔진 id(fcode 버전 + `.so` sha256), 캐시 키, 결과 행 |
| `batch.py` | 병렬 실행기: `--us --opp --maps/--map-glob --seeds --seats --par --out RES.jsonl`. 결과 행은 `tools/gate.py`와 같은 이름(us_w, cond, turns, us_ti, op_ti, us_st, tle_us, tle_op, tb) + key, hash, wall_s, cpu_s, cached, result. `--backend cli`는 판마다 `fcode run`(gate.py와 같음). 캐시 기본 `~/.cache/florent-fastrun/results.jsonl`(`FASTRUN_CACHE`) |
| `bench.py` | 고정 목록(bench24, verify48)을 캐시 없이 돌려 벽시계·games/min·판당 시간·turns/s·TLE 판 수를 냄 |
| `verify.py` | `play`: 같은 판을 `fcode run`과 일꾼으로 두고 턴별 해시까지 비교. `compare A B`: 결과 파일 둘을 키로 비교 |

### 3.1 일꾼의 환경을 `fcode run`과 같게

엔진의 하위 인터프리터는 일꾼의 **시작 시점** `sys.path`를 물려받는다(런타임에 `sys.path.append` 한 것은 안 보임). 탐침 봇(`$S/probe/main.py`, 코어의 첫 턴에 `sys.path`, `sys.flags.no_site`, `len(sys.modules)`를 출력)으로 판 안에서 확인했다.

- 처음 짠 일꾼은 `engine_root`를 site-packages로 넘겨 판 안의 `sys.path`가 달랐다. `run.py:150`은 `Path(run.py).resolve().parent.parent` = `fcode` 패키지 폴더다. 고쳤다.
- `fcode run`의 `sys.path[0]`은 `.venv/bin`이다. 일꾼은 `python -P`(자기 폴더를 넣지 않음) + `PYTHONPATH=.venv/bin`으로 시작해 같은 자리에 같은 항목을 둔다.
- 고친 뒤 판 안의 값이 같다: `sys.path` 8개 항목이 순서까지 같고 `flags_nosite=0 nmods=149 site=True`(fcode run도 같음).

### 3.2 `ast` 메모가 결과를 바꾸지 않는 이유

엔진의 검사 조각은 주 인터프리터에서 `tree = ast.parse(source, filename=fpath)` 다음 `for node in ast.walk(tree)`로 읽기만 한다(엔진 문자열). 메모는 (소스 전문, 파일 이름, 인자)가 같을 때 같은 나무를 돌려주고 walk는 처음 돈 노드 목록을 돌려준다. 봇은 하위 인터프리터에서 자기 `ast`를 쓰므로 이 패치를 보지 않는다. 끄려면 `FASTRUN_NO_MEMO=1`. 같은 판 3번(gen_mx_10x10 seed 1)에서 켜고 끈 해시가 같았다(`3a4ec0e399398c88`, 6판 모두).

## 4. TLE와 부하 (정확성의 기준)

- `fcode run` par 1 대 par 4(bench24): `verify.py compare $S/b_cli_p1_1.jsonl $S/b_cli_p4_1.jsonl` → `{"compared": 24, "identical": 17, "different": 7, "winner_differs": 0}`. 다른 7판은 모두 par 4 쪽에 TLE가 1–2번 있다(예: dev/gen_rot_20x20 A s2: par 1은 1000턴, par 4는 TLE 1번 뒤 208턴에 끝남). TLE 없는 17판은 모두 같다.
- strace로 느려진 판(`$S/r2.replay26`)은 TLE 10번에 657턴, 정상은 420턴이었다.
- 그래서 "같은 결과"의 기준은 **같은 부하에서, TLE가 끼지 않은 판**이다. TLE가 낀 판은 공식 경로끼리도 재현되지 않으므로 빠른 경로의 결함으로 세지 않는다. 다만 TLE 수는 결과 행(tle_us, tle_op)에 남기고, 판정에 쓰는 실험은 이 행을 보고 TLE 판을 따로 볼 수 있다.
- 실무 권고(추론): 판정 대전은 par 4에서 TLE 판 비율을 함께 적는다. TLE 판이 많은 봇이면 par 3 이하를 쓴다. 서버의 부하가 어느 쪽에 가까운지는 미확인이다.

## 5. 정확성 검사 (verify48: 지도 8 × seed 3 × 자리 2 = 48판, par 1)

명령: `python3 -I tools/fastrun/verify.py play --set verify48 --par 1 --out-dir $S/verify_p1` (두 경로를 차례로, 각각 1개씩. 턴별 해시 켬)

```
cli done 48
fast done 48
DIFF {"map": "bank/b02_mx_12x8", "seat": "A", "seed": 2, "fields": ["hash"], "first_diff_turn": 52, "cli": ["A", 176, 0], "fast": ["A", 176, 1]}
{"compared": 48, "identical": 47, "different": 1, "winner_differs": 0, "only_in_cli": 0, "only_in_fast": 0}
```
(`cli`/`fast` 칸은 [승자, 턴 수, TLE 수]다.) 다른 1판을 두 경로로 5번씩 다시(`$S/rep.py`, 일꾼 하나가 5판 연속):
```
cli  [('A', 176, 0, '5bac2841')] × 5
fast [('A', 176, 0, '5bac2841')] × 5
```
verify48의 cli 해시도 `5bac2841c7c43016`이다. 즉 그 차이는 일꾼 쪽 한 번의 TLE였고, 같은 일꾼에서 5판을 연달아 두어도(전 판의 상태가 남지 않음) 같다.

턴별 해시가 같다는 것은 리플레이에 기록된 모든 변화(배치, 이동, 제거, 자원 분배, HP, 플레이어 수치, 쿨다운, 봇 출력과 TLE 표시, 표시점·선, 발사·공격·치료·건설, 지뢰, 구덩이 낙하)가 매 턴 같다는 뜻이다. 빠진 것은 `BotOutput.exec_time_us`(측정된 CPU 시간) 하나다.

### 5.1 TLE 없이 달라진 판 (par 4)

모든 쌍에서 해시가 달라진 판을 TLE 유무로 나눴다(`$S/tlecheck.py`):
```
b_cli_p1_1  b_cli_p4_1   differ 7 differ without any TLE 0 winner flips 0
b_cli_p4_1  b_cli_p4_2   differ 9 differ without any TLE 0 winner flips 0
b_cli_p4_1  b_fast_p4_1  differ 9 differ without any TLE 0 winner flips 0
b_cli_p4_2  b_fast_p4_2  differ 5 differ without any TLE 2 winner flips 0
b_cli_p1_1  b_fast_p4_1  differ 2 differ without any TLE 0 winner flips 0
verify_p1/cli verify_p1/fast differ 1 differ without any TLE 0 winner flips 0
```
TLE 없이 다른 2판(dev/gen_mx_24x14 A s1, s2)은 호스트가 느려진 2회차에서 나왔다. s1은 **`fcode run` 2회차도** par 1과 다르다(`1fce5c33` par 1·fast 1회차·pin, `d7b7d52f` cli 2회차, `02ea60df` fast 2회차, 모두 916턴, 승자 A, TLE 0). 우리 봇은 TLE 전에 스스로 멈춘다: `bots/v16/builder.py:45` `CPU_LIMIT_US = 9500`(측정한 단계 비용이 이 아래에 들어갈 때만 그 단계를 시작). 그래서 CPU가 느려지면 TLE 없이도 수가 바뀐다(추론: 이 둘의 첫 차이 턴은 이 실행에서 턴별 해시를 남기지 않아 확인하지 못함, 미확인). 이것은 공식 경로에도 있는 성질이고 fastrun이 더한 것이 아니다.

### 5.2 판정

- 빠른 경로가 결과를 바꾼 증거는 없다: 같은 부하(par 1)에서 47/48 턴별 일치, 나머지 1판은 재실행 10번 모두 일치.
- 다만 이 엔진+봇에서 "같은 결과"는 CPU 시간이 들어가는 조건부 성질이다. par 4에서는 공식 경로끼리도 24판 중 7–9판이 다르다(승자는 이 표본에서 한 번도 안 바뀜). 판정 대전에서 TLE 판·판 길이 차이는 경로 차이가 아니라 부하 차이로 읽는다.

## 6. 다시 하는 법

```
export FASTRUN_SCRATCH=<scratch>/tmp
python3 -I tools/fastrun/bench.py --backend cli  --par 4 --out <scratch>/cli.jsonl
python3 -I tools/fastrun/bench.py --backend fast --par 4 --out <scratch>/fast.jsonl
python3 -I tools/fastrun/verify.py compare <scratch>/cli.jsonl <scratch>/fast.jsonl
python3 -I tools/fastrun/verify.py play --set verify48 --par 1 --out-dir <scratch>/verify_p1   # 약 13분
python3 -I tools/fastrun/batch.py --us bots/v16 --opp bots/v15 --map-glob 'dev/*' --seeds 1-4 --par 4 --out <scratch>/res.jsonl
```

## 7. 남은 병목

1. 유닛마다 새 하위 인터프리터 + 표준 라이브러리·`fcode`·봇 가져오기(판 CPU의 약 1/3). 엔진 안이라 고칠 수 없다. fish가 "로봇마다 클래스 로딩"을 없앤 것과 같은 자리지만, 엔진 소스가 없다. MIT BC 2027에서 엔진 소스가 열려 있으면 여기가 첫 대상이다.
2. `CLOCK_THREAD_CPUTIME_ID` 시스템 호출(약 11–12%). TLE 측정이라 손대면 결과가 바뀐다.
3. 4개 동시 실행의 판당 CPU 증가(약 15%)와 그로 인한 TLE. 처리량과 재현성이 맞바뀐다.
4. 봇 자신의 턴 코드(약 26–30%).
