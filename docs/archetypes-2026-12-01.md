# 반응하는 상대 꼴 봇(archetype)과 관문 도구 `tools/gate.py` (2026-12-01)

올리지 않음. 시험 상대 전용. 실험 폴더 `experiments/2026-12-01-archetypes/`(결과 JSON 줄, 리플레이 없음).

## 결과 한 줄

**활성 봇 동작 변화 0개**(`bots/v15`는 한 줄도 바꾸지 않음: V75 폴더 hash `308c4f5be8e284c8` 그대로, RUSHT 상대 3칸 판까지 같음).
새로 지은 것: 상대 꼴 봇 셋(`bots/arch/`: SPIKER, SENTRY, FASTECO)과 관문 도구 `tools/gate.py`.
**충실도: 6칸 중 서버 승자를 재현한 칸은 2칸**(SPIKER hallands B 3/3, SENTRY samso A 3/3). 나머지 4칸은 V75가 이긴다(재현 못 함). 그러니 이 봇들은 "그 팀의 대역"이 아니라 "그 팀의 꼴(가시 습격·보초 러시)로 반응하는 상대"로만 쓴다.

## 1. 왜

- 인형(puppet)은 서버 판을 수순 그대로 다시 둔다 → 우리에게 반응하지 못한다. Clankers·Merch·Fable 인형으로 통과한 변화가 서버에서 실패했다(`docs/self-check-2026-12-01.md`).
- RUSHT·CUTT는 일반적이다. 그래서 상위 팀이 서버에서 되풀이하는 꼴을 규칙으로 짓고, 우리가 어디에 줄을 놓든 그 꼴로 반응하게 했다.

## 2. 구조 (`bots/arch/`)

| 파일 | 내용 |
|---|---|
| `arch.py` | `make_arch_player(BasePlayer, mode)`: V75(+`mapcfg.MAPCFG`)의 Player를 감싼다. 아래 넷만 꼴 봇이 맡고, 나머지 유닛은 V75 그대로 |
| `arch_data.py` | 15개 지도의 정적 판(벽·구덩이·광석, 두 코어). `tools/arch_build.py`가 `maps/*.map26`에서 만듦 |
| `main_spiker.py`, `main_sentry.py`, `main_fasteco.py` | 입구(`ARCH_ECO` = V75에서 보초 분대·끝내기·`tl.plan`을 끔: 꼴 봇의 공격은 자기 모듈이 한다) |
| `mk.py` | 실행 폴더 짓기: `python3 -I bots/arch/mk.py OUT [--src DIR]` → `OUT/{v75,rusht,cutt,spiker,sentry,fasteco}` (v75·rusht·cutt는 `mkup.py`와 같은 파일, 같은 hash) |

꼴 봇이 맡는 것:
1. **코어 `Spawner`**: 일정 라운드마다 꼴 빌더를 낳는다(V75 코어 차례 앞). 새 id XOR (`MAGIC`+k)를 `S_NEWID`에 적는다(enddump과 같은 수법) → 그 빌더는 첫 차례에 자기가 꼴 빌더 k번임을 안다.
2. **꼴 빌더**(`Spiker`/`Sentry`): 정적 판 + 보이는 것으로 BFS 걷기. 걷는 길이 없거나 `hop_min`보다 길면 곁에 발사대를 짓고 던져진다(TF·Clankers의 던지기 사슬).
3. **`Hop` 발사대**: V75의 것이 아닌 내 발사대(V75는 `raid.ferry` 꺼짐, `lau.snatch`는 내 코어 Chebyshev 4 안 홀수 칸, `throw.raid`는 MAPCFG의 L 칸)가 곁의 내 빌더를 적 코어 쪽(Chebyshev 3에 가장 가깝게, 위험 칸 밖, 2 이상 가까워질 때)으로 던지고 스스로 부순다. 6라운드 동안 던질 것이 없으면 부순다.
4. **SENTRY만 `ArchSentinel`**: 적 코어 Chebyshev 6 안의 내 보초는 사격을 미루지 않고 코어 → 빌더 → 포탑 → 나머지 순으로 쏜다.

표시(stdout): `arch <mode> spawn k=`, `arch hop build`, `arch spike at=`, `arch sentinel at=`. 오류는 stderr `ARCHERR`(관문이 센다).

### 꼴 셋

