# v119 짓기: samso B 대 Clankers — `track.share`가 포탑 보고를 덮던 것을 고치고 v117 수비를 받기 (2026-12-01)

실험 폴더 `experiments/2026-12-01-v119-samso-b/`(팔 `mk119.py`, 일감 `jobs119.py`, 짝 비교 `flips119.py`; 판 돌리기는 v117의 `run117.py`·`mk117.py`·`table117.py`). 출발: `docs/build-v117-zone-guard-rollout-2026-12-01.md` 4절 — samso B의 v117 팔 H(`guard.zone` safe + `track.share` (100, 3))는 충실한 clm70b 인형을 0/6 → 6/6으로 뒤집었지만 새 씨앗 RUSHT 10·11을 W → L로 잃어 받지 않았다(그 두 판에 수비 표시 0). **올리지 않음.** 결과는 모두 우리 자리 기준(us-W/L)이다. 리플레이는 스크래치에만 두고 커밋하지 않았다.

## 결과 한 줄

**활성 봇에 들어가는 동작 변화 1개: samso 자리 B(코어 (21,19))에 v117 `guard.zone` safe (100, 6, 30, 4, 2, 3, 2, 0, 1) + `track.share` (100, 3) + 새 스위치 `track.word` "free".** 코드 변화는 `foetrack.core_word` 한 줄과 `params.py`의 `track.word`다(기본 False = 옛 규칙, 판마다 같음을 확인).

- **원인(확인):** v117 H가 RUSHT 씨앗 10·11을 잃은 원인은 `zguard._ctx`가 아니라 `foetrack.core_word`다. 코어가 홀수 라운드에 보고하던 적 포탑(S_ENEMY kind 1)을 공유 침입자(kind 2)가 덮었다. RUSHT 센티넬 (21,15)(r74–80)은 마침 홀수 라운드에만 보고되던 것이라 어느 빌더도 그것을 알지 못했다. 그래서 일꾼의 위험 지도가 달라졌고, r108에 첫 다른 걸음이 나와 W r492 → L r975 / L r1000이 됐다. `track.share`만 켠 팔도 같은 두 판을 잃고, 포탑을 덮지 않게 한 팔은 두 판 모두 바탕과 행동까지 같다(1절).
- **고침:** `track.word` "free"는 코어가 자기 위협(포탑 보고 포함)이 없는 라운드에만 침입자를 쓰게 한다(2절).
- **samso B 시험(HF 대 바탕 N2, 씨앗 1–6 짝 + 새 씨앗 7–12): 120쌍에서 새 패 0, L→W 12, 예외·시간 초과·인형 오류 0.** 충실한 clm70b 인형은 **0/12 → 12/12**다(수비 지뢰 곁에서 적 일꾼 12명 죽음, 적 해로운 짓기 192 → 90, 잃은 하베스터 48 → 18). RUSHT 씨앗 10·11은 바탕과 같은 W r492다. 다른 Clankers 인형 5종 60쌍은 W/L가 같다(gauntlet clankers_samso_B에서 잃은 하베스터 16 → 0, W는 그대로).
- **fano A(서버 v84):** 꺼진 새 코드는 옛 코드와 판마다 같다(4판). fano A에 "free"를 켜도 RUSHT·CUTT·거울·SPIKER 씨앗 1–3의 12판이 Ti·라운드까지 같다. 바꿀 것이 없어 fano A에는 켜지 않았다(5절).
- **다른 칸(지시 3):** "free"는 v112에서 설명되지 않던 패(hallands A CUTT s3, lofoten B CUTT s4, senja A CUTT s7)를 고치지 못한다. 그 패들은 `track.share` "still" + `land.intercept`(A2s)에 "free"를 더해도 그대로 L이다. 서버의 tjorn A(A2s) SPIKER s1·s2 패도 그대로다(그 두 판은 A2s를 끄면 W). 그 패들의 원인은 이번 것이 아니다(4절).

