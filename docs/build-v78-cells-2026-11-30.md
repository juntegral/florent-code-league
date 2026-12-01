# v78 짓기: 인형 관문이 아직 지는 충실한 칸 넷 (2026-11-30)

올리지 않음. 활성 입구 그대로(`main_v75.py`, V75 + MAPCFG). 실험 폴더 `experiments/2026-11-30-v78-cells/`. 최종 폴더 `mkup.py --src bots/v15`의 v75 hash `8517982db0ee2af8`(47 파일).

## 결과 한 줄

**동작 변화 2개: (1) aland 자리 A 정석 = Clankers 자리 B 순서의 점대칭 r0–14(v62 정석 대신), (2) hallands 자리 B 정석 = 새 TF 자리 A 순서의 점대칭 r0–14(자리 B만 상한 14).** 칸 넷 가운데 둘(clankers_aland_A, tf_hallands_B)을 두 씨앗 모두 뒤집었다. tf_senja_A·tf_senja_B는 인형을 이기는 판(TF 순서 복사)을 찾았지만 V75 거울·RUSHT·CUTT에 더 져서 넣지 않았다(아래 3절).

| 칸 | V75(전) 씨앗 1 / 2 | v78(후) 씨앗 1 / 2 | 넣었나 |
|---|---|---|---|
| clankers_aland_A (옛 인형, v49 판) | L 2,680 / 13,960 Ti · L 같음 | **W r440 코어 파괴 · W r270** | 넣음 |
| clankers_aland_A (새 인형, v50 d05ab0bc_g3) | L 4,570 / 7,070 · L 같음 | **W r235 · W r235** | 넣음 |
| tf_hallands_B (새 TF 인형) | L r506 코어 잃음 · L r506 | **W r292 TF 코어 파괴 · W r292** | 넣음 |
| tf_senja_A (옛 인형) | L 13,760 / 17,710 · L 같음 | 그대로(후보 G1·I3: W 18,680–18,890 / 17,710) | 안 넣음 |
| tf_senja_B (옛 인형) | L 8,860 / 20,120 · L 11,330 / 20,100 | 그대로(후보 G1·I3: W 15,490 / 13,910 · W 15,190 / 13,930) | 안 넣음 |

예외·시간 초과: 이 짓기의 모든 판(로컬 rungames 약 180판, 인형 약 120판) Traceback 0, V3 errors 0, over10 0, tled 0, 인형 오류 0. `tools/upload_lint.py` 0 문제, `tools/params_lint.py` 위반 0.

## 1. 해독 (칸마다 어디서 지나)

- **새 인형 넷**(`mkpup78.py`, 관문 `mkpup.script` 그대로; holdout 거름, `match_info`는 시각만 내부에서 씀): 11-29 22:58 UTC 뒤의 가장 새 판 — tf_senja_A v54 737f5fa6_g2(서버 L r450 코어), tf_senja_B v50 44005578_g3(서버 **W** r321), clankers_aland_A v50 d05ab0bc_g3(L 4,200 / 17,200), clankers_aland_B v54 7f514c55_g3. V75는 넷 다 짐(`res_pup_v75.jsonl`).
- **senja**(y 거울 대칭, `showmap.py` ymir 0): 진 까닭은 경제다. 자리 A V75 대 옛 인형: 하베스터 (15,5) r10, (23,7) r15, (14,5) r20, (22,8) r25 뒤 **r25–r274 동안 0개 더**(빌더가 defense.rush 센티넬 짓기에 묶임, 빌더 8개뿐; TF 39개). TF 자리 A 순서(ce248a17_g1, 20,130 Ti)는 11 하베스터를 r94까지 8개, r246까지 11개. TF는 y12/13 틈을 가시·방벽으로 r12–17에 막고 발사대 (21,11)/(21,14)로 빌더를 던진다: **던져진 빌더는 늘 (18,10)(자리 A 쪽) / (18,15)(자리 B 쪽)에 떨어진다**(`entries.py`: 18 / 10번 중 전부·대부분, 첫 r17·r20). 착지 칸 지뢰(M1·M2)는 그들 Ti를 줄이지 못했다(17.8–20.1k 그대로) — 지는 것은 우리 경제.
- **aland 자리 A**(점대칭): V75 하베스터 3개((7,2) r9, (2,7) r18, (6,14) r57)가 Clankers 가시 (8,3) r52, (3,7) r60, (7,5) r65 …에 죽고 r100–r380 하베스터 0. Clankers는 양쪽 중립 무리(24,7)(26,7)·(7,24)(7,26)와 (14,6)(15,6)까지 19 하베스터.
- **hallands 자리 B**(새 TF): 대본 구간(서버 r217까지) TF 센티넬 (24,24) r86, (28,23) r93이 우리 코어를 때리나 V75 방어가 r121–125에 치움. 우리 코어를 r506에 깬 것은 **대본이 끝난 뒤의 바탕 V75 쪽** 센티넬 (29,25) r453, (23,29) r468 — 인형 충실도 밖(관문 README 2절)이지만, 우리 경제(하베스터 5, 빌더 5)가 약한 것은 대본 구간부터다.

