# v5b: 예측과 반증 조건 (게이트를 돌리기 전에 적음, `docs/reasoning-depth.md` 5-2 B1–B2)

후보 `bots/v5b`는 `bots/v5`의 사본이다. 바꾼 것은 하나뿐이다. v4a가 경제 맵에 더한 여섯 가지(`stale`, `yield`, `conv_first`, `stand`, `end_tb`, `step_off`, 그리고 펄스 설정 `keep_ti`·`start_slack`)는 대본이 맞은 맵(oresund, inari: `eco_script.py`)에서만 켠다. 다른 경제 맵에서는 v3의 경제 경로가 돈다(`eco.v4_script_only`, `bots/v5b/builder.py` `v4eco`, `core_unit.py` `control`). 가시 축 세 스위치는 v5 그대로다.

근거: 진단 `diagnosis.md`(A3·A5). v4a의 범용 경제 변경은 대본 맵 둘에서만 쟀다(`experiments/2026-11-20-v4a-local`). b172와 b313에서 v5가 v3에게 지는 증상은 `main_off`에서도 똑같이 나오고, v4a·v4b에서도 나온다. 그리고 `v4_script_only`를 켜면 사라진다(`a5_ecoparts.jsonl`).

| # | 종류(2절) | 예측 | 반증 조건 |
|---|---|---|---|
| P1 | 비회귀(결정적) | 대본 없는 경제 맵 b172, b313, b123(seed 2008, 2009, 두 자리)에서 v5b 대 v3 판의 결과 JSON이 v3 대 v3 판과 같다 | 12판 가운데 하나라도 다르면 |
| P2 | 비회귀(결정적) | oresund, inari(v3·v2 상대, 두 자리, seed 1–3)에서 v5b가 v4b와 결과 JSON이 같다. oresund는 25,080이다 | 24판 가운데 하나라도 다르면 |
| P3 | 비회귀(결정적) | 전투 맵에서 v5b는 v5와 같은 판을 둔다. `experiments/2026-11-20-v5-local`의 (b)와 같은 192판(위협 봇 다섯과 v3, 전투 맵 8, 두 자리, seed 1–2)에서 결과 JSON이 v5와 같다 | 하나라도 다르면. 단 v3는 CPU 부하에서 완전히 결정적이지 않다(`experiments/2026-11-20-v5-local/record.json` notes). 다른 판이 나오면 그 판을 혼자 다시 돌려 가린다 |
| P4 | 수치 예측(심판과 같은 짝) | 005의 confirm_new 맵 12곳(seed 2008, 2009, v3 상대, 두 자리)에서 v5b의 맵별 m이 모두 0이다. 전투 맵은 v3와 같은 판, 경제 맵은 v3 경로이고 대본 맵이 없기 때문이다 | m ≠ 0인 맵이 하나라도 있으면 |
| P5 | 상대 반응(약함) | spike_raider 상대로 v5b는 v5와 같다(전투 맵은 같은 판). 대본 없는 경제 맵에서는 v3와 같다 | 전투 맵에서 v5와 다른 판이 나오면 |

이 전제를 깨는 상대의 지금 행동(B1): 없다. 바꾼 것은 경제 맵에서 우리의 짓기 순서뿐이고 상대의 반응에 기대지 않는다. 다만 서버의 경제 맵에서는 v3 경로가 v4a 경로보다 나은지 모른다. 그것을 잰 판은 로컬 bank 맵 셋뿐이다(가설).

문턱 점검(B2): 수치 문턱이 없다. 모두 "같다"(결정적 동일성)의 예측이다.

`spike.forward`를 줄이거나 맵 크기에 맞추는 안은 고르지 않았다. 증거가 없다. confirm_new 12맵 어디에서도 forward는 한 번도 놓이지 않았다(`zero_maps_summary.txt`, home/fwd 열). 지는 맵 b172·b313은 가시 스위치가 하나도 움직이지 않는 경제 맵이다.