## 1. 원인 — 홀수 라운드에 공유 침입자가 포탑 보고를 덮었다 (확인)

v117 문서는 두 길을 의심했다: (1) `foetrack.core_word`가 홀수 라운드에 포탑 위협(kind 1) 위에 침입자(kind 2)를 씀, (2) `zguard._ctx`의 CPU·판 부수 효과. 팔을 갈라 쟀다(씨앗 10·11, RUSHT, samso B, 이 짓기의 바탕 = 이 브랜치 머리 `mkup` v75).

| 팔 | 설정(samso B만) | 씨앗 10 | 씨앗 11 |
|---|---|---|---|
| N(바탕) | 없음 | W r492 Ti 1,910/1,430 | W r492 1,910/1,430 |
| H(v117) | `guard.zone` safe + `track.share` (100, 3) | **L** r975 4,740/4,610 | **L** r1000 1,650/12,170 |
| T | `track.share` (100, 3)만 | **L** r975 4,740/4,610 | **L** r1000 1,490/11,720 |
| F | T + `track.word` "free"(2절) | W r492 1,910/1,430 | W r492 1,910/1,430 |
| HF | H + `track.word` "free" | W r492 1,910/1,430 | W r492 1,910/1,430 |

- 수비 없이 `track.share`만 켜도 같은 두 판을 잃는다 → (2) `zguard._ctx`는 원인이 아니다. samso B에서 `track.share`의 빌더 쪽 판(`b.trk`)을 읽는 것은 `icpt.step`(samso의 `land.intercept`는 다섯째 값 (3,5) = A 자리만이라 B 자리에서는 `note` 전에 돌아감)과 `zguard`(T에서는 꺼짐)뿐이라, T에서 바뀌는 것은 코어가 쓰는 S_ENEMY 위협 말뿐이다.
- `core_word`가 포탑 보고를 덮지 않게 하면(F·HF) 두 판이 바탕과 **행동까지 같다**(`rdiff.py`, ACT=1: 움직임·짓기 갱신에 다른 라운드 0, HF 대 N 씨앗 10).
- **라운드별(`look.py`, `rdiff.py`, `grepout.py`, 씨앗 10; 씨앗 11은 유닛 id만 다르고 같은 꼴):**
  - RUSHT는 우리 코어 (21,19) 곁에 센티넬을 세운다(리플레이 수명): (21,14) r70–76, **(21,15) r74–80**, (25,15) r77–99, (24,16) r78–92·r96–102, (16,20) r112–118. 코어는 맞는 동안 매 라운드 보이는 포탑 하나를 차례로(`tur[(r // 2) % len(tur)]`) S_ENEMY에 kind 1로 쓴다(`core_unit.sense`).
  - 바탕의 kind 1 말: r72 (21,14), r74 (21,14), **r75 (21,15)**, r76 (21,14), **r77 (21,15)**, r78 (25,15), **r79 (21,15)**, r80 (24,16) … — 포탑 목록이 라운드마다 바뀌면서 **(21,15)는 홀수 라운드에만 보고됐다**.
  - T의 kind 1 말: r72 (21,14), r74 (21,14), r76 (21,14), r78 (25,15), r80 (24,16) … — 홀수 라운드 75·77·79는 모두 침입자 (19,17)·(20,18)·(22,18) kind 2로 덮였다(`core_word`: `if tv and tk == 1 and r % 2 == 0`일 때만 포탑을 둠). **(21,15)는 한 번도 빌더에게 가지 않았다.**
  - 빌더는 kind 1 말로만 시야 밖 적 포탑을 기억에 올리고(`Builder.read_comms`: `mem.eturrets[ti] = (SENTINEL, None)`, `danger_dirty`), 코어가 30라운드 넘게 보고하지 않으면 지운다. 진단 사본(스크래치 `ND`/`TD`, 그 두 줄에 `print`만 더함)의 기록: 바탕에서는 일꾼 767702595가 r76에 (21,15)를 올리고 r111에 지우는데, T에는 그 두 줄이 없다. 나머지 포탑의 올림·지움도 한 라운드씩 어긋난다((16,20) r114 → r115, (25,15) 지움 r131 → r130, (24,16) 지움 r134 추가).
  - 그래서 그 일꾼의 위험 지도가 달라 **r108에 첫 다른 걸음**((14,23) → 바탕 (14,22), T (15,23))이 나오고, 그 뒤 판이 갈려 T는 r975에 코어를 잃는다(씨앗 11은 r1000 Ti 패).
