# v46–49 → v50–55 하락 원인 판정 (2026-11-30)

결론: **대부분 (a) TF가 11-29 22:05–22:58 UTC 사이에 새 판을 낸 것 + (c) 상대·자리 섞임**이다. (b) 우리 쪽 변화가 원인이라는 증거는 없다. 어느 지도에서도 우리 쪽 스위치 하나로 지목할 만한 근거가 나오지 않았다.

## 방법과 한계

- 상대의 제출 판 번호는 **볼 수 없다**: `match info`에는 `teamAVersion`/`teamBVersion` 중 한쪽(우리 쪽)만 차 있고 상대 쪽은 null이다(캐시 1500판 중 둘 다 찬 판 0). `ops/opponents/*.json`은 11-29 13:03 UTC에서 멈췄고 `fcode match list --team`은 서버 오류(`Error: True`)다. 그래서 **같은 (상대, 지도, 자리)의 리플레이가 우리 판이 바뀌어도 똑같이 반복되는지**로 상대 변화를 가렸다(봇은 결정적이다: 같은 쪽·같은 상대면 라운드 수·결과·조건이 한 글자도 같다).
- 표본은 `ops/scoreboard_rows.jsonl` 중 상위 팀(Merch, Pantheon, Fable/EMPEROR, Clankers, TF, O(1), Erebus) 판 `ver` 46–55(중복·티켓 포함, 사용자 수치와 판 수가 조금 다름: 49/45% 대신 아래 표 기준).
- `FLORENT_SCRATCH` 아래 리플레이를 `tools/replay/decode.py`로 해독했다. `match_info`는 출력하지 않았다.

## 1. 전체: 자리 섞임이 크다 (`tally.py`)

| | v46–49 | v50–55 |
|---|---|---|
| 전체 W-L | 97-162 | 57-132 |
| 자리 A | 31-74 | 32-73 |
| 자리 B | 66-88 | 25-59 |
| 자리 B 비중 | 0.59 | 0.44 |

자리 A는 같고(30% 대 31%), 자리 B가 75% → 42%로 떨어졌다. 자리 B가 더 쉬운 지도가 많아서 앞 구간이 부풀었다. 상대 섞임도 달라졌다: TF 41-57 → 18-45, O(1) 4-10 → 5-23(O(1) 판이 14 → 28로 두 배), Fable 10-11 → 4-10, Merch 3-18 → 1-6, Clankers 39-66 → 29-48(변화 작음). TF를 뺀 합계는 56-105 → 39-87(35% → 31%)로 거의 같다.

## 2. TF의 새 판 (`signature_seq.py`, `tf_games.py`)

TF 상대 (지도, 자리) 판의 라운드 수·결과·조건을 시간순으로 보면 우리 판이 v49 → v54로 바뀌는 동안 **똑같이 반복**된다(예: heimaey A 152 라운드 패 v49·v54, hallands A 273 승 v49·v54). 바뀌는 곳은 **우리 판이 같은 때**다.

- 11-29 22:05 v49 = 옛 TF: inari B 승, varanger B 승. 같은 v49 23:00 = 새 TF: varanger A 패(`harvesters` 판정).
- hallands B: v48 21:49 승 443 라운드(TF 센티넬 r88) → v49 22:58 패 236 라운드(r85).
- heimaey: 옛 TF는 A 쪽 판이 없었고, 새 TF가 A 쪽 우리 코어를 r47 센티넬로 r152에 끝냄(v49–v54 모두 152 라운드, 패).

즉 "v49 이하 대 v50 이상"의 경계가 TF의 새 판 경계와 겹치지 않는다. 같은 새 TF만 비교하면(`tally.py`):

| 지도 (TF 새 판) | v46–49 | v50–55 |
|---|---|---|
| heimaey | 1-3 | 2-3 |
| hallands | 2-1 | 2-3 |
| inari | 없음 | 0-3 |
| varanger | 0-1 | 0-4 |
| tjorn | 0-3 | 0-6 |

옛 TF는 v46–49에서만 만났다(heimaey 6-0, hallands 4-0, inari 3-0, varanger 5-1) — 그 좋은 수치가 원래 구간을 부풀렸다.

## 3. 지도별 판정

