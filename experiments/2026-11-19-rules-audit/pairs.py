"""Interaction relations between rule elements, read from docs/florent-docs.md (doc line) and the probes.
A line: "A|B|status|doc lines|strategy|note". A and B may be sets "{X,Y}" (expanded to every combination).
status: S stated in the rulebook | A ambiguous or self-contradictory in the rulebook | N not stated (seen in the engine or still unknown)
strategy: Y the relation bears on a strategy or bot decision, N it does not (bookkeeping, cosmetic, or redundant)."""
ELEMENTS = {
 "entity":   ["CORE", "BOT", "GUN", "SEN", "LAU", "SPK", "CNV", "SPL", "HAR", "BAR", "MIN"],
 "terrain":  ["T_EMPTY", "T_WALL", "T_ORE_TI", "T_ORE_V", "T_VOID"],
 "resource": ["R_TI", "R_VOLT", "R_AMMO", "R_STACK"],
 "action":   ["A_MOVE", "A_BUILD", "A_ATTACK", "A_HEAL", "A_DESTROY", "A_SELFD", "A_SPAWN", "A_CONVERT", "A_FIRE", "A_ROTATE", "A_LAUNCH"],
 "system":   ["S_SCALE", "S_ACD", "S_MCD", "S_VISION", "S_STORE", "S_ORDER", "S_CAP", "S_CPU", "S_EXC", "S_WINCORE", "S_TIEBREAK", "S_PASSIVE", "S_MAP"],
}
UNITS = "{CORE,BOT,GUN,SEN,LAU,SPK}"
REL = """
CORE|BOT|S|903,913|Y|core spawns bots on the ring around its footprint
CORE|BOT|S|982|Y|core footprint is impassable, also for its own bots
CORE|BOT|S|1016,1028|Y|bots attack the enemy core (2) and heal their own (4)
CORE|BOT|A|913|Y|"active in the same round" vs first run the next round (g1)
CORE|{GUN,SEN}|S|1082,1092|Y|ammo turrets damage the core
CORE|SPK|S|1125|Y|a spike can neither touch nor hit an enemy core
CORE|LAU|S|1125|Y|a launcher may stand beside an enemy core; bots land on its ring (g4)
CORE|CNV|S|1157|Y|conveyor chains deliver into the core
CORE|CNV|A|1693|Y|resources pushed into the opposing core: who is credited is not stated (not probed)
CORE|HAR|A|1223|Y|harvester beside the core: direct delivery not stated (g1: yes, orthogonal only)
CORE|MIN|S|1280|Y|a bot spawned onto an enemy mine sets it off
CORE|SPL|N|-|N|splitter output into a core (not stated, not probed)
BOT|BOT|S|976|Y|bots block each other
BOT|BOT|S|1028|N|a bot heals a friendly bot
BOT|BOT|S|1016|Y|builder attack damages buildings only, never bots (g2)
BOT|GUN|S|1082|Y|gunner ray stops at and damages a bot
BOT|SEN|A|1092|Y|"never blocked by units": whether units on the line are hit is not stated (g3: only the target tile)
BOT|LAU|S|1100,1102|Y|launcher throws bots of either team
BOT|SPK|S|1121|Y|spike hits enemy bots around it (bot before building)
BOT|{CNV,SPL}|S|968,970|Y|bots walk on conveyors and splitters of either team
BOT|{HAR,BAR,GUN,SEN,LAU,SPK}|S|978-984|Y|these buildings block walking
BOT|MIN|S|1274-1286|Y|enemy mine kills, own mine is safe, both walkable
BOT|CNV|N|-|Y|a conveyor (and only a conveyor) can be built under a bot of either team (g2)
BOT|{GUN,SEN,LAU,SPK,CNV,SPL,HAR,BAR,MIN}|S|1004,1016,1028,1040|Y|a bot builds, attacks, heals and destroys this building type
GUN|{GUN,SEN,LAU,SPK,CNV,SPL,HAR,BAR}|S|1082|Y|gunner ray stops at the first building and damages it
GUN|CNV|N|-|Y|a gunner damages its own team's building on the line (g3)
GUN|MIN|N|-|N|whether a mine blocks or is targetable by a gunner (not stated, not probed)
SEN|{GUN,SEN,LAU,SPK,CNV,SPL,HAR,BAR}|S|1092|Y|sentinel damages buildings on its line, never blocked
SEN|BAR|N|-|Y|only the target tile is hit; an own building is damaged if targeted (g3, g7)
SEN|MIN|N|-|N|sentinel against a mine (not stated, not probed)
SPK|{GUN,SEN,LAU,SPK,CNV,SPL,HAR,BAR}|S|1121|Y|spike hits an enemy building on each surrounding tile without an enemy bot
SPK|MIN|N|-|Y|a spike strike clears enemy mines around it (operator probe)
LAU|MIN|S|1104,1280|Y|a bot thrown onto an enemy mine sets it off (g4)
LAU|{CNV,SPL}|S|1100|N|a throw may land on a bot-passable building tile (g4)
HAR|CNV|S|1223,1167|Y|a harvester puts a stack into an adjacent conveyor
HAR|CNV|A|1693|Y|an enemy conveyor beside a harvester receives its stacks; the share is not stated (g6: half)
HAR|SPL|A|1179,1223|N|a splitter accepts from the back only: a harvester must sit behind it (implied, not probed)
HAR|{GUN,SEN,LAU,SPK}|S|1070,1693|N|turrets accept no resources
HAR|BAR|N|-|N|a non-accepting neighbour does not consume output (operator m5)
HAR|HAR|N|-|N|harvester beside harvester (not stated, not probed)
CNV|CNV|S|1167|Y|a conveyor accepts from its three non-output sides, one stack per round
CNV|SPL|S|1179-1183|N|splitter accepts from the back and rotates three outputs
SPL|SPL|S|1179|N|splitter into splitter
CNV|{GUN,SEN,LAU,SPK}|S|1070|N|turrets accept nothing from conveyors
CNV|MIN|S|1691|Y|a mine needs an empty tile: none on a conveyor (operator m5, g9)
BOT|{T_EMPTY,T_ORE_TI,T_ORE_V}|S|964-966|Y|passable terrain
BOT|T_WALL|S|974|Y|walls block walking
BOT|T_VOID|S|831,839|Y|nobody walks or stands on void
HAR|{T_ORE_TI,T_ORE_V}|S|1215,1227|Y|harvester only on ore; the ore decides the product
BAR|T_WALL|S|1261|N|no barrier on a wall
{BAR,CNV,MIN}|{T_ORE_TI,T_ORE_V}|N|-|Y|other cheap buildings may occupy an ore tile and deny the harvester (operator m5, g1)
{GUN,SEN,LAU,SPK,SPL}|{T_ORE_TI,T_ORE_V}|N|-|N|turrets and splitters may also stand on ore (g1)
GUN|T_WALL|S|1082|Y|walls block the gunner ray
SEN|T_WALL|S|1092|Y|walls do not block the sentinel
{GUN,SEN}|T_VOID|S|843|Y|shots cross the pit when in range (g8)
LAU|T_VOID|S|833-835|Y|throw over a pit of at most 2; wider and the bot is lost (g5)
{SPK,CORE,CNV}|T_VOID|S|841|N|nothing touches across the pit
LAU|T_WALL|N|-|N|throwing over walls (not stated, not probed)
MIN|T_EMPTY|S|1691|N|a mine goes on an empty tile
A_BUILD|T_WALL|S|1682|N|walls block building
A_BUILD|T_VOID|S|839|N|nothing is built on void
S_VISION|T_WALL|A|819|Y|"blocks line-of-sight", yet sensing sees through walls (g2)
S_VISION|T_VOID|S|843|N|vision crosses the pit
S_VISION|BAR|A|1259|N|"Blocks LOS: Yes": effect on sensing undefined (not probed)
S_VISION|HAR|A|1219|N|"Blocks LOS: No": same (not probed)
S_VISION|MIN|A|1278|Y|hidden from sensing, but can_fire / can_build_* reveal it (g9)
S_VISION|UNITS|S|897,958,1080,1090,1100,1119|Y|vision radius per unit type
S_VISION|S_STORE|S|342,1444|Y|units share what they see only through the store
S_VISION|A_FIRE|S|1370,1430|N|turret attack radius equals vision; hypothetical checks count only seen tiles
S_VISION|S_EXC|N|-|Y|asking about an unseen tile raises GameError (operator m13)
R_TI|{BOT,GUN,SEN,LAU,SPK,CNV,SPL,HAR,BAR,MIN}|S|1304,1366-1376|Y|titanium pays the base cost
R_TI|A_ATTACK|S|1016|Y|2 Ti per hit
R_TI|A_HEAL|S|1028|Y|1 Ti per heal
R_TI|A_ROTATE|S|1147|N|10 Ti per rotation
R_TI|A_DESTROY|S|1040|N|destroy is free
R_TI|A_SPAWN|S|913|Y|spawning costs titanium
R_TI|A_BUILD|S|1549|Y|building needs enough titanium
R_TI|S_PASSIVE|S|1326|Y|10 Ti every 4 rounds
R_TI|R_STACK|S|1683|Y|stacks in transit are separate from the balance until delivered
R_TI|S_TIEBREAK|S|813|Y|collected, then stored titanium decide a full-length game
R_TI|R_AMMO|S|917|N|titanium cannot be converted
R_TI|S_SCALE|S|1391|Y|effective cost = base x scale
R_TI|S_ORDER|S|870|Y|a balance change is visible to the next unit in the same round
R_VOLT|R_AMMO|S|917|Y|1 voltium gives 2 ammo
R_VOLT|HAR|S|1215|Y|voltium comes only from harvesters on voltium ore
R_VOLT|CORE|S|917|Y|only the core converts
R_VOLT|A_CONVERT|S|927|Y|amount = voltium spent
R_VOLT|R_STACK|S|1320|Y|voltium travels in stacks like titanium
R_VOLT|S_TIEBREAK|N|-|Y|a voltium harvester counts in "most harvesters"; voltium is not "collected" (g3)
R_AMMO|{GUN,SEN}|S|1070|Y|4 and 10 ammo per shot from the shared pool
R_AMMO|{LAU,SPK}|S|1070|N|no ammo needed
R_AMMO|A_CONVERT|S|929-933|Y|once per team per turn, usable at once, no cooldown
R_AMMO|A_FIRE|N|-|Y|a sentinel may fire at an empty tile and still spends ammo (g3)
R_STACK|{CNV,SPL,HAR,CORE}|S|1159,1181,1223|Y|a stack of 10 moves building to building
R_STACK|A_DESTROY|A|1204|Y|"returns resources in transit" vs no refund (g2, operator m5)
R_STACK|S_ORDER|S|1693|N|distribution happens once at the end of the round
A_MOVE|S_MCD|S|958,990|Y|a move sets the move cooldown
A_MOVE|S_ACD|S|990,1440|Y|a move blocks that round's action and the reverse
A_MOVE|MIN|S|1286|N|a bot dying on a mine in its own move ends its turn
{A_BUILD,A_ATTACK,A_HEAL}|S_ACD|S|1004,1711|Y|one cooldown-gated action per round
A_DESTROY|S_ACD|S|1040|Y|destroy uses no cooldown
A_SPAWN|S_ACD|S|1809|Y|a spawn costs the core's action cooldown
A_CONVERT|S_ACD|S|933|Y|conversion never costs a spawn
A_FIRE|S_ACD|S|1080,1090,1119|Y|reload 1, 2, 4 rounds
A_ROTATE|S_ACD|S|1147|N|rotation takes the gunner's action
A_LAUNCH|S_ACD|S|1100|Y|launcher reload 1
A_LAUNCH|S_ORDER|N|-|Y|a thrown bot keeps its turn: it acts the same round if it runs after the launcher (g4)
{A_BUILD,A_DESTROY,A_SELFD,A_SPAWN}|S_SCALE|S|1334|Y|building raises the scale, destruction lowers it again
{A_BUILD,A_SPAWN}|S_CAP|S|866|Y|turret builds and spawns fail at the cap
A_SELFD|S_CAP|S|1052|N|self-destruct frees a cap slot
A_ROTATE|GUN|S|1147|N|only the gunner rotates
A_ATTACK|BAR|N|-|N|a builder attack also damages its own team's building (g2)
A_HEAL|CORE|N|-|N|can_heal is false on a full-health core (operator probe)
A_DESTROY|{GUN,SEN,LAU,SPK}|S|1040|Y|a bot may destroy its own turrets (scale and cap go back)
A_DESTROY|HAR|S|1040,1223|Y|destroy and rebuild: every rebuild gives an immediate stack
A_FIRE|LAU|N|-|Y|can_fire on a launcher raises GameError instead of returning false (g4)
A_FIRE|GUN|S|1072|N|facing set at build time, forward ray
A_FIRE|SEN|S|1072|Y|fixed facing for life
S_SCALE|{BOT,GUN,SEN}|S|1334|Y|+20% each
S_SCALE|{LAU,SPK}|S|1334|Y|+10% each
S_SCALE|HAR|S|1334|Y|+5% each
S_SCALE|{CNV,SPL,BAR,MIN}|S|1334,1395|Y|+1% each
S_SCALE|A_BUILD|A|1334,1688,1337,1755|Y|team-wide vs "of that category"; 1.0 vs percentage (g1: team-wide, 100.0)
S_SCALE|A_ATTACK|N|-|N|action costs are not scaled (g2: 2 Ti at 162%)
S_STORE|S_ORDER|S|1593|Y|writes are visible from the next round
S_STORE|S_ORDER|N|-|Y|two writes to one slot in a round: the later unit wins (operator m5)
S_STORE|UNITS|S|1444|Y|every unit reads and writes the 16 slots
S_STORE|S_EXC|A|1589|Y|"any non-negative integer" vs u32: 2^32 raises OverflowError, not GameError (operator m5)
S_ORDER|UNITS|S|870|Y|units run in spawn order, the core first
S_CAP|UNITS|S|866|Y|all units count toward 50
S_CAP|{HAR,MIN}|S|1215,1276|N|buildings that are not units do not count
S_CPU|UNITS|S|858,874|Y|every unit has its own 10 ms
S_CPU|{CNV,HAR}|S|1157,1215|N|infrastructure uses no CPU
S_CPU|S_EXC|S|878|Y|a time cut costs one round, an exception costs the unit
S_CPU|S_EXC|N|-|Y|a time cut is not catchable with except Exception (operator m13)
S_EXC|{BOT,GUN,SEN,LAU,SPK}|S|878|Y|an uncaught exception removes the unit for good
S_EXC|CORE|A|878|Y|"removes that unit": for the core the game ends as a loss (g10)
S_EXC|S_WINCORE|N|-|Y|same: core_destroyed is reported after a core exception (g10)
S_WINCORE|CORE|S|811|Y|destroying the enemy core wins at once
S_WINCORE|S_TIEBREAK|S|813|Y|tiebreakers apply only if both cores stand at round 1000
S_TIEBREAK|HAR|A|813|Y|"most harvesters": which harvesters count is not stated (g2, g3: all of them)
S_TIEBREAK|S_PASSIVE|A|21,1676|Y|"collected" vs "delivered to core": passive income is not counted (g1)
S_MAP|T_VOID|A|817,829,1462|Y|a pit widens the map past the documented 30 (pool: 44 wide; g5 16 -> 18)
S_MAP|T_ORE_V|S|1320|Y|voltium ore is rare and near the middle
S_MAP|CORE|S|825,829|Y|symmetric starts, one island each on pit maps
S_ACD|S_MCD|S|1440|Y|the two cooldowns are separate values that block each other per round
S_PASSIVE|S_ORDER|N|-|N|passive income arrives at rounds divisible by 4 (g1)
"""