- 판정: **원인은 (1)이다.** 공유 침입자는 빌더 누구도 읽지 않는 말(kind 2, samso B에서)인데, 그것이 빌더가 시야 밖 포탑을 아는 유일한 말(kind 1)을 홀수 라운드마다 밀어냈다. 포탑 목록을 `r // 2`로 돌리는 규칙과 짝·홀 라운드가 맞물리면 짧게 사는 포탑(코어 곁 센티넬은 우리가 금방 부숨: 6라운드)이 통째로 가려진다. 이것은 samso B만의 일이 아니다 — `track.share`가 켜진 모든 칸(서버: fano A (100, 3), tjorn A (50, 3, "still"); dovre B는 v85–v88에 켜졌다가 v89에서 끔)에서 코어가 맞으며 적 포탑을 보는 홀수 라운드마다 같은 일이 난다.

## 2. 고침 — `track.word` (스위치, 기본 꺼짐 = v110–v118 그대로)

- `params.py`: `("track", ("share", "word"))`, `_p("track.word", False, SWITCH)`. 값 `"free"`: 코어는 자기 위협이 없는 라운드에만 공유 침입자를 쓴다 — 보고하는 포탑(kind 1)은 어떤 라운드에도 밀려나지 않는다. 자기 kind 2(맞는 코어 곁 적 빌더)는 원래부터 지킴.
- `foetrack.core_word` 한 줄: `if tv and tk == 1 and (r % 2 == 0 or core.cfg["track"]["word"] == "free"): return tx, ty, tv, tk`.
- 꺼짐(False)은 옛 규칙과 판마다 같다(5절). 켜도 바뀌는 것은 "포탑을 보고하는 홀수 라운드"의 말뿐이다 — 포탑이 없는 라운드의 공유는 그대로라 clm70b 이득(시야 밖 침입자를 수비수에게 알림)은 남는다(3절: HF = v117 H와 같은 판).
- 리플레이 표시: 새 표시는 없다(이 스위치가 바꾸는 것은 코어가 덮지 않는 것). "켜졌나"는 `DL track.share pick`이 있는 판, "제 몫"은 kind 1 말이 바탕과 같은가(`look.py`).
- 다른 소비자 확인: S_ENEMY 위협 칸의 독자는 `Builder.read_comms`(kind 1), `foetrack.read_core`(kind 2), `defend.read_dead`(kind 3, v118 `defense.stale` "core" — `core_word` 뒤 `tv`가 0일 때만 씀, 이번 고침과 겹치지 않음)뿐이다(`grep 'en\[5\]\|en\[6\]'`).

## 3. samso B 시험 (HF 대 바탕 N2)

팔 HF는 이 브랜치 머리의 `mkup` v75에 samso@21,19의 `guard.zone` (100, 6, 30, 4, 2, 3, 2, 0, 1)·`track.share` (100, 3)·`track.word` "free"를 더한 것이다. 바탕 N2는 같은 폴더에서 덮어쓰기만 뺀 것이다(거울 상대도 N2). 상대는 samso B Clankers 인형 6종과 RUSHT·CUTT·거울·SPIKER다. 인형의 충실도는 v117 4절을 따른다: clm70b는 2/2 패로 충실하고, clk78·clk79는 씨앗마다 다르며, clk78b·clk68·gauntlet clankers는 바탕이 이긴다. 씨앗 1–6 짝을 먼저 보고(새 패 0) 새 씨앗 7–12를 더 돌렸다(인형 줄은 12판 합).

