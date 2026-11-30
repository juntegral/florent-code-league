# v67 던지기 지도(andoya, sognefjord): 서버 패배 해독, 상위 팀 모방 대리 봇, 착지칸 지뢰 + 던지기 습격

짓기 기록은 `docs/build-v67-throwmaps-2026-11-30.md`. 여기는 명령, 스크립트, 결과 파일.

## 파일

| 파일 | 내용 |
|---|---|
| `decode_throws.py` | 서버 리플레이 해독(`tools/replay/decode.py`, 따로 둔 판은 `tools/replay/holdout.py`로 거름; 이번 두 지도에 걸린 판 0). `ours` = 우리 v43–v49 판(`ops/scoreboard_rows.jsonl`의 줄, 46판), `top` = 상위 7팀끼리 판(`experiments/2026-11-29-map-plans/games_index.jsonl`, 50판) → `server_ours.jsonl`, `server_top.jsonl` |
| `timeline.py` | 한 판의 라운드 구간별 흐름(재고·수집 Ti, 하베스터·컨베이어·빌더·발사대 수, 우리 쪽에 선 적 빌더 칸, 지은 것·잃은 것) |
| `thx_main.py`, `mkthx.py` | 대리 봇 THX(시험 상대, 올리지 않음). 바탕은 HEAD의 V65(`mkup.py OUT HEAD`의 `v65`). `clk` = Clankers식(같은 칸에 계속 던짐), `rot` = TF·Pantheon·Fable·Merch식(r0에 첫 습격꾼, 코어 앞 여러 칸을 돌아가며) |
| `mkvar.py` | 시험 팔: 바탕 폴더의 `mapcfg.py` 끝에 팔의 andoya·sognefjord 덮어쓰기를 붙임 |
| `run.py`, `summarize.py` | 대전(`--tle 10`, 리플레이는 스크래치)과 요약 |
| `jobs_*.txt`, `res_*.jsonl` | 일감과 결과(아래 표) |

## 명령

```
S=<scratch>
python3 -I experiments/2026-11-30-v67-throw/decode_throws.py ours ; python3 -I .../decode_throws.py top
python3 -I experiments/2026-11-29-v37/mkup.py $S/up HEAD                 # v65 (기준), rusht, cutt
python3 -I experiments/2026-11-30-v67-throw/mkthx.py $S/up $S/up/v65      # thx{clk,rot}_{andoya,sognefjord}{A,B}
python3 -I experiments/2026-11-29-v37/mkup.py $S/upn --src bots/v15       # 새 코드
python3 -I experiments/2026-11-30-v67-throw/mkvar.py $S/up $S/upn/v65 cur l1 l2 l4 r1 ...
python3 -I experiments/2026-11-30-v67-throw/run.py $S/up $S/rep experiments/2026-11-30-v67-throw/jobs_b.txt 10 > res_b.jsonl
python3 -I experiments/2026-11-30-v67-throw/summarize.py res_b.jsonl
```

`cur`는 `mkvar.py`가 아무것도 붙이지 않은 새 코드 = 지금의 MAPCFG(andoya ferry + 오프닝 r14 + adopt, sognefjord ferry). `r1`이 남긴 판(지금 `bots/v15/mapcfg.py`와 같음, 셈: MAPCFG 사전 비교 같음).

## 팔과 결과 (두 지도, 두 자리, 씨앗 1–2)

| 팔 | andoya | sognefjord | 대 thx 16판 | 대 RUSHT·CUTT·V65 24판 | 파일 |
|---|---|---|---|---|---|
| cur (지금) | ferry + 오프닝 | ferry | **0/16** | 18/24 | res_a, res_c |
| l1 | + 착지칸 지뢰 | + 착지칸 지뢰 | 0/16 | — | res_a |
| l2 | 오프닝 뺌 + 지뢰 | + 지뢰 | 2/16 | — | res_b |
| l4 | 지뢰만(ferry 뺌) | 지뢰만 | 0/16 | — | res_b |
| **r1 (남김)** | ferry + 지뢰 + 던지기 습격 | ferry + 지뢰 + 습격 | **14/16** | **24/24** | res_b, res_c, res_g |
| r2 | 지뢰 + 습격(ferry 뺌) | 지뢰 + 습격 | 11/16 | — | res_b |
| r1c | r1 + 습격꾼 가시 3개 뒤 자폭, 60라운드 놂 자폭 | | 12/16 | 24/24 | res_d |
| fin | r1 + sognefjord `land.n` 3 | | 13/16(sognefjord rot 1/4) | 24/24 | res_e |
| r1 + 60라운드 놂 자폭 | | | 14/16 | 22/24(sognefjord B 대 V65 0/2) | res_f |

- 기준 V65 대 thx: 16판 모두 짐(`res_base.jsonl`, 고친 뒤 `res_a.jsonl` cur 같음). 컨베이어 r200까지 9–41개 잃음 = 서버(상위 팀 상대 중앙 7–33)를 재현.
- r1의 두 패: sognefjord B 대 thxclk(두 씨앗). 
- 다른 지도(fano, senja, gotland, oresund, hallands, 씨앗 1, A자리 대 V65): r1과 cur의 결과가 같은 수(`res_f.jsonl`).
- 안전: 이 폴더의 판 모두 예외 0(stdout 오류 0, Traceback 0). 시간 초과 1턴(`res_e`, sognefjord s1 fin 대 v65, A의 r3 빌더 r168 19.6 ms) → 같은 판 두 번 다시 돌림: 시간 초과 0, 가장 긴 턴 1.2/1.8 ms(기계 잡음, 10판 병렬). 남긴 r1의 판 res_b·res_c·res_g: 시간 초과 0, 가장 긴 턴 3.6 ms.