- **SPIKER (Clankers)** — 근거: v87(sognefjord: 던진 빌더 17–27개, 가시 13–30개, 첫 끊김 r47–70), v88(hallands B: 상대 가시 12–29개가 r40–60에 우리 쪽에). r25부터 20라운드마다(14명까지, 재고 빌더값+20) 습격 빌더를 낳는다. 습격자는 보이는 적 컨베이어·분배기·하베스터에 가장 많이 닿는 빈칸에 가시(재고 가시값+40일 때). 매 차례 다시 보므로 **다시 지은 줄도 다시 끊는다**. 안 보이면 적 코어 고리 3–4 → 적 쪽 광석을 차례로 돈다(k마다 다른 순서). 자기 줄 다시 잇기는 V75의 `regrow`·`relink` 그대로.
- **SENTRY (TF)** — 근거: v86(samso A: 빌더가 r3–r7 발사대 사슬로 던져져 코어 곁에 센티넬 (8,1) r44·(4,0) r52·(3,4) r60…, 끝까지 고침), v88(hallands B: (28,23)(29,24) r225–250). r2·45·90·140·190·260에 주자를 낳는다. 주자는 발사대 사슬로 적 코어에 다가가, 적 코어 블록 Chebyshev 1–4에서 코어 칸이 사선에 드는 자리에 센티넬(주자당 5개까지)을 짓고, 곁의 상한 것을 고친다. 주자 k≥1은 먼저 옆길 지점(내 코어에서 적 코어 쪽 30%, 옆으로 ±6)을 거친다 = **다른 길로 다시 시도**. 죽으면(지뢰·가시) 다음 일정의 주자가 잇는다.
- **FASTECO (Merch)** — 행동 모듈 없음. V75에서 습격·보초 분대를 끄고, `claim.first`+`claim.contest`(다툼 광석 먼저), 빌더 8, Ti 하베스터 12.

## 3. V75가 그대로인가

- `bots/v15`는 바뀌지 않았다(`git diff` 없음). `mk.py`의 v75 폴더 hash = `mkup.py --src bots/v15`의 v75 hash = `308c4f5be8e284c8`.
- V75 대 RUSHT, hallands A·tjorn B·samso A 씨앗 1: 이 작업 전 폴더와 뒤 폴더가 승자·끝 조건·라운드·Ti까지 같음(3/3, `ident.jsonl`).

## 4. 충실도 (V75 대 꼴 봇, 서버에서 그 팀에게 진 칸, 씨앗 1–3, `fid2.jsonl`)

자리 = 우리(V75) 자리. "Ti" = 모은 Ti 우리/그들.

| 꼴 | 칸 | 서버 (그 팀에게) | 로컬 V75 대 꼴 봇 | 충실도 |
|---|---|---|---|---|
| SPIKER | hallands B | Clankers v60–62: L r1000 Ti, 110–1,560 / 15,230–17,790 | **L 3/3** r1000 Ti, 790–1,290 / 1,770–11,390 | **승자·끝 조건 재현, 우리 Ti 대략 맞음, 그들 Ti는 낮음(평균 5,590)** |
| SPIKER | sognefjord A | Clankers v62–64: L r1000 Ti, 560–1,910 / 9,580–17,040 | W 3/3, 7,940–8,100 / 2,460–4,590 | 재현 못 함(꼴 봇 경제가 V75의 `throw.raid`·v87 아래 무너짐) |
| SPIKER | sognefjord B | Clankers v62·64: L Ti, 350–1,490 / 16,750–17,030 | W 3/3, 15,040 / 1,150 | 재현 못 함 |
| SENTRY | samso A | TF v62–64: L 코어 r140·r202 | **L 3/3**: 코어 r275·r290, 1판 r1000 Ti 8,040/18,670 | **승자 재현, 끝 조건 2/3, 코어 킬은 서버보다 135–150라운드 늦음** |
| SENTRY | hallands B | TF v63: L 코어 r264 | W 3/3(우리가 r373–392 코어 킬) | 재현 못 함(v88 지뢰가 포위 칸을 막고 V75 분대가 먼저 침, 추론) |
| SENTRY | fano A | TF v64: L 코어 r188 | W 3/3(r160–691) | 재현 못 함 |
| FASTECO | hallands B / samso A | Merch hallands B: L Ti 90/10–14k | W 3/3 / W 3/3 | 재현 못 함(참고) |

- 첫 짓기(꼴 봇 경제 = V75 그대로, SPIKER 재고 +40)는 6칸 모두 V75가 이겼다(`fid1_first_build.jsonl`, 씨앗 1–2). 보초 분대·끝내기·`tl.plan`을 꺼 Ti를 경제로 돌린 뒤 2칸이 뒤집혔다.
- **한계(숨기지 않음):** 꼴 봇의 경제는 V75의 반대 자리 경제다. 그 자리에서 V75가 거울에도 약한 칸(sognefjord A 거울 0/2 등)이 많아, 상위 팀의 경제(Clankers 15–18k)를 내지 못한다. 그래서 재현한 2칸도 그들 Ti가 서버보다 낮다(SPIKER hallands B 평균 5,590 대 서버 15–18k). 꼴 봇은 "가시 습격·보초 러시에 우리가 어떻게 반응하나"를 재는 상대이고, 그 팀의 경제 경주를 대신하지 못한다.
- 세 칸의 승패는 씨앗과 거의 상관없다(hallands B SENTRY 씨앗 1·2 같은 판). 독립 표본은 3보다 작다.

## 5. 관문 `tools/gate.py`