| 칸 | 상대 | 씨앗 | 판 | 전 W → 후 W | L→W / W→L | 켜진 판 | 가시/지뢰/go/hold/줄 거절 | 곁에서 죽은 적 | 적 해로운 짓기 전→후 | 잃은 하베스터 전→후 | 예외·TLE |
|---|---|---|---|---|---|---|---|---|---|---|---|
| samso B | clankers_samso_B | 인형 | 12 | 12 → 12 | 0 / 0 | 12 | 0/12/0/0/0 | 12 | 60→24 | 16→0 | 0 |
| samso B | clk68_samso_B | 인형 | 12 | 12 → 12 | 0 / 0 | 0 | 0/0/0/0/0 | 0 | 186→186 | 0→0 | 0 |
| samso B | clk78_samso_B | 인형 | 12 | 9 → 9 | 0 / 0 | 0 | 0/0/0/0/12 | 0 | 117→117 | 27→27 | 0 |
| samso B | clk78b_samso_B | 인형 | 12 | 8 → 8 | 0 / 0 | 0 | 0/0/0/0/0 | 0 | 192→192 | 36→36 | 0 |
| samso B | clk79_samso_B | 인형 | 12 | 3 → 3 | 0 / 0 | 0 | 0/0/0/0/0 | 0 | 171→171 | 60→60 | 0 |
| samso B | clm70b_samso_B | 인형 | 12 | 0 → 12 | 12 / 0 | 12 | 0/12/24/6/0 | 12 | 192→90 | 48→18 | 0 |
| samso B | rusht | 1–6 | 6 | 4 → 4 | 0 / 0 | 0 | 0/0/0/0/0 | 0 | 58→58 | 16→16 | 0 |
| samso B | rusht | 7–12 | 6 | 4 → 4 | 0 / 0 | 0 | 0/0/0/0/0 | 0 | 72→72 | 28→28 | 0 |
| samso B | cutt | 1–6 | 6 | 6 → 6 | 0 / 0 | 6 | 0/6/0/0/0 | 0 | 24→38 | 6→6 | 0 |
| samso B | cutt | 7–12 | 6 | 6 → 6 | 0 / 0 | 6 | 0/6/0/0/0 | 0 | 24→36 | 6→6 | 0 |
| samso B | mirror | 1–6 | 6 | 0 → 0 | 0 / 0 | 0 | 0/0/0/0/0 | 0 | 81→81 | 24→24 | 0 |
| samso B | mirror | 7–12 | 6 | 0 → 0 | 0 / 0 | 0 | 0/0/0/0/0 | 0 | 79→79 | 24→24 | 0 |
| samso B | spiker | 1–6 | 6 | 6 → 6 | 0 / 0 | 6 | 6/6/0/0/0 | 0 | 12→12 | 0→0 | 0 |
| samso B | spiker | 7–12 | 6 | 6 → 6 | 0 / 0 | 6 | 6/6/0/0/0 | 0 | 12→12 | 0→0 | 0 |