| 지도 | 전→후 (상위 합) | 판정 | 근거 |
|---|---|---|---|
| inari | 15-0 → 7-3 | **(a) TF 새 판** | Clankers는 12-0 → 7-0 그대로. 지는 건 TF 3판뿐. 우리 리플레이는 v47 대 v53이 같다(하베스터 50, Ti 75,260, 재고 73,048). TF만 75,260 → 75,270(`titanium_stored` 동점 → `titanium_collected`로 TF 승). TF가 하베스터를 일찍 더 지음(r250 42 → 48). 우리 스위치는 안 켜짐(inari는 새 덮어쓰기 없음). |
| varanger | 14-2 → 7-4 | **(a) TF 새 판** | Clankers 6-0 → 7-0 그대로, 지는 건 TF 4/4(전 5-1). TF가 r999에 하베스터를 하나 더 지음(24 대 25, `harvesters` 판정). 우리는 v47–v54 모두 24, Ti 64,430, 재고 438로 같음. `end.dump`(v55)가 이 칸을 노린 것이고 v55 TF varanger 판은 아직 없음 → 효과 미확인. |
| heimaey | 10-11 → 4-11 | **(a)+(c)** | TF 7-3 → 2-5의 앞 구간이 옛 TF(6-0)와 자리 B 중심, 뒤 구간은 새 TF와 자리 A 중심. 새 TF끼리는 1-3 → 2-3. 같은 자리·상대 리플레이는 v49 = v54(152/588 라운드). 우리 스위치 영향 없음. 그 밖에 O(1) 0-2 → 0-4, Clankers 0-3 → 0-3은 처음부터 짐. |
| hallands | 8-10 → 3-12 | **(a)+(c)** | 옛 TF 4-0이 앞 구간에만 있음. 새 TF 2-1 → 2-3. O(1)이 0-1 → 0-4(표본 섞임, 판이 5배). Clankers 1-6 → 0-3 처음부터 짐. v56(hallands A 공격 칸 지뢰, B 지뢰 목록)은 이 표본 밖. |
| tjorn | 3-18 → 0-15 | **변화 아님** | 처음부터 거의 전패. TF 0-7 → 0-6(전부 TF 센티넬 r9, 같은 패배 꼴), Clankers 0-6 → 0-2. 앞 구간 3승은 Merch·Fable의 B 자리 판. v50(tjorn 지뢰 고리)·v53(TF 자리 B)은 켜졌으나(TF tjorn B 라운드 수 434 → 266 → 554, 코어 피해 18) 결과는 같은 패. 효과는 못 봄. |

Fable·Merch·O(1)·Clankers는 같은 우리 판에서 라운드 수가 바뀌는 칸이 보인다(`signature_seq.py` 출력의 `*`): Fable heimaey A 315 승 → 439 패 → 531 승, Merch heimaey A 275 승 → 459 패, Merch tjorn A 330/355 승 → 823 패, O(1) heimaey B 742 → 889 → 477. 이 중 판 번호가 다른 칸은 우리 변경(cpu cap은 v49부터 모든 지도)과 상대 변경이 섞여 있어 갈리지 않는다(표본 2–3판). Clankers는 5개 지도 모두 같은 결과(inari·varanger만 승)라 하락과 무관하다.

## 4. 우리 변화(v49–v56)가 켜지는 지도

| 판 | 변화 | 이 5개 지도 영향 |
|---|---|---|
| v49 | `cpu.hard_us` 6000, fano A / senja B 지뢰 | 전 지도 시간 상한. TF 같은 상대 판이 v49 → v54 동일 라운드 수 → 영향 없음 |
| v50 | fano·lofoten `volt.first` 끔, tjorn 지뢰 고리 | tjorn만 (패 그대로) |
| v51 | andoya·sognefjord 착지 지뢰 | 없음 |
| v52 | gotland A | 없음 |
| v53 | fano·tjorn·lofoten TF 자리 B | tjorn만 |
| v54 | senja 벽 틈 지뢰 | 없음 |
| v55 | `end.dump`, `tl.plan` | varanger 마지막 하베스터(효과 미확인), Clankers 상대 마무리 |

inari·varanger·heimaey는 새 덮어쓰기가 없다. 해독한 한 쌍(이긴 v47/v49 대 진 v50/v53, 같은 TF 자리): 우리 쪽 하베스터 수, Ti, 재고, 건설 순서가 같고 TF 쪽만 다르다(inari 75,260 → 75,270, varanger 하베스터 24 → 25).

## 5. 다음에 할 일 (제안, 판정 아님)

- 비교는 판 번호가 아니라 **TF 새 판 시점(11-29 22:58 UTC 이후) + 같은 자리**로 한다. 상대 판 번호는 `match info`로는 안 보이므로 같은 (상대, 지도, 자리) 라운드 수 표지(`signature_seq.py`)를 변화 검출기로 쓴다.
- TF varanger 하베스터 24 대 25, inari Ti 75,260 대 75,270은 우리 꼬리(v55 `end.dump`)의 목표 그대로다. v55·v56이 TF 상대 varanger/inari 판을 받으면 이 칸부터 본다.
- tjorn은 TF·Clankers가 전부 r9 센티넬/지속 포탑으로 이기는 칸이라 지금 하락 원인이 아니다. 별도 짓기 대상.

## 명령

```
python3 -I experiments/2026-11-30-regression-check/tally.py          # 구간 x 자리 x 상대, TF 옛/새
python3 -I experiments/2026-11-30-regression-check/signature_seq.py  # (상대,지도,자리) 시간순 라운드 수·결과, * = 바뀐 곳
python3 -I experiments/2026-11-30-regression-check/tf_games.py TF heimaey hallands   # 판별 센티넬 라운드·피해
python3 -I experiments/2026-11-30-regression-check/fingerprint.py    # 상대 지표 중앙값 (fingerprint.json)
```