```
python3 -I tools/gate.py --us base=DIR_A --us var=DIR_B --opp rusht=DIR --opp cutt=DIR --opp mirror=base \
    --opp spiker=DIR --opp sentry=DIR --cells hallands:B --seeds 1-6 [--par 4] --out RES.jsonl --scratch DIR --by-cell
```
- 자리 A = 우리가 팀 A. 판마다 `--tle 10 --json --replay`, 리플레이를 해독해 시간 초과를 센 뒤 지운다. `RES.jsonl`에 있는 판은 다시 두지 않는다(이어 하기).
- 찍는 것: 우리 × 상대 행렬(우리 승/판, 평균 Ti 우리/그들, 코어 킬 +우리가/-우리를), 상대별 짝 뒤집힘(같은 칸·씨앗, base→var L→W / W→L), **최악 상대**(상대 중 가장 낮은 승률, 같으면 Ti 차)와 "var 최악 − base 최악", Traceback·`ARCHERR`·시간 초과 합. 결과는 모두 우리 자리 기준(us W/L).
- `--opp mirror=base`는 base 폴더를 상대로 둔다(아래 예에서는 둘 다 지금 V75를 상대로 둠: `mirror=<v75 폴더>`).

### 실제 예: hallands B, v88 지뢰(K) 없는 V75 → 지금 V75 (씨앗 1–6, 60판, `gate_hallandsB.txt`)

base `v75pre88` = 지금 `bots/v15`에서 `MAPCFG["hallands"]`의 v88 줄만 뺀 것(`mkbase.py`), var `v75` = 지금 V75.

| 우리 \ 상대 | RUSHT | CUTT | 거울(V75) | SPIKER | SENTRY |
|---|---|---|---|---|---|
| v75pre88 | 4/6, 1,963/573 | 6/6, 5,385/250 | 6/6, 2,353/553 | **0/6**, 433/8,798 | 6/6, 6,203/363 |
| v75 (v88) | **6/6**, 3,073/213 | 6/6, 4,568/300 | 6/6, 2,900/570 | **0/6**, 1,102/4,405 | 6/6, 3,650/467 |

- 짝 뒤집힘: RUSHT L→W 2(v88 문서의 4/6→6/6과 같음), 나머지 0. W→L 0.
- 최악: 둘 다 SPIKER 0/6 → "var 최악 − base 최악 = +0.00"(나빠지지 않음). Ti 차로는 SPIKER 상대 −8,365 → −3,303(v88이 가시 습격 아래 우리 Ti를 433→1,102로, 그들 Ti를 8,798→4,405로).
- SENTRY 상대 우리 Ti는 6,203 → 3,650으로 줄었다(둘 다 승; v88 지뢰 빌더가 경제에서 빠진 값으로 봄, 미확인).
- 읽기: **hallands B의 남은 구멍은 가시 습격(SPIKER 0/6)이다.** v88은 TF식 포위(RUSHT·SENTRY)는 막지만 Clankers식 습격 굶주림은 못 막는다 — v88 문서 5절의 결론과 같고, 이번에는 반응하는 상대로 같은 결론이 나왔다.
- 오류: Traceback 0, `ARCHERR` 0, 시간 초과는 상대 RUSHT 1턴(씨앗 4, 기계 부하로 봄 — 같은 시간에 다른 에이전트의 대전이 돌았다).

## 6. 쓰는 법과 다음

- 새 변화의 받아들이는 문턱: `gate.py`로 RUSHT·CUTT·거울·SPIKER·SENTRY에 대해 "var 최악 ≥ base 최악"과 W→L 0을 본다. 꼴 봇 결과는 충실도가 확인된 칸(SPIKER hallands B, SENTRY samso A)에서만 "그 팀 상대 증거"로 센다. 나머지 칸에서는 "그 꼴에 대한 해 없음"까지만 말한다(`docs/self-check-2026-12-01.md` 1번).
- 충실도를 올릴 길(추론): (1) 꼴 봇 경제를 그 팀의 서버 정석으로(인형의 수순 앞부분 + 그 뒤 V75), (2) SPIKER sognefjord는 V75의 `throw.raid` 대신 Clankers 착지 칸, (3) SENTRY hallands·fano는 TF의 실제 센티넬 칸 목록을 좌석별 대본으로.
- FASTECO는 지은 것만 확인했다(예외 0). Merch 칸 재현 못 함.

## 7. 명령 (레포 뿌리, S = 스크래치)

```
python3 -I tools/arch_build.py                       # bots/arch/arch_data.py
python3 -I bots/arch/mk.py $S/ar2                     # v75 rusht cutt spiker sentry fasteco
python3 -I experiments/2026-12-01-archetypes/mkbase.py && python3 -I bots/arch/mk.py $S/nov88 --src $S/v15_nov88
python3 -I tools/gate.py --us v75pre88=$S/nov88/v75 --us v75=$S/ar2/v75 --opp rusht=$S/ar2/rusht --opp cutt=$S/ar2/cutt \
    --opp mirror=$S/ar2/v75 --opp spiker=$S/ar2/spiker --opp sentry=$S/ar2/sentry --cells hallands:B --seeds 1-6 \
    --scratch $S/g3 --out $S/gate_hallandsB.jsonl --by-cell
bash experiments/2026-12-01-archetypes/final.sh        # 동일성(ident.jsonl)과 충실도 씨앗 1–3(fid2.jsonl)
```