- **새 패는 120쌍 중 0, L→W는 12(모두 clm70b)다.** 예외(Traceback)·시간 초과·인형 오류는 240판에서 0이다.
- clm70b 판: 바탕은 r1000에 Ti 260–1,680 대 19,190–21,350으로 진다. HF는 씨앗마다 수비 지뢰 하나를 놓고(곁에서 적 일꾼 1명 죽음) W r546(Ti 3,940/2,690) 또는 W r825(3,860/3,490)로 이긴다. 인형은 반응하지 않으므로 이 승리는 우리 습격이 코어를 깬 것이다(서버의 Clankers는 막는다, 6절). 숫자는 v117 H의 clm70b 6판과 같다. 그 판들에서는 코어가 포탑을 보고하지 않아 "free"가 바꿀 말이 없다.
- 켜짐: 수비 표시가 난 판은 clm70b 12, gauntlet clankers 12, CUTT 12, SPIKER 12다. RUSHT·거울·clk68·clk78·clk78b·clk79에서는 0이다(바탕과 같은 판). CUTT에서 적 해로운 짓기가 24 → 38·36으로 늘었지만 승패는 같다(v117 H와 같음).
- 최종 폴더 확인(`res/r5.jsonl`, 이 커밋의 `bots/v15` → `mkup` v75 hash 69a3dcbd9370ff69): samso B clm70b s1 W r825 3,860/3,490, RUSHT s10 W r492, CUTT s1 W r402 3,230/1,710, SPIKER s1 W r400 5,770/450으로 HF와 같다. 비대상 칸 fano A RUSHT s1·samso A RUSHT s1·tjorn A 거울 s1은 N2와 같다. `upload_lint` 0, `params_lint` 위반 0.

## 4. 다른 칸 — v112에서 `track.share`로 설명 없이 진 판 (싸게 다시 봄)

v112(`docs/build-v112-track-share-2026-12-01.md` 5.4)에서 A2s(`track.share` (r2, 3, "still") + `land.intercept` (r2, 10, 3, 6, 코어))가 설명 없이 진 판을 지금 바탕에서 다시 쟀다. 팔은 넷이다: R2s(그 칸에 A2s), R2f(A2s + "free"), N2(바탕), R0t(tjorn A의 A2s를 끔). 서버의 tjorn A는 이미 A2s이므로 R2f의 tjorn A는 서버 설정 + "free"다.

| 칸 | 상대 씨앗 | N2(바탕) | R2s | R2f |
|---|---|---|---|---|
| aland A | CUTT s5 | W r181 | W r181 | W r181 (v112의 패는 지금 바탕에서 나지 않음) |
| senja A | CUTT s7 | W r458 3,890/4,410 | **L** r1000 6,040/13,440 | **L** r1000 7,040/12,990 |
| senja A | 거울 s1 | L r196 | W r1000 | W r1000 (v112의 L→W 그대로) |
| hallands A | CUTT s3 | W r427 | **L** r370 | **L** r370 |
| dovre A | 거울 s3 | W r1000 7,730/6,190 | W 5,960/5,410 | W 5,960/5,410 |
| lofoten B | CUTT s4 | W r250 | **L** r1000 4,950/4,980 | **L** r1000 4,950/4,980 |
| tjorn A | SPIKER s1·s2 | L·L (서버 설정 A2s) | — | L·L (R0t = A2s 끔: W r935·W r862) |

- 판정: **"free"는 이 패들의 원인이 아니다.** 같은 판이 R2s와 R2f에서 라운드까지 같게 진다(senja A만 Ti가 조금 다름). 이 칸들에서는 `land.intercept`가 공유된 침입자를 행동으로 쓰므로 패는 그 요격 쪽에서 오는 것으로 본다(추론, 이번에 가르지 않음). 서버 tjorn A의 SPIKER 로컬 패 2판은 A2s 때문이고(R0t는 W) "free"로 고쳐지지 않는다. v112 문서의 "메인 판단"은 그대로 남는다.
- 그래서 지시 3의 넓은 재선별은 하지 않았다. 위 판들이 이 고침이 그 패들의 길이 아님을 보인다.

## 5. fano A — 공유 코드를 건드렸으므로 같은 판인지

