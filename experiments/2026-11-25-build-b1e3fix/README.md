# B1·E3 고침 짓기의 확인 (2026-11-25)

설계와 고친 곳: `docs/build-b1e3fix-2026-11-25.md`. 서버에 올리거나 보낸 것 없음. 리플레이·진단 복사본·나무는 스크래치(`$S/up10/`, `$S/b1e3fix/`, `$S/ref`, `$S/cand`)에 있다. 판정은 이 폴더가 하지 않는다. 실패한 명령은 `EXIT n`을 찍고 이 폴더에는 0건이다(로그 `runb_*.log`, `run_*.log`, `tests.txt`, `upload_lint.txt`, `params_lint.txt`).

| 일 | 명령 | 출력 |
|---|---|---|
| 올림 꼴 폴더(HEAD) | `python3 -I $E/mkup.py $UP10` | `mkup.txt` |
| 진단 복사본(debug.log, FOLDDBG) | `python3 -I $E/mkdiag10.py $UP10` | (스크래치) |
| 서버 판 다시 두기(ring 35, fold 35, holdn 35, 바탕 짝 ringbase·foldbase) | `UP10=$UP10 python3 -I $E/runb.py {ring,fold,holdn,ringbase,foldbase} --jobs 3` | `runs_*/`, `runb_*.log` |
| 고리 켜짐·완성·갈림 | `python3 -I $E/ringfires.py`, `ringcmp.py` | `ringfires.txt/json`, `ringcmp.txt` |
| 접기 잘못 켜짐(재료의 정의) | `python3 -I $E/foldstats.py fold` | `foldstats_fold.txt/json` |
| 접기 전 갈림 | `python3 -I $E/foldcmp.py` | `foldcmp.txt` |
| 셈 오차 | `python3 -I $E/counterr.py` | `counterr.txt` |
| 끈 스위치 같음(v20 e24130f 대 이 나무 BASE20, 48짝) | `S=$S $E/run.sh idref idbase20` 뒤 `hyp-build/identity.py` | `identity.txt`, `rows_id*.jsonl` |
| 켠 팔의 CPU 격자 | `S=$S $E/run.sh idring20 idfold20 idrelay20` | `rows_id*.jsonl` |
| CPU | `UP10=$UP10 python3 -I $E/cpu.py` | `cpu.txt`, `cpu_rerun_dovre.txt` |
| 올림 점검, params 점검, 시험 | `tools/upload_lint.py`, `tools/params_lint.py`, `unittest` | `upload_lint.txt`, `params_lint.txt`, `tests.txt` |
| 올린 폴더와 e24130f의 `up9/holdn` 차이 | `diff -rq` | `base20_vs_up9holdn.txt` |

`tried/`: 걸러 싣는 하트비트 변형(커밋 9c98d28, 되돌림 b317e8e)의 결과. 접기 시작 22가 14로 바뀌어 쓰지 않았다.

핵심 수(해석은 문서): ring 35판 = 켜짐 5(dovre 5판 모두 r1, 고리 r7 완성, 늦은 켜짐 0, 안 켜진 30판은 BASE20과 저장 칸 말고 같음). fold 35판 = 접기 시작 22(옛 22), 시작 잘못 켜짐 0, 기간 잘못 켜짐 0(옛 4), 개체 갈림 전 시작 없음. 바탕 같음 = 48/48(끈 스위치), 서버 판 35/35(v20 holdn 판).