## 2. 넣은 것

| 파일 | 내용 |
|---|---|
| `bots/v15/race_sched.py` | `rp(seat, cfg, key)`: 자리 자료의 `seat["race"]`(sched_cap·sched_hold·sched_fallback)가 지도 설정보다 먼저. RaceCore·RaceBuilder·`make_unit`의 상한 검사가 이것을 씀. 자리 자료에 `race`가 없으면 예전과 같음. 그리고 `ident`(아래 3절, 쓰는 자료 없음 = 꺼짐). |
| `bots/v15/race_sched_v78.py` | `SCHEDS_V78`(SCHEDS에 합침): aland {(3,3): Clankers 7184a3a4_g1 자리 B 순서 점대칭 r0–14, `race: {sched_cap: 14}`; (27,27): 예전 v62 정석 그대로 복사}, hallands {(28,28): 새 TF f6a1591d_g4 자리 A 순서 점대칭 r0–14, `race: {sched_cap: 14}`; (1,1): v62 정석 그대로}. SCHEDS가 지도 단위로 OPENS를 대신하므로 다른 자리는 복사해 넣음. 생성 `mkal.py … --write C8`, `mkopen.py … --write H1`. |
| `bots/v15/mapcfg.py` | 끝에 v78 설명 주석만(MAPCFG 값은 그대로; 두 지도의 기존 race.sched·race.adopt로 돎). |

- **켜졌나**: 판의 표시 `race aland core r0 src=7184a3a4…`, `race-drop aland … cap`(r15), `race hallands core r0 src=f6a1591d…`. 다른 자리는 예전 src(2bdec660 / 96f7bef4) 그대로.
- **노린 것**: 모방(공격/수비 둘 다 아닌 경제·배치 정석). 14라운드 정석은 짓기보다 **빌더를 어디로 보내나**(TF hallands 자리 A 일꾼 0–3은 r14까지 거의 걷기만 함)가 바뀌고, 그 뒤 race.adopt로 보통 놀이가 이어받는다. 왜 이기는지(인형이 반응하지 않는 판에서 우리 원정이 먼저 닿음)는 리플레이 숫자로 확인했으나 서버 판 앞에서는 가설.

## 3. 시험 (`--tle 10`, 시드 1–2)

**aland 자리 A**(`res_aland_safety*.jsonl`, 인형 `res_pup_aland_vars.jsonl`):

| 팔 | 인형 clankers_aland_A 옛·새(시드 1) | RUSHT A | CUTT A | V75 거울 A |
|---|---|---|---|---|
| V75 | L·L | 2/2 | 2/2 | 0/2 |
| C1 순서 끝까지(hold 250) / C3(hold 1000) | W·W | 0/2 | 0/2 | 2/2 |
| C2 d05ab0bc 순서(hold 250) | W·W | 0/2 | 0/2 | 0/2 |
| C4 hold 100 / C6 hold 40 / C7 첫 적에 버림 | W·W | 0/2 | 1/2 | 2/2 · 0/2 · 0/2 |
| C9 상한 30 / C10 상한 60 | W·W | 0/2 · 0/2 | 0/2 · 1/2 | 2/2 · 0/2 |
| **C8 상한 14(넣음)** | **W·W(시드 2도 W)** | **2/2** | **2/2** | **1/2** |

C8은 merch_aland_A 2/2(V75 2/2). 자리 B는 같은 코드 길: rusht 대 V75 자리 B r769 판이 승자·라운드·Ti까지 같음.

**hallands 자리 B**(`res_hall_safety.jsonl`, `res_pup_hallands_vars.jsonl`):

| 팔 | tf_hallands_B 새 인형 | 옛 인형 셋(시드 1) | RUSHT B | CUTT B | V75 거울 B |
|---|---|---|---|---|---|
| V75 | L r506 ×2 | 3/3 | 1/2 | 2/2 | 0/2 |
| **H1 상한 14(넣음)** | **W r292 ×2** | 3/3(시드 2도 3/3) | **1/2**(같은 시드 1 패) | **2/2** | **2/2** |
| H2 상한 30 | W r244 ×2 | 3/3 | 2/2 | 2/2 | 0/2 |
| H3 상한 60 | W r273 ×2 | 3/3 | 0/2 | 0/2 | 0/2 |

H1과 H2는 둘 다 V75보다 진 판이 없음; 거울 +2인 H1을 고름. 자리 A는 같은 판(V75 대 RUSHT r833 4,110 / 90 = H1 폴더).

**최종 폴더**(`res_final.jsonl`, `res_pup_final.jsonl`): 위 C8·H1 판과 승자·라운드·Ti까지 같음(인형 14판 모두 W, 안전 12판 10/12 = 위 표). 다른 6지도(senja, gotland, fano, samso, inari, heimaey) 대 RUSHT 두 자리 12쌍이 바꾸기 전 폴더와 승자·라운드·Ti까지 같음.