- **꺼진 새 코드와 옛 코드는 같은 판을 둔다.** fano A RUSHT·CUTT·거울·SPIKER 씨앗 1에서 옛 폴더 N(`up5`, 이 짓기 전)과 새 폴더 N2의 4판이 라운드·Ti·수비 표시까지 같다(W r296 2,220/210, W r254 2,000/140, W r166 1,430/190, W r203 1,620/510). samso B RUSHT s10·11도 N과 N2가 같다(W r492). 서버 v84의 fano A(`guard.zone` safe 없음 + `track.share` (100, 3), `track.word`는 없음 = False)도 같은 판을 둔다.
- **fano A에 "free"를 켜면(팔 LV):** RUSHT·CUTT·거울·SPIKER 씨앗 1–3의 12판이 N2와 라운드·Ti까지 같다. 같은 팔의 dovre B(짓기 때의 바탕 `track.share` (50, 3, "still"), 이 문서를 합칠 때 v89가 그 칸을 끔) 12판도 모두 같다. tjorn A(서버 A2s)는 12판 중 10판이 같고, 거울 s1(W, Ti 7,250 → 7,370)·s2(W r681 → W r800)만 다르다(승패는 같음).
- 판정: 서버의 `track.share` 칸(fano A, tjorn A)에는 "free"를 켜지 않았다. 이 로컬 판들에서는 고칠 것이 보이지 않았고(같은 판), 켜면 채점 중인 칸의 판이 바뀐다. 다만 그 칸들에서도 코어가 맞으며 적 포탑을 보는 홀수 라운드에는 같은 덮어쓰기가 난다. 서버에서 코어 곁에 센티넬을 세우는 상대(RUSHT 꼴)를 만나면 그 칸에도 "free"를 켜는 것이 맞다(7절).

## 6. K5

| 칸 | 서버 지금 | 뒤집힐 확률 p(다음 6판에 새 1승 이상) | 근거 |
|---|---|---|---|
| samso B 대 Clankers | v70 이상 0/7, 모두 r1000 Ti 패, 코어 곁 센티넬 0(`ops/scoreboard_rows.jsonl`) | **0.25** | 충실한 clm70b 인형이 0/12 → 12/12로 뒤집혔다. 그 기전은 수비 지뢰가 걸어 들어오는 적 일꾼을 죽여(판마다 1명) 적의 해로운 짓기를 반으로, 잃은 하베스터를 48 → 18로 줄인 것이다. 그러나 로컬 승은 r546/r825의 코어 파괴이고(인형은 막지 않음) 그때 Ti는 3,860 대 3,490으로 비슷하다. 서버의 Clankers가 코어를 지키면 r1000 Ti 경주가 되고, 진짜 Clankers는 일꾼을 잃은 뒤 다른 길로 올 수 있다(추론) |
| samso B, 다른 상대에게 새 패 | — | 0.1 | 로컬 120쌍 새 패 0. RUSHT 꼴 코어 곁 센티넬에서 v117이 지던 길은 "free"가 닫았다. CUTT에서 적 해로운 짓기가 24 → 38로 는 것은 승패를 바꾸지 않았지만, 서버의 줄 끊기꾼 상대로는 미확인이다 |

채점: 서버 6판 뒤 `ops/scoreboard.py`의 samso B 칸(대 Clankers), 그 판의 `DL guard.zone` 표시 수(0이면 "조건 밖"), `DL track.share pick`, 켜진 판에서 곁에서 죽은 적 일꾼·잃은 하베스터.

## 7. 남은 위험

