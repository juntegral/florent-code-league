# v14 스위치 작동 표지 (debug.mark)

규칙: `docs/change-process.md` "스위치 작동 확인". 스위치가 유닛의 행동을 바꾸는 순간 stdout에 한 줄을 남겨, 서버 리플레이에서 그 자리를 찾는 위치 표시로 쓴다. 표지는 위치 표시일 뿐이고 판정은 장면(프레임)을 읽어서 한다.

형식: `SW <switch> r<round> u<unit id> <x>,<y> <what>`. 코드는 `bots/v14/mark.py`(스위치마다 25줄까지, 그다음 `SW <switch> capped` 한 줄, 예외는 삼킴). 설정 `debug.mark`(기본 False, `entries.MARK`)를 업로드용 진입점(main, main_armA, main_armC, c_report*, c_log*)에서 켠다. main_base, c_report_base는 표지 없음(동일성 기준).

| 스위치 | 한 줄 예 | 시점 |
|---|---|---|
| turret.hold | `SW turret.hold r12 u55 3,4 hold_start` / `hold_end` | 포탑 사격 멈춤 시작·끝 (포탑 칸) |
| line.duel2 | `SW line.duel2 r101 u298345439 5,4 duel_spike` / `duel_stop` | 대결 스파이크를 세울 때(칸 = 스파이크 칸), 14라운드 시계로 대결을 놓을 때 |
| line.duel3 | `SW line.duel3 r60 u153334590 11,2 duel_spike` | 위와 같으나 코어 시야 밖 적 스파이크에 대한 대결 |
| claim.first | `SW claim.first r14 u906681840 9,5 claim` | 새 줄 계획이 harvester 먼저 모드로 잡힐 때(칸 = 광석) |
| claim.contest | `SW claim.contest r0 u1 8,16 contest_named` | 코어가 다툼 광석을 지명할 때(칸 = 광석) |
| posture | `SW posture r0 u1 3,13 near` / `far` | 게임당 한 번, 코어 |
| volt.first | `SW volt.first r0 u1 18,3 ti_first` | 게임당 한 번, 코어, 팔 C(티타늄 먼저) |
| gate.ahead | `SW gate.ahead r141 u1 1,1 squad_held_start` / `squad_held_end` | 출발 관문이 경제 앞섬 조건으로 막히기 시작·풀릴 때 |

stdout은 stderr가 아니다: botcore의 c_report가 찍는 `V3 ...` 줄은 stderr로 가며(라운드 99, 199, ... 마다 유닛당 한 줄), 리플레이 stdout에는 들어가지 않는다.

파일: `checks.sh`(명령), `identity.txt`(표지 켠 것과 끈 것의 동일성), `capture.txt`·`capture_more.txt`(리플레이 해독에서 본 SW 줄), `cpu_solo.txt`, `lint.txt`, `turret_hold_mock.txt`.