## 4. senja: 해 본 것과 안 넣은 까닭 (`mk78.py`, `res_senja_*.jsonl`, `res_pup_senja_vars.jsonl`)

| 팔 | tf_senja_A 옛 / 새 | tf_senja_B 옛 / 새 | V75 거울·RUSHT·CUTT(12판) |
|---|---|---|---|
| V75 | L / L | L / L | 12/12 |
| F250: 자리 A = TF 자리 A 순서(ce248a17), 자리 B = 그 y 거울, hold 250, adopt | W 18,680 / W 19,960 | **L r154 코어**(옛) / W | — |
| E: 경제 빌더만(b0 b1 b3 b6 + b2 틈 막기) | L | L r172 | — |
| G1: F250 + 자리 B 일꾼 4를 보통 빌더로, 착지 칸 (18,15)… 지뢰 | W·W(시드 2 W 18,400) | W·W(15,490 / 13,910, 15,190 / 13,930) / L | **3/12** |
| M1·M2: V75 + 착지 칸 지뢰만 | L | L | — |
| I1·I3·I4: G1 + `ident`(일꾼 2가 r24 / r20 / r16까지 적 방벽을 못 보면 팀 전체가 V75로) | I3: W·W | I3: W·W | 8/12 · 6/12 · 4/12 (CUTT 0/4) |

- F250이 자리 B에서 진 것: TF 센티넬 (19,16)이 r42–87에 우리 코어를 18씩 때리고, 우리 빌더는 순서를 지키느라 치우지 않음(코어 r154). G1은 TF 일꾼 4(발사대)를 보통 빌더로 돌려 착지 칸에 지뢰를 둬서 막음.
- **안 넣은 까닭**: 규칙(그 지도·자리에서 V75 거울·RUSHT·CUTT에 더 지지 않기)을 못 넘음. G1은 경제 순서 동안 공격·방어를 안 해서 V75 거울 0/4, CUTT 1/4, RUSHT 2/4(V75 12/12). `ident`(TF 서명: senja 틈 방벽 r14–17)는 맞게 켜짐(`race-ident … force`, `race-drop … ident` r19–21; TF 인형 판에서는 `seen`) — 그러나 TF 순서로 시작한 r0–20의 열림이 V75 자신의 열림과 달라 CUTT에 4/4 짐. 남은 길: TF를 r10 안에 알아볼 서명(없음 — 우리 빌더는 r11 전에 틈을 못 봄) 또는 V75 열림 그대로에서 TF 확인 뒤 경제로 바꾸는 장치(미구현).
- `ident` 코드는 race_sched에 남김(자료에 `race.ident`가 없으면 꺼짐; 시험한 판 모두 오류 0).

## 5. 서버에서 볼 서명(예측)

- aland 자리 A: 표시 `race aland core r0 src=7184a3a4…`, `race-drop aland core r15 cap`. 대 Clankers r200 우리 하베스터 ≥ 3(지금 0), 또는 코어 파괴.
- hallands 자리 B: `race hallands core r0 src=f6a1591d…`, `race-drop … r15 cap`. 대 새 TF 코어 r217 넘김(지금 r217–236 4판 모두 짐).
- 조건 밖: 인형은 반응하지 않는다 — 두 칸 모두 우리가 인형 코어를 깨서 이김(r235–r440, r292). 서버의 Clankers·TF가 반응하면 이 차이는 줄 수 있다(인형에게 이긴 것은 약한 증거, 관문 README 3절).

## 6. 명령 (레포 뿌리, S = 스크래치, E = experiments/2026-11-30-v78-cells)

```
python3 -I $E/mkpup78.py TF senja [--list]; python3 -I $E/mkpup78.py Clankers aland     # 새 인형 → $E/puppets
python3 -I $E/ext78.py $E/data senja ce248a17_g1 A b74c29ed_g7 B                         # 순서 뽑기(이미 $E/data)
python3 -I $E/mk78.py $E/data $S/up/v75 $S/up G1 I3 …    # senja 팔;  mkal.py … C8;  mkopen.py … H1
python3 -I experiments/2026-11-30-gauntlet/run.py $S/up C8 $S/g --base v75 --maps aland --seats A --seeds 1 2 [--pupdir $E/puppets]
PAR=4 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $S/up $S/rep $E/jobs_aland3.txt > res.jsonl; python3 -I $E/agg.py res.jsonl C8
python3 -I $E/ana.py REPLAY; python3 -I $E/entries.py REPLAY B 'y<=11' 400; /home/user/florent-code-league/.venv/bin/python -I $E/chk.py FOLDER MAP
python3 -I $E/mkal.py $E/data --write C8; python3 -I $E/mkopen.py $E/data --write H1      # bots/v15/race_sched_v78.py (머리만 남긴 뒤)
```