- **로컬 이득은 반응하지 않는 인형에게서 왔다.** clm70b 12승은 모두 코어 파괴다. 서버 Clankers는 코어를 지키고, 우리 수비수를 보고 다른 칸에 설 수 있다. Ti 경주로 가면 r825 무렵 Ti는 비슷하다(3,860/3,490).
- **`track.share`의 다른 부수 효과는 남는다.** "free"가 닫은 것은 포탑 보고 덮어쓰기 하나다. 빌더의 침입자 판(`b.trk`)과 `zguard._ctx`의 셈(CPU)은 그대로다. 이번 120쌍에서 그것 때문에 판이 갈린 경우는 보지 못했다.
- **서버의 다른 `track.share` 칸(fano A, tjorn A)에는 그 결함이 남아 있다.** 그 칸에서 코어가 맞으며 적 포탑을 보는 홀수 라운드의 보고는 여전히 침입자에게 밀린다. 로컬 36판(dovre B 포함)에서는 판을 바꾸지 않았지만, 서버에서 그 칸이 RUSHT 꼴(코어 곁에 짧게 사는 센티넬)에 지면 먼저 의심할 곳이다. 켜는 값은 `MAPCFG[...]["track.word"] = "free"` 하나다.
- **포탑 차례 규칙 자체(`tur[(r // 2) % len(tur)]`)는 그대로다.** 목록이 라운드마다 바뀌면 어떤 포탑은 짧은 수명 동안 일부 라운드에만 보고될 수 있다(이번 판의 (21,15)는 바탕에서도 홀수 라운드에만 보고됐다). 이번 짓기에서는 건드리지 않았다(바탕 판을 바꾸므로).
- v112 A2s의 패(hallands A·lofoten B·senja A CUTT, tjorn A SPIKER)는 이 고침과 무관하다(4절). 원인은 미확인이다.

## 8. 명령 (워크트리 뿌리, S = 스크래치 `v119`, E = experiments/2026-12-01-v119-samso-b, E7 = experiments/2026-12-01-v117-zone-guard-rollout)

```
python3 -I experiments/2026-11-29-v37/mkup.py $S/up6 --src bots/v15                 # this branch + track.word (v75)
python3 -I bots/arch/mk.py $S/arch
python3 -I $E7/mk117.py $S/up6/v75 $S/up N2 -                                          # base (old code: $S/up5 -> N)
X117="samso@21,19|track.share|(100, 3)" python3 -I $E7/mk117.py $S/up5/v75 $S/up T -  # track.share only (old code)
SAFE117=1 python3 -I $E7/mk117.py $S/up5/v75 $S/up H samso:B                          # v117 H (old code)
SAFE117=1 X117="samso@21,19|track.word|'free'" python3 -I $E7/mk117.py $S/up6/v75 $S/up HF samso:B
python3 -I $E/mk119.py $S/up6/v75 $S/up R2s "aland:A=ts2,senja:A=ts2,hallands:A=ts2,dovre:A=ts2,lofoten:B=ts2"
python3 -I $E/mk119.py $S/up6/v75 $S/up R2f "aland:A=ts2+free,...,tjorn:A=free"
python3 -I $E/jobs119.py HF N2 samso B 1 2 3 4 5 6 --pups --arch > $S/j4.txt         # then 7-12, the section-4/5 lines
MIRROR=N2 python3 -I $E7/run117.py $S $S/j4.txt $S/r4.jsonl --par 2                  # KEEP=. keeps replays
python3 -I $E7/table117.py HF N2 $E/res/r4.jsonl ; python3 -I $E/flips119.py HF N2 $E/res/r4.jsonl
python3 -I $E/mk119.py $S/up6/v75 $S/up LV "fano:A=free,tjorn:A=free,dovre:B=free"      # section 5
X117="tjorn@3,13|track.share|False;tjorn@3,13|land.intercept|False" python3 -I $E7/mk117.py $S/up6/v75 $S/up R0t -
ACT=1 python3 -I $E/rdiff.py A.replay26 B.replay26 3 ; python3 -I $E/look.py REPLAY b 60 120 [UNIT] ; python3 -I $E/grepout.py REPLAY CT
```
결과 파일 `experiments/2026-12-01-v119-samso-b/res/`: r1(N·H·T 씨앗 10·11), r2(N2·F·HF 씨앗 10·11), r3(진단 사본 ND·TD: `builder.py`의 kind-1 포탑 올림·지움 두 줄에 `print("CT add|del ...")`만 더함), r4(3–5절, 일감 `jobs4.txt`), r5(최종 폴더 FIN 확인), r6(origin v89까지 합친 폴더 `mkup` v75 hash 82e612d41a5ee901: samso B clm70b s1 W r825 3,860/3,490, RUSHT s10 W r492 — FIN과 같음).
