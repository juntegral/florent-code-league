# 묶음이 늦게 오는 까닭: senja A seed 1, 대 starter (plan.md C1의 "먼저 할 것")

`bots/v8`의 사본(lean 꺼짐 = v4d와 같은 행동)에 `squad.py` GO 가지의 기록 줄만 더해 돌렸다. 명령: `.venv/bin/fcode run bots/v8/c_log.py bots/starter maps/senja.map26 --seed 1 --tle 10 --json --replay <scratch>` (기록 줄은 `debug.log`가 켜졌을 때만 찍힌다).

- 기록(아래 발췌): 묶음 0·1·2번은 r40에 cheb 15–19에서 떠난다. r45–60에 (10–15, 10–11)에 닿는데, 여기는 우리 진영과 적 진영을 가르는 벽(senja 12–13행, x 1–21) 바로 위다(그림 `<scratch>/v8/senja_go.png`). 그 뒤 r65–95에 북쪽 6행을 따라 동쪽으로 돌아가며, cheb가 10에서 15–18로 다시 커진다. 첫 도착은 r80(0번)이다. 1·2번은 r100에도 도착하지 않았다.
- 까닭(관측, 코드): `nav.walk_bfs`는 모르는 칸을 지날 수 있다고 본다(`bots/v4d/nav.py` 머리말). 묶음 빌더는 그 벽을 본 적이 없어서 벽을 지나는 길을 짠다. 가서 벽을 보고 길을 다시 짜고(`go_inner`, path 재계산), 다른 모르는 틈으로 간다. `res blocked`는 둘이 좁은 칸에서 서로 막은 라운드다.
- 가설(시험 안 함): 지도가 대칭이므로(senja는 회전 대칭), 우리 진영에서 본 벽은 대칭 칸에도 있다. 대칭으로 모르는 칸을 채우면 첫 계획부터 동쪽 통로(x 22–25)로 간다.

