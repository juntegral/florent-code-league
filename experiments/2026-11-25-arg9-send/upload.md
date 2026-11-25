# 논증 9 보내기 기록 (2026-11-25, 보내기 전 준비)

보낸 것 없음. 이 문서는 준비만 적는다(`fcode submit`, 활성 바꿈, `ops/challenge.py`는 돌리지 않음).

## 올릴 폴더 (논증 9 §13, §13′ 1·2·8)
스크래치 `/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/up9/`에 git HEAD `e24130f4776932e1bc01723911b4d35c953d8f9d`의 `bots/v15`를 복사했다.
뺀 것: `diag_placebo.py`, `c_diag_*`, `ref_*`, `c_log*`, `c_report*`, `main_*`(고른 main 빼고), `__pycache__`. main.py는 아래 파일의 복사. 논증 8과 해시 방법이 같다(정렬한 모든 .py 내용을 이어 붙인 sha256 앞 16자). 논증 8 폴더는 `c_log*`·`c_report*`를 남겼지만 이번엔 뺐다(어느 파일도 import하지 않음: `grep`으로 확인).

| 창 | main.py | 파일 수 | 해시 | upload_lint |
|---|---|---|---|---|
| base | `bots/v15/main_ship3d_mark.py` | 27 | 4594b530eda167e0 | 0건 |
| holdn (C1n) | `bots/v15/main_ship3d_holdn.py` | 27 | e70c7c4e0b7d9ec2 | 0건 |
| ring (B1) | `bots/v15/main_ship3d_ring.py` | 27 | 70784389b789afff | 0건 |
| fold (E3) | `bots/v15/main_ship3d_fold.py` | 27 | 2db942725e1442f3 | 0건 |

`python3 -I tools/upload_lint.py <폴더>`가 네 폴더 모두 `0 problem(s)`, EXIT 0.

## 바탕 재현 (§13′ 1)
`experiments/2026-11-25-arg9-baserepro/repro.py`: 논증 8의 v15 서버 판 70개(base1 35 + base5 35)를 기록 인형으로, 새 base 폴더(올리는 그대로, `--tle 10`)를 같은 자리·mapSeed로 두고 `branch.py fidelity`. 결과는 `repro.txt`.
- **69/70 null.** 같지 않은 판: 8b59d180 game 4 (EMPEROR Tung, dovre, 자리 B) 680라운드, builder_bot 한 기의 위치만 다름(서버 (21,24), 로컬 (21,23)). 서버 CPU 예산에 걸린 분기 후보(§13′ 1)이며 원인은 미확인. 반사실에서 뺀다(r_div=680).

## 보내는 계획 (send.sh, 돌리지 않음)
- 창 순서 base, holdn, ring, fold. 창마다 `fcode submit`(버전은 출력 "Submitted! Version N"에서 읽음, `versions.txt`에 적힘), 곧바로 `fcode submission activate 12`, 상대 다섯(논증 8과 같은 팀·PIN)마다 창 버전 활성 → `ops/challenge.py dissect ... --maps senja,oresund,fano,dovre,hallands,tjorn,heimaey --expect docs/selection-argument-9.md` → 12 활성. "0 free slots"면 90초마다 다시. 거절·오류 줄은 `refusals.log`에 덧붙임. 끝에 12 활성과 `ops/selfcheck.py`.
- 티켓 4창 × 5 = 20장(판 140).
- 받은 뒤 `verify_versions.py`: 우리 쪽 버전 = 창 버전 = our_version_at_send. 상대 쪽: 플랫폼이 고정한 상대에는 버전이 기록되지 않는다(논증 8의 모든 판에서 teamXVersion이 null). 그래서 상대 같음은 상대 팀 id와 상대 쪽 sourceMatch id가 PIN과 같음을 논증 8의 같은 PIN의 모든 판과 견주어 센다(상대 쪽 버전이 기록돼 있으면 같아야 함).
