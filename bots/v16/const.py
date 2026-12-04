"""v16 constants: tile and building codes, directions, store slots. No map data (docs/build-v16-2026-12-02.md 2)."""
from fcode import Direction, EntityType, Environment, GameConstants as _GC

# environment codes (mem.env)
E_UNK, E_EMPTY, E_WALL, E_TI, E_VOLT, E_VOID = 0, 1, 2, 3, 4, 5
ENV_CODE = {Environment.EMPTY: E_EMPTY, Environment.WALL: E_WALL, Environment.ORE_TITANIUM: E_TI,
            Environment.ORE_VOLTIUM: E_VOLT, Environment.VOID: E_VOID}

# building codes (mem.bk)
K_NONE, K_CORE, K_CONV, K_SPLIT, K_HARV, K_BAR, K_MINE, K_SPIKE, K_SENT, K_GUN, K_LAU = range(11)
KIND_CODE = {EntityType.CORE: K_CORE, EntityType.CONVEYOR: K_CONV, EntityType.SPLITTER: K_SPLIT,
             EntityType.HARVESTER: K_HARV, EntityType.BARRIER: K_BAR, EntityType.MINE: K_MINE,
             EntityType.SPIKE: K_SPIKE, EntityType.SENTINEL: K_SENT, EntityType.GUNNER: K_GUN,
             EntityType.LAUNCHER: K_LAU}
TURRETS = (K_SPIKE, K_SENT, K_GUN, K_LAU)
WALKABLE_B = (K_NONE, K_CONV, K_SPLIT)

# teams (mem.bt)
T_NONE, T_OWN, T_ENEMY = 0, 1, 2

# cardinal directions: index 0..3 = N, E, S, W
CARD = (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST)
CD = ((0, -1), (1, 0), (0, 1), (-1, 0))
OPP = (2, 3, 0, 1)
D8 = ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1))

# A harvester gives one stack every HARV_EVERY rounds (docs/florent-docs.md 1223, R-HAR-02, probe P22) and a conveyor moves
# one stack a round, so one line into a core inlet carries the stacks of LINE_CAP harvesters; more only queue.
HARV_EVERY = 4
LINE_CAP = HARV_EVERY

# stances (team-wide, computed by the core; docs/build-v16-2026-12-02.md 3)
OPEN, EXPAND, DEFEND, SIEGE, RACE = 0, 1, 2, 3, 4
STANCE_NAME = ("OPEN", "EXPAND", "DEFEND", "SIEGE", "RACE")

# store slots
S_STANCE = 0      # stance(3) | since(10) <<3 | home_threat(1) <<13
S_SPAWN = 1       # count(8) | round(10) <<8
S_ECORE = 2       # valid(1) | x(6) <<1 | y(6) <<7
S_THREAT0 = 3     # 3..7: threat words kind(3) | x(6)<<3 | y(6)<<9 | round(10)<<15 | dir(2)<<25
N_THREAT = 5
S_CLAIM0 = 8      # 8..15: claim words valid(1) | x(6)<<1 | y(6)<<7 | round(10)<<13 | job(3)<<23 | ore hint(6)<<26 (heartbeat too)
N_CLAIM = 8

# threat kinds
TH_BOT, TH_SPIKE, TH_TURRET, TH_WALL, TH_LINE, TH_HARV = 1, 2, 3, 4, 5, 6
TH_SENTRY = 7     # not a threat: a builder asks the core for a sentry posted at (x, y) (ledger.sentry_pays)

# claim jobs
J_ORE, J_FIX, J_DEF, J_SIEGE, J_MINE, J_HEAL, J_PULSE = 1, 2, 3, 4, 5, 6, 7

# the 8 directions in D8 order (turret facings)
DIR8 = (Direction.NORTH, Direction.NORTHEAST, Direction.EAST, Direction.SOUTHEAST, Direction.SOUTH,
        Direction.SOUTHWEST, Direction.WEST, Direction.NORTHWEST)

# ammo for one counter-sentinel's kill of an unhealed enemy sentinel: ceil(40 HP / 18) = 3 shots of 10 (fcode
# GameConstants; docs/florent-docs.md 1078). defense.counter_sentinel needs it in hand; turret.py keeps it once an enemy
# has been at our home (stance contact bit).
COUNTER_AMMO = -(-_GC.SENTINEL_MAX_HP // _GC.SENTINEL_DAMAGE) * _GC.SENTINEL_AMMO_COST
# rounds between two strikes of a spike: a target a builder could not act on waits this long (defense s_defend)
SPIKE_STRIKE = _GC.SPIKE_FIRE_COOLDOWN