```
V3CORE nv=3 va=[(14, 5), (15, 5)] ph=1 sq=[0, 1, 2] arr=[] built=0 ammo=220 volt=0 r=40 k=0 kk=0 T=116 C=51 rate=4.7 left=6 pulsers=[] workers=[0, 1, 2, 3, 4]
V3LOG r=40 id=906681840 num=0 pos=(10,7) squad GO: pos (10,6) cheb 15 goals 60 res moved
V3LOG r=40 id=370780532 num=1 pos=(8,3) squad GO: pos (9,3) cheb 18 goals 60 res moved
V3LOG r=40 id=35615129 num=2 pos=(17,3) squad GO: pos (17,2) cheb 19 goals 60 res moved
V3LOG r=45 id=906681840 num=0 pos=(11,11) squad GO: pos (10,11) cheb 10 goals 60 res moved
V3LOG r=45 id=370780532 num=1 pos=(7,7) squad GO: pos (7,6) cheb 15 goals 60 res moved
V3LOG r=45 id=35615129 num=2 pos=(15,6) squad GO: pos (16,6) cheb 15 goals 60 res moved
V3CORE nv=6 va=[(14, 5), (15, 5)] ph=1 sq=[0, 1, 2] arr=[] built=0 ammo=340 volt=0 r=50 k=0 kk=0 T=138 C=53 rate=6.7 left=19 pulsers=[] workers=[0, 1, 2, 3, 4]
V3LOG r=50 id=906681840 num=0 pos=(15,11) squad GO: pos (15,11) cheb 10 goals 58 res blocked
V3LOG r=50 id=370780532 num=1 pos=(11,7) squad GO: pos (10,7) cheb 14 goals 60 res moved
V3LOG r=50 id=35615129 num=2 pos=(15,10) squad GO: pos (15,10) cheb 11 goals 59 res blocked
V3LOG r=55 id=906681840 num=0 pos=(15,7) squad GO: pos (15,8) cheb 13 goals 58 res moved
V3LOG r=55 id=370780532 num=1 pos=(11,11) squad GO: pos (11,11) cheb 10 goals 60 res blocked
V3LOG r=55 id=35615129 num=2 pos=(12,11) squad GO: pos (12,11) cheb 10 goals 58 res blocked
V3CORE nv=6 va=[(14, 5), (15, 5)] ph=1 sq=[0, 1, 2] arr=[] built=0 ammo=420 volt=0 r=60 k=0 kk=0 T=151 C=56 rate=8.4 left=19 pulsers=[] workers=[0, 1, 2, 3, 4]
V3LOG r=60 id=906681840 num=0 pos=(19,6) squad GO: pos (18,6) cheb 15 goals 58 res moved
V3LOG r=60 id=370780532 num=1 pos=(15,11) squad GO: pos (14,11) cheb 10 goals 58 res moved
V3LOG r=60 id=35615129 num=2 pos=(9,11) squad GO: pos (10,11) cheb 10 goals 58 res moved
V3LOG r=65 id=906681840 num=0 pos=(23,6) squad GO: pos (23,6) cheb 15 goals 58 res blocked
V3LOG r=65 id=370780532 num=1 pos=(11,11) squad GO: pos (12,11) cheb 10 goals 58 res moved
V3LOG r=65 id=35615129 num=2 pos=(8,10) squad GO: pos (7,10) cheb 11 goals 58 res moved
V3CORE nv=6 va=[(14, 5), (15, 5)] ph=1 sq=[0, 1, 2] arr=[] built=0 ammo=540 volt=0 r=70 k=0 kk=0 T=241 C=57 rate=9.5 left=16 pulsers=[] workers=[0, 1, 2, 3, 4]
V3LOG r=70 id=906681840 num=0 pos=(25,9) squad GO: pos (25,8) cheb 13 goals 58 res moved
V3LOG r=70 id=370780532 num=1 pos=(7,10) squad GO: pos (7,11) cheb 11 goals 58 res moved
V3LOG r=70 id=35615129 num=2 pos=(10,7) squad GO: pos (10,8) cheb 13 goals 58 res moved
V3LOG r=75 id=906681840 num=0 pos=(25,14) squad GO: pos (25,13) cheb 8 goals 58 res moved
V3LOG r=75 id=370780532 num=1 pos=(10,8) squad GO: pos (10,9) cheb 12 goals 58 res moved
V3LOG r=75 id=35615129 num=2 pos=(14,6) squad GO: pos (13,6) cheb 15 goals 58 res moved
V3CORE nv=6 va=[(14, 5), (15, 5)] ph=1 sq=[0, 1, 2] arr=[0] built=0 ammo=620 volt=0 r=80 k=0 kk=0 T=266 C=59 rate=10.2 left=12 pulsers=[] workers=[0, 1, 2, 3, 4]
V3LOG r=80 id=370780532 num=1 pos=(13,6) squad GO: pos (12,6) cheb 15 goals 58 res moved
V3LOG r=80 id=35615129 num=2 pos=(19,6) squad GO: pos (18,6) cheb 15 goals 58 res moved
V3LOG r=85 id=370780532 num=1 pos=(18,6) squad GO: pos (17,6) cheb 15 goals 58 res moved
V3LOG r=85 id=35615129 num=2 pos=(24,6) squad GO: pos (23,6) cheb 15 goals 58 res moved
V3CORE nv=6 va=[(14, 5), (15, 5)] ph=1 sq=[0, 1, 2] arr=[0] built=0 ammo=700 volt=0 r=90 k=0 kk=0 T=436 C=59 rate=12.5 left=10 pulsers=[] workers=[0, 1, 2, 3, 4]
V3LOG r=90 id=370780532 num=1 pos=(23,6) squad GO: pos (22,6) cheb 15 goals 58 res moved
V3LOG r=90 id=35615129 num=2 pos=(24,6) squad GO: pos (25,6) cheb 15 goals 58 res moved
V3LOG r=95 id=370780532 num=1 pos=(23,5) squad GO: pos (23,6) cheb 15 goals 58 res moved
V3LOG r=95 id=35615129 num=2 pos=(25,8) squad GO: pos (25,7) cheb 14 goals 58 res moved
V3CORE nv=6 va=[(14, 5), (15, 5)] ph=2 sq=[0, 1, 2] arr=[0] built=0 ammo=820 volt=0 r=100 k=0 kk=0 T=656 C=59 rate=14.6 left=10 pulsers=[] workers=[0, 1, 2, 3, 4]
V3LOG r=100 id=370780532 num=1 pos=(22,3) squad GO: pos (21,3) cheb 18 goals 58 res moved
V3LOG r=100 id=35615129 num=2 pos=(25,13) squad GO: pos (25,12) cheb 9 goals 58 res moved
```
