## 전체(해독 불가 포함) 판수
v32 서버 판 161 (래더 56, 정찰표 105). 해독 대상(읽을 수 있는 맵, 따로 둔 판 아님) 132, 나머지 29는 채점·판정 맵 또는 따로 둔 판이라 승패만 센다.
전체 승패: 승 115 패 46. 해독 대상 승 99 패 33.

## 상대별 승-패 (v32, 전체 판; 해독 불가 판 포함)
|상대|승|패|
|---|---|---|
|The Flotte Experience|8|6|
|Coreflood|2|5|
|AlphaDuck|2|5|
|O(1)|3|4|
|kladde chatte tville (och oss)|10|4|
|Juusto|10|4|
|jazz 2|4|3|
|Sheeesh---|4|3|
|Focalground|4|3|
|Cookie SE|5|2|
|Torsko|5|2|
|Big O|5|2|
|Chikibamboy|5|2|
|Lorem Ipsum|6|1|
|Askar City|14|0|
|DAO|7|0|
|StinkyBinky|7|0|
|5m|7|0|
|HTTP 418|7|0|

## 진 판 승리 조건
 {'core_destroyed': 13, 'harvesters': 1, 'titanium_collected': 19}  (이긴 판: {'core_destroyed': 79, 'titanium_collected': 20} )

## 메커니즘 묶음 (해독한 진 판)
|묶음|판|r150 우리/적(중앙)|r500 우리/적|최종 Ti 우리/적(중앙)|첫 끊김 r|끊김 까닭|빌더 죽음 까닭 합|가시 설치/원정|
|---|---|---|---|---|---|---|---|---|
|A1 core_destroyed, no/late defence|10|1/3|2/11|310/1940|48|{'spike': 3, 'builder': 1}|{'spike': 7, 'turret': 10}|3/1|
|A2 core_destroyed, defence present|3|2/5|None/None|760/1760|93|{'core_destroyed': 1, 'spike': 2}|{'spike': 2, 'turret': 2}|3/2|
|B1 tiebreak, Ti <=35%% of opp|16|0/2|0/2|400/6560|64|{'spike': 11, 'builder': 1}|{'no_damage(pit/self)': 6, 'spike': 63, 'mine': 5, 'turret': 3}|10/6|
|B2 tiebreak, Ti >35%% of opp|3|7/5|7/8|14250/18320|None|{}|{'no_damage(pit/self)': 3, 'spike': 4, 'unknown': 1}|2/2|
|C other (harvesters)|1|2/3|1/1|3600/3600|None|{}|{'spike': 12}|37/35|

이긴 판 비교(중앙): r150 우리/적 3/1, 최종 Ti 1720/710, 첫 끊김 r 37, 끊김 까닭 {'spike': 20, 'builder': 6, 'turret': 1}, 빌더 죽음 {'no_damage(pit/self)': 56, 'spike': 24, 'mine': 3, 'turret': 6}, 가시 6/원정 5

## 진 판 목록
|상대|맵|종류|조건|r|r150 우/적|r500 우/적|Ti 우/적|첫끊김|묶음|
|---|---|---|---|---|---|---|---|---|---|
|AlphaDuck|fano|unrated|core_destroyed|271|0/3|None/None|0/2020|16 spike|A1|
|AlphaDuck|hallands|unrated|core_destroyed|352|1/2|None/None|40/2010|48 spike|A1|
|AlphaDuck|heimaey|unrated|core_destroyed|202|0/5|None/None|160/1870|81 builder|A1|
|Chikibamboy|dovre|unrated|core_destroyed|339|4/2|None/None|1920/1940|None None|A1|
|Chikibamboy|tjorn|unrated|core_destroyed|247|2/3|None/None|880/1490|None None|A1|
|Cookie SE|senja|unrated|core_destroyed|476|0/4|None/None|90/3330|30 spike|A1|
|Coreflood|senja|unrated|core_destroyed|91|None/None|None/None|0/480|None None|A1|
|Coreflood|heimaey|unrated|core_destroyed|162|1/7|None/None|360/1410|None None|A1|
|Lorem Ipsum|dovre|unrated|core_destroyed|858|3/6|2/11|4260/10870|None None|A1|
|O(1)|tjorn|unrated|core_destroyed|362|4/1|None/None|310/1180|None None|A1|
|AlphaDuck|senja|unrated|core_destroyed|210|2/5|None/None|760/2310|25 spike|A2|
|O(1)|senja|unrated|core_destroyed|180|0/5|None/None|620/1760|93 spike|A2|
|The Flotte Experience|senja|unrated|core_destroyed|117|None/None|None/None|990/950|116 core_destroyed|A2|
|AlphaDuck|tjorn|unrated|titanium_collected|1000|0/1|0/0|0/3390|57 spike|B1|
|Coreflood|hallands|unrated|titanium_collected|1000|0/2|0/3|990/9350|117 spike|B1|
|Coreflood|dovre|unrated|titanium_collected|1000|2/3|1/7|3830/11870|75 spike|B1|
|Juusto|dovre|unrated|titanium_collected|1000|2/6|2/9|4970/18040|None None|B1|
|Juusto|dovre|ladder|titanium_collected|1000|2/6|2/9|4970/18040|None None|B1|
|O(1)|dovre|unrated|titanium_collected|1000|0/0|0/4|420/7640|64 spike|B1|
|O(1)|hallands|unrated|titanium_collected|1000|0/0|0/0|80/6200|None None|B1|
|Sheeesh---|heimaey|ladder|titanium_collected|1000|0/6|0/0|400/1820|66 spike|B1|
|The Flotte Experience|tjorn|ladder|titanium_collected|1000|2/1|0/1|690/2460|None None|B1|
|The Flotte Experience|dovre|ladder|titanium_collected|1000|1/2|0/3|900/7310|118 builder|B1|
|Torsko|hallands|unrated|titanium_collected|1000|0/1|0/2|380/6560|84 spike|B1|
|jazz 2|fano|unrated|titanium_collected|1000|0/2|0/2|70/5440|18 spike|B1|
|jazz 2|senja|unrated|titanium_collected|1000|0/4|0/4|380/12200|38 spike|B1|
|jazz 2|dovre|unrated|titanium_collected|1000|0/2|0/2|310/5030|60 spike|B1|
|kladde chatte tville (och oss)|fano|unrated|titanium_collected|1000|0/3|0/0|350/2070|27 spike|B1|
|kladde chatte tville (och oss)|senja|ladder|titanium_collected|1000|0/8|0/0|40/3560|21 spike|B1|
|Coreflood|oresund|unrated|titanium_collected|1000|8/8|8/8|25080/25100|None None|B2|
|Sheeesh---|dovre|ladder|titanium_collected|1000|0/0|0/0|480/670|None None|B2|
|Torsko|senja|unrated|titanium_collected|1000|7/5|7/9|14250/18320|None None|B2|
|Cookie SE|dovre|unrated|harvesters|1000|2/3|1/1|3600/3600|None None|C |
