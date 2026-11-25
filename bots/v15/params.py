"""v15 params: every switch and constant of the bot in one file (docs/architecture-v15.md 5, 12; the form follows the
winning team's params.h: one entry, and right above it what it is, why, its source and its status).

Each entry is `_p(name, value, status)` (a setting the old nested cfg carries, name = "<section>.<key>") or
`NAME = _c("NAME", value, status)` (a module-level constant, review F15). The comment block above every entry has four
parts: what it does (first line), 왜 (why), 출처 (selection argument section, card id, rules register id, decision entry),
상태 (status):
  default    in the base bot and settled (a server verdict, a rule fact or a definition);
  switch     a behaviour switch whose verdict is not settled (on or off in the base);
  undecided  a constant with no recorded basis: find the basis before touching it.
Entries are grouped by their owner decision (architecture 12, F1: one owner module per switch; the other modules reach
it only through the owner's question functions or a declared store slot). `_g(owner)` names the group; the owner is
the v15 module the architecture's tables (3.3, 4.3, 12 F2) assign. tools/params_lint.py lists who reads each key today
(report only; it becomes the owner-rule check in step 3).

The values are SHIP3's (v13's upload entry = v14 main_base.py): entries.SHIP3 = {}. as_cfg(*sets) gives the nested dict
that bots/v14 config.merged(entries.plus(...)) gives for the same entry (experiments/2026-11-22-v15-step12/params_eq.py
checks every entry of bots/v14). The history of how SHIP3 was layered (DEFAULT all off, then V4D, BASE, SHIP, SHIP2,
DUEL3: bots/v14/entries.py) is in each entry's 출처 line."""
from fcode import Direction, EntityType

from mapmem import K_CONV, K_HARV, K_SPLIT

DEFAULT, SWITCH, UNDECIDED = "default", "switch", "undecided"
STATUSES = (DEFAULT, SWITCH, UNDECIDED)

P = {}         # setting name -> SHIP3 value (the keys of the old nested cfg)
CONST = {}     # constant name -> value (module-level constants)
STATUS = {}    # name -> status
OWNER = {}     # name -> owner module
_G = [None]    # the current group while this file is read (import time only)

# the section/key order of bots/v14/config.py DEFAULT, kept so that as_cfg's dict iterates as merged's did
CFG_LAYOUT = (
    ("bots", ("n_open", "n_max", "respawn", "spawn_gap", "reserve_ti", "cull_idle", "idle_rounds", "eco_n_max",
              "eco_more_from", "eco_n_open")),
    ("open", ("launcher", "home_spikes")),
    ("econ", ("ti_harvesters_early", "ti_harvesters_max", "max_chain", "max_chain_far", "build_order",
              "expand_after_strike", "claim_enemy_side", "far_ore", "claim_only_min_ti", "assign_timeout", "line_cap",
              "voltium")),
    ("volt", ("harvesters", "max_chain", "first")),
    ("mines", ("detect", "clear", "lay_home", "lay_lane")),
    ("strike", ("mode", "squad", "guns", "depart_volt", "fire_volt", "fire_ti", "ring_min", "ring_max", "avoid_spike",
                "hold_fire", "reinforce", "rally_dist", "arrive_wait", "hold_max", "retry_gap", "home_keep",
                "reburst_shots", "depart")),
    ("defense", ("heal", "heal_radius", "threat_r2", "alarm_r2", "alarm_hold", "anti_turret", "turret_r2",
                 "ammo_reserve", "max_gunners", "retire_gunner", "spike_cost", "turret_line_cost", "sentinel_first")),
    ("sweep", ("on", "min_ti")),
    ("eco_mode", ("script", "pulse", "pulsers", "keep_ti", "start_slack")),
    ("late", ("pulse_from", "pulse_keep_ti", "pulsers", "tiebreak_harvesters_at")),
    ("c3", ("narrow", "age")),
    ("spike", ("home_clear", "home_r", "reach", "reserve", "guard_rounds", "forward", "forward_min",
               "forward_per_builder", "forward_gap", "forward_nums")),
    ("eco", ("v4_script_only", "stale", "yield", "conv_first", "stand", "end_tb", "step_off", "generic_keep_ti",
             "generic_start_slack")),
    ("explore", ("grid",)),
    ("cpu", ("soft_us",)),
    ("rng", ("ties", "seed", "yield")),
    ("debug", ("report", "log", "defx", "mark", "placebo_from", "threat_check")),
    ("home", ("sense", "replace")),
    ("line", ("heal", "rebuild", "duel.in_vision", "duel.out_vision", "duel.guard", "hold", "relay")),
    ("ring", ("hold", "hold2", "corners")),
    ("gate", ("reserve", "flow", "reserve2", "recall", "clock", "ahead")),
    ("salvo", ("first4", "reserve")),
    ("spawn", ("safe",)),
    ("turret", ("verify", "hold")),
    ("chain", ("avoid", "duel_pay", "ring", "path")),
    ("raid", ("dry", "keep")),
    ("claim", ("first", "contest", "assign")),
    ("posture", ("split", "near_d")),
)


def _g(owner):
    _G[0] = owner


def _p(name, value, status):
    if name in P or name in CONST or status not in STATUSES:
        raise ValueError(name)
    P[name] = value
    STATUS[name] = status
    OWNER[name] = _G[0]


def _c(name, value, status):
    if name in P or name in CONST or status not in STATUSES:
        raise ValueError(name)
    CONST[name] = value
    STATUS[name] = status
    OWNER[name] = _G[0]
    return value


# =====================================================================================================================
# run: the turn, the exception guard, the CPU budget, the decision log (run_player, run_budget, run_dlog)
# =====================================================================================================================
_g("run")

# cpu.soft_us — a turn that has used this much CPU (us) skips the costly replans (architecture 1.5: builder.py:428,
#   :955, :1197 at the full value; builder.py:1288, :1317, spikes.py:185, :343, squad.py:133 at half).
#   왜: the server cuts a unit's turn at 10 ms (docs/florent-docs.md "CPU time limit", R-CPU-01); the local machine is
#   not the server's. 출처: docs/strategy-v2.md 다-9 and docs/design-v0.md 다-6 (a design value, no count behind 5000).
#   The identity test fixes it at 0 and 10^9 in both bots (architecture 12 F4).
#   상태: undecided (work-count budget instead of time is architecture 8 step 6).
_p("cpu.soft_us", 5000, UNDECIDED)
# rng.seed — what seeds a builder's tie-break generator (random_step's shuffle, chain_bfs ties): id = its unit id (v14);
#   spawn = map width, height, its birth tile and birth round (architecture 6; entries.SHIP3D).
#   왜: the unit id is set by the match seed and by both teams' spawn order (R-CORE-08, P37), so with id the same game
#   against the same opponent differs from round 1-9 across match seeds (experiments/2026-11-22-rng-test, tests 1-2);
#   a server pair cannot then show what one switch did. What the builder knows at birth is ours alone until our play
#   differs. 출처: architecture 1.4, 6, 12 item 5; rng-test report (c_diag_seed). 상태: switch (id in SHIP3, spawn in
#   SHIP3D; the seeding step's tests: experiments/2026-11-25-v15-step45).
_p("rng.seed", "id", SWITCH)
# rng.yield — two of my builders facing each other on a walk: id = the higher unit id waits (v14 builder.py:476);
#   tile = the one on the higher tile index y * W + x waits (both see both tiles).
#   왜: the other place a v14 builder reads its own id (rng-test test 2: with only the seed changed, games still differ
#   at rounds 3-28 across match seeds; with this too they do not). 출처: architecture 6 (가); rng-test c_diag_noyield.
#   상태: switch (id in SHIP3, tile in SHIP3D).
_p("rng.yield", "id", SWITCH)
# debug.report — V3 summary lines on stderr (CPU, errors, stats) every 100 rounds per unit (botcore.account).
#   왜: local safety checks (time, exceptions). stderr is not in the replay. 출처: docs/design-v0.md:197, docs/selection-
#   argument-2.md:302. 상태: default (diagnosis only; off in every upload entry).
_p("debug.report", False, DEFAULT)
# debug.log — V3LOG event lines on stderr (scene reading of local games).
#   왜: local behaviour scenes (docs/change-process.md "스위치 작동 확인"). 출처: docs/selection-argument-2.md:302.
#   상태: default (diagnosis only).
_p("debug.log", False, DEFAULT)
# debug.defx — the v12 diagnosis-1 events of defend.py (with debug.log only).
#   왜: experiments/2026-11-21-v12-local diagnosis 1. 출처: bots/v12/defend.py docstring. 상태: default (diagnosis only).
_p("debug.defx", False, DEFAULT)
# debug.mark — the decision log: one `DL <decision> <method> r<round> <unit> u<id> <x>,<y> <chosen>` stdout line and one
#   indicator dot (colour = DL_COLOURS[(decision, method)]) at the moment a non-base method changes what a unit does
#   (run_dlog.py; architecture 4.2, 12 item 2).
#   왜: stdout is kept in local replays but not in server replays (R-REP-01, docs/decisions.md 2026-11-22 17:4x); the
#   dot is the server channel (doc:185, doc:1466; whether server replays keep dots is unverified).
#   출처: docs/change-process.md "스위치 작동 확인" 5; docs/selection-argument-7.md:324. 상태: default (on in the
#   upload-facing entries, off in the base references: entries.MARK).
_p("debug.mark", False, DEFAULT)
# debug.placebo_from — diagnosis only: from this round each builder re-seeds its tie-break rng once (loop/selfplay_filter.py
#   placebo arm, bots/v15/diag_placebo.py; the same placebo as bots/v13 debug.placebo_from). None = no change at all.
#   왜: a flip between candidate and base in a local pair is read against the flips a no-meaning change makes on the same
#   games (experiments/2026-11-22-switch-diag/placebo.md). 출처: loop/selfplay_filter.py. 상태: default (diagnosis only; never
#   set in an upload entry).
_p("debug.placebo_from", None, DEFAULT)
# DL_CAP_METHOD — decision-log lines per (decision, method) and unit; the next one prints `... capped` and no dot.
#   왜: the old SW cap (mark.py CAP 25 per switch and process; locally one process per unit, review F14), kept so the DL
#   stream matches the SW stream line for line. 출처: bots/v14/mark.py:7, review F14. 상태: undecided.
DL_CAP_METHOD = _c("DL_CAP_METHOD", 25, UNDECIDED)
# DL_CAP_UNIT — decision-log lines per unit in all (counted per unit id, whatever the process layout; review F14).
#   왜: bounds one unit's output; 100 is above the most a v14 unit can print (3 methods x 26 lines on a builder).
#   출처: review F14 (the per-process cap of architecture 4.2 is per unit). 상태: undecided.
DL_CAP_UNIT = _c("DL_CAP_UNIT", 100, UNDECIDED)
# DL_CAP_IND — indicator dots and lines a unit draws in all (review F14).
#   왜: the server's limits on indicators are not documented (unverified); a bound keeps a bug from flooding replays.
#   출처: review F14. 상태: undecided.
DL_CAP_IND = _c("DL_CAP_IND", 100, UNDECIDED)
# DL_COLOURS — the colour of the decision-log dot of each (decision, method): r = 200 + decision number, g = method
#   number x 40, b = 77 (a tag no other dot of ours uses). tools/replay/dl_decode.py reads this table back (ast, no
#   import). The `chosen` word is not carried by the dot (only by the local stdout line).
#   왜: server replays carry no stdout (R-REP-01); a dot carries a tile, a round, a unit id and a colour.
#   출처: docs/decisions.md 2026-11-22 17:4x ("색에 결정과 방법 번호를 싣는다"). 상태: default (a definition).
DL_COLOURS = _c("DL_COLOURS", {
    ("line.duel", "guard"): (205, 120, 77),
    ("chain.plan", "claim_first"): (201, 40, 77),
    ("posture", "split"): (202, 40, 77),
    ("ore.order", "ti_first"): (203, 40, 77),
    ("ore.contest", "contest"): (204, 40, 77),
    ("line.duel", "in_vision.clocked"): (205, 40, 77),
    ("line.duel", "out_vision.clocked"): (205, 80, 77),
    ("strike", "gate.ahead"): (206, 40, 77),
    ("strike", "fold"): (206, 80, 77),
    ("turret.fire", "hold"): (207, 40, 77),
    ("line.heal", "harvester_hold"): (208, 40, 77),
    ("chain.plan", "ring"): (201, 80, 77),
    ("chain.plan", "risk"): (201, 120, 77),
    ("turret.answer", "offline"): (209, 40, 77),
    ("line", "relay"): (210, 40, 77),
    ("line", "relay_hold"): (210, 80, 77),
}, DEFAULT)

# =====================================================================================================================
# dec_spawn: how many builders, when, where (core_unit.target_builders, spawn)
# =====================================================================================================================
_g("dec_spawn")

# bots.n_open — builders the core keeps alive in the opening (and after the squad leaves, with home_keep).
#   왜: docs/strategy-v2.md 다-5 (4 builders, numbers 0-3); argument 7 P6 (TURN samples: median workers 4 = n_open).
#   출처: docs/strategy-v2.md:439 (a 라-3 axis 4/5, not raced); docs/selection-argument-7.md:31, :164.
#   상태: undecided (argument 7 0: "적은 일꾼: 버린다", more workers waits for diagnosis D1).
_p("bots.n_open", 4, UNDECIDED)
# bots.n_max — most builders alive at once.
#   왜: worker numbers are 3 bits on the board, so n_max <= 7 (config.py comment; docs/design-v0.md 다-4).
#   출처: docs/design-v0.md 다-4 (the bound); the value 6 has no count. 상태: undecided.
_p("bots.n_max", 6, UNDECIDED)
# bots.respawn — the core replaces dead builders up to the target.
#   왜: a lost builder is a lost worker turn (argument 7 P3). 출처: no recorded source. 상태: undecided.
_p("bots.respawn", True, UNDECIDED)
# bots.spawn_gap — rounds between two spawns.
#   왜: docs/design-v0.md 다-3 (the number hand-out on slots 14/15 needs one spawn at a time; the doc's default is 2).
#   출처: docs/design-v0.md:226, :386 (axis 10). 상태: undecided.
_p("bots.spawn_gap", 1, UNDECIDED)
# bots.reserve_ti — titanium kept above the builder price before a spawn.
#   왜: docs/design-v0.md 라-3 item 4 (balance >= cost + reserve_ti). 출처: docs/design-v0.md 라-3. 상태: undecided.
_p("bots.reserve_ti", 10, UNDECIDED)
# bots.eco_n_max — builders on an economy map (pit, no crossing) while >= eco_more_from ores are open.
#   왜: config.py comment (economy maps have more ores; docs/strategy-v2.md 다-7 top teams' counts).
#   출처: no argument section. 상태: undecided.
_p("bots.eco_n_max", 5, UNDECIDED)
# bots.eco_more_from — open ores on an economy map from which eco_n_max applies.
#   왜: config.py comment. 출처: no argument section. 상태: undecided.
_p("bots.eco_more_from", 12, UNDECIDED)
# bots.eco_n_open — opening builders on an economy map.
#   왜: docs/strategy-v2.md 다-7 (oresund: the top teams open with 4 builders). 출처: docs/strategy-v2.md 다-7 (관측).
#   상태: undecided.
_p("bots.eco_n_open", 4, UNDECIDED)
# spawn.safe — no spawn on a ring tile in reach of a live enemy spike.
#   왜: a builder born in reach of a spike dies on its tile (rule count P16; the spike hits its 8 neighbours, R-SPK-01).
#   출처: docs/selection-argument-2.md 5.4, 7 (no card: rule count); local verdict docs/decisions.md 2026-11-21 01:05
#   (in), server 02:02. 상태: default.
_p("spawn.safe", True, DEFAULT)
# home.replace — the spawn target adds the responders pinned by an attacker.
#   왜: docs/selection-argument-2.md 5.3 (I6 H1 (가) reading, 가설). 출처: same; left out at upload (docs/decisions.md
#   2026-11-21 01:05: the outcome could not be told, the value rule leans on salvo.reserve's). 상태: switch (off).
_p("home.replace", False, SWITCH)
# open.launcher — round 1: a launcher throws builder 0 towards the enemy (stage B opening, WER's order).
#   NOT READ: no module of bots/v14 or bots/v15 reads this key (tools/params_lint.py; grep), so its value
#   changes nothing; the comment below is the design intent of docs/strategy-v2.md, not built.
#   왜: docs/strategy-v2.md 다-5 (v2.0 default off). 출처: docs/strategy-v2.md:306, :344, :442 (a 라-3 axis, not raced).
#   상태: switch (off; not built further).
_p("open.launcher", False, SWITCH)
# open.home_spikes — home spikes built in the opening (stage B).
#   NOT READ: no module of bots/v14 or bots/v15 reads this key (tools/params_lint.py; grep), so its value
#   changes nothing; the comment below is the design intent of docs/strategy-v2.md, not built.
#   왜: docs/strategy-v2.md 라-3 axis 4. 출처: docs/strategy-v2.md:441; docs/strategy-v4.md:71. 상태: switch (off, 0).
_p("open.home_spikes", 0, SWITCH)

# =====================================================================================================================
# dec_cull and dec_pulse: idle builders leave; the destroy-and-rebuild pulse (core_unit.control, builder.pulse)
# =====================================================================================================================
_g("dec_pulse")

# bots.cull_idle — an idle builder above n_open goes next to the core and removes itself.
#   왜: docs/strategy-v2.md 다-4 item 4 (each builder adds 20% to every later price, doc "Cost scaling", R-SCALE-*).
#   출처: docs/strategy-v2.md 다-4. 상태: undecided.
_p("bots.cull_idle", True, UNDECIDED)
# bots.idle_rounds — rounds with no task after which a builder reports idle.
#   왜: config.py comment. 출처: no argument section (argument 7 P5 counts idle walking but does not set this).
#   상태: undecided.
_p("bots.idle_rounds", 6, UNDECIDED)
# eco_mode.pulse — on an economy map one builder destroys and rebuilds the harvester nearest the core every round.
#   왜: docs/strategy-v2.md 다-7 item 3 (the top teams' end game on oresund/inari, 관측). 출처: docs/strategy-v2.md:382.
#   상태: undecided.
_p("eco_mode.pulse", True, UNDECIDED)
# eco_mode.pulsers — builders that pulse on an economy map.
#   왜: docs/strategy-v2.md 다-7 (one builder, 관측). 출처: same. 상태: undecided.
_p("eco_mode.pulsers", 1, UNDECIDED)
# eco_mode.keep_ti — titanium the economy-map pulse keeps.
#   왜: config.py comment. 출처: no recorded count. 상태: undecided.
_p("eco_mode.keep_ti", 0, UNDECIDED)
# eco_mode.start_slack — start the economy pulse run when it falls short of the end by at most this much.
#   왜: config.py comment. 출처: docs/strategy-v4.md:139. 상태: undecided.
_p("eco_mode.start_slack", -100, UNDECIDED)
# late.pulse_from — on a combat map the pulse may start from this round (alarm off, titanium > pulse_keep_ti).
#   왜: docs/strategy-v2.md 다-8. 출처: docs/strategy-v2.md:229, :390 (a design value). 상태: undecided.
_p("late.pulse_from", 700, UNDECIDED)
# late.pulse_keep_ti — titanium the late pulse keeps.
#   왜: docs/strategy-v2.md 다-8. 출처: same. 상태: undecided.
_p("late.pulse_keep_ti", 150, UNDECIDED)
# late.pulsers — builders that pulse late on a combat map.
#   왜: config.py. 출처: no recorded count. 상태: undecided.
_p("late.pulsers", 2, UNDECIDED)

# =====================================================================================================================
# dec_tiebreak: the last rounds' harvester count (builder.tiebreak)
# =====================================================================================================================
_g("dec_tiebreak")

# late.tiebreak_harvesters_at — from this round spare titanium goes into harvesters (the tie-break counts harvesters).
#   왜: docs/strategy-v2.md 다-8 ("끝 10라운드"), the tie-break rule 2 (harvester count). 출처: docs/strategy-v2.md:382.
#   상태: undecided.
_p("late.tiebreak_harvesters_at", 990, UNDECIDED)

# =====================================================================================================================
# dec_claim: which ore each builder goes for and how its chain is laid, core and builder side (dec_claim: the
# board order, the contested ore, the chain.avoid closures, the assignment, the chain plan, the task pick)
# =====================================================================================================================
_g("dec_claim")

# claim.first — off the scripted path and off economy maps, a new chain's harvester goes first, then its conveyors from
#   the ore back; an ore with an enemy conveyor on a neighbour keeps "out" (R-HAR-04).
#   왜: P12 (a harvester standing on an ore costs no titanium and no extra action, R-HAR-03; it turns the enemy's
#   one-action block of a free ore, R-BLD-01, into a fight for the tile), I8 H1/H4 (가설).
#   출처: docs/selection-argument-7.md 5.2, 7, 13.3; posture.py CLAIM. 상태: switch (off in SHIP3, on in arms A, C).
_p("claim.first", False, SWITCH)
# claim.contest — the core names at most one contested own-half titanium ore a game (the enemy reaches it before my
#   harvester stands in the claim.first timing model), sorts it before Voltium, skips the adjacent-ore wait, makes it
#   harvester-only and reopens it for its chain once my harvester stands.
#   왜: I8 H3 (the window before the ore is shut), I7 H4 mirror (가설, stage-1 cards).
#   출처: docs/selection-argument-7.md 5.3, 7, 13.2 O3; posture.py CLAIM. 상태: switch (off in SHIP3, on in arms A, C).
_p("claim.contest", False, SWITCH)
# chain.avoid — the chain plan leaves out the 8 tiles around every enemy spike the builder knows; an ore with no way
#   round is closed until a builder reports the spike gone.
#   왜: I8 H2, I6 H6 condition (가설); the count is P9. 출처: docs/selection-argument-5.md 5.1, 7, 13.3; withdrawn at
#   upload (docs/decisions.md 2026-11-22 07:xx: local economy starvation against healed spike rings).
#   상태: switch (off; withdrawn: a candidate to remove at the next switch cleanup).
_p("chain.avoid", False, SWITCH)
# chain.duel_pay — before stock depart_volt a duel spike is paid only when a harvester stays paid too (O7).
#   왜: the amended chain.avoid of argument 5 13.3 carries it (own key so it can be read apart).
#   출처: docs/selection-argument-5.md 13.2 O7, 13.3; withdrawn with chain.avoid (docs/decisions.md 2026-11-22 07:xx).
#   상태: switch (off; withdrawn).
_p("chain.duel_pay", False, SWITCH)
# chain.ring — the chain plan's step `ring` (dec_claim.ring_step): for the first titanium ore of the board only, after
#   its harvester and chain the builder puts a barrier on every empty tile among the harvester's 8 neighbours (ore
#   tiles, found mines and my core's ring tiles left open), when all of them can be covered and k x barrier price <=
#   harvester price (engine prices; one averted spike kill pays for the ring); else no ring.
#   왜: a building on a tile keeps the enemy from building there (R-BLD-04, my conveyors R-BLD-06) and a spike strikes
#   only its 8 neighbours (R-SPK-01), so a covered ring has no spike spot at distance 1; the first harvester first
#   (early cuts cost more: I6 H4). The prices scale together (R-SCALE-01). The builder turns and the +1% scale per
#   barrier (docs/florent-docs.md:1704) are not priced by the rule.
#   출처: docs/hypotheses-2026-11-25.md B1, E4 (top-6 table rank 2); cards I8 H1, H4, H6, I6 H4 (1단계 가설); the
#   distance-2 answer of R-SPK-04 is the known boundary. 상태: switch (off in SHIP3D; entries.RING, main_ship3d_ring.py).
#   Build fix 2026-11-25 (docs/build-b1e3fix-2026-11-25.md 1): "the first titanium ore" is the team's first titanium plan of
#   the game, named once by the core (the worker it gives the first titanium ore to; comms.pack_ring_owner, S_NEWNUM bits
#   26-29) and taken by that builder's first task made under the bit (dec_claim.ring_task_init); decided once per task.
#   Entries: RING (on SHIP3D), RING20 (on v20).
_p("chain.ring", False, SWITCH)
# chain.path — the chain plan's path method (dec_claim.PATHS): bfs = the shortest conveyor path (nav.chain_bfs, v14);
#   risk = the bfs path, or, when it runs through the reach of a known enemy spike (world_threat), the cheapest path in
#   which a reach tile costs 1 + the plan's length limit (nav.chain_risk), taken when within the limit and with fewer
#   reach tiles (hypotheses 2026-11-25 A2, a switch until judged: entries.RISK, main_ship3d_risk.py).
#   왜: a conveyor in a spike's reach dies in two strikes (R-SPK-01) and a line laid again there is cut again (A2); the
#   walk already costs spike reach (Dial, defense.spike_cost) but the chain search did not. The reach weight is the
#   length budget itself, not a tuned number: a detour within the budget always beats a reach tile.
#   출처: docs/hypotheses-2026-11-25.md A2 (top-6 table rank 5); card I3 Dial (원문 미확보), I8 H2 (1단계 가설); the
#   bfs method is bots/v14 builder.plan's chain_bfs call. 상태: default (bfs; risk is a switch until judged).
_p("chain.path", "bfs", DEFAULT)
# volt.first — Voltium ores sort before titanium ores (off: titanium first, arm C).
#   왜: the salvo needs ammo (docs/strategy-v2.md 다-5 rows 1-15, stage B "voltium first"). Argument 7 0: "티타늄 먼저:
#   대신하지 않는다"; arm C turns it off (13.2 O11, I7 H4 mirror, G3 (d), 가설).
#   출처: docs/selection-argument-7.md 0, 5.6, 13.2 O11; posture.py TIDEF2. 상태: switch (on in SHIP3, off in arm C).
_p("volt.first", True, SWITCH)
# volt.harvesters — Voltium ores the core posts (the nearest).
#   왜: docs/strategy-v2.md 다-5 (two Voltium harvesters, 5 Voltium a round). 출처: docs/strategy-v2.md 다-5 (design).
#   상태: undecided.
_p("volt.harvesters", 2, UNDECIDED)
# econ.assign_timeout — rounds after which a taken task returns to open (the worker is taken for dead).
#   왜: docs/design-v0.md 다-4 (default 150). 출처: docs/design-v0.md:234. 상태: undecided.
_p("econ.assign_timeout", 150, UNDECIDED)
# econ.build_order — "out": chain from the receiver out to the ore (claim.first replaces it per chain).
#   왜: docs/design-v0.md (마) axis 2 (out / claim_first / claim_if_contested). 출처: docs/design-v0.md:303, :378;
#   loop/queue.md:9; docs/selection-argument-7.md:139. 상태: undecided.
_p("econ.build_order", "out", UNDECIDED)
# econ.max_chain — longest titanium chain planned (tiles).
#   왜: docs/design-v0.md 라-5 (m + 1 > max_chain: far_ore). 출처: docs/strategy-v2.md 다-1 had 12; when it became 40 is
#   not recorded here (unverified). 상태: undecided.
_p("econ.max_chain", 40, UNDECIDED)
# econ.max_chain_far — chain limit for an ore nearer the enemy core than mine (long chains there get cut).
#   왜: config.py comment. 출처: no recorded count. 상태: undecided.
_p("econ.max_chain_far", 12, UNDECIDED)
# volt.max_chain — longest Voltium chain planned.
#   왜: docs/strategy-v2.md 다-5 ("사슬이 volt.max_chain보다 길면 건너뛴다"). 출처: docs/strategy-v2.md:230, :336; 다-1 had
#   22, the change to 60 is not recorded here (unverified). 상태: undecided.
_p("volt.max_chain", 60, UNDECIDED)
# econ.far_ore — "claim_only": an ore with no chain within max_chain gets a harvester only.
#   왜: docs/design-v0.md (마) axis 5, 라-5. 출처: docs/design-v0.md:303, :338, :381. 상태: undecided.
_p("econ.far_ore", "claim_only", UNDECIDED)
# econ.claim_only_min_ti — titanium needed before a claim-only harvester.
#   왜: config.py. 출처: no recorded count. 상태: undecided.
_p("econ.claim_only_min_ti", 300, UNDECIDED)
# rng.ties — equal-length chain paths are broken with the builder's random generator (else search order).
#   왜: docs/design-v0.md 다-6 (tie by fewer unknown tiles, then rng). The generator's seed is rng.seed's (run group).
#   출처: docs/design-v0.md:337. 상태: undecided (architecture 12 item 0: the random-seed hypothesis test comes first).
_p("rng.ties", True, UNDECIDED)
# claim.assign — the assignment method: how the core pairs its free workers with the open ores (dec_claim.METHODS).
#   greedy: v14's rule (ores in board order; an ore within 2 of a claimed one waits; the free worker whose last ore is
#   nearest). The slot for a Voronoi split or an auction method (architecture 7, 12 F18: such a method first has to
#   answer the two rules that lean on the order: the adjacent-ore wait and salvo.reserve's running budget).
#   왜: the decision has a method slot so that a new method is one function in dec_claim (architecture 4.1, 12 item 3).
#   출처: bots/v14/core_unit.py assign (the greedy rule, as v15 dec_claim.assign_greedy). 상태: default (the only built
#   method; any other is a switch until judged).
_p("claim.assign", "greedy", DEFAULT)

# =====================================================================================================================
# world_board: the core's ore board and what goes on it (core_unit.add_ore, expand_sym; builder.enqueue_sensed)
# =====================================================================================================================
_g("world_board")

# econ.voltium — "harvest": Voltium ore is posted (only volt.harvesters of them are worked).
#   왜: docs/design-v0.md (마) axis 4 (ignore / deny_barrier / harvest; v1 default ignore, 라-2). 출처: docs/design-v0.md:303,
#   :307, :380.
#   상태: undecided.
_p("econ.voltium", "harvest", UNDECIDED)
# econ.claim_enemy_side — once the symmetry is known, the mirror ores are posted too (after ours).
#   왜: docs/design-v0.md (마) axis 5 (a lone harvester blocks the enemy's 2.5 a round). 출처: docs/design-v0.md:381,
#   loop/queue.md:11. 상태: undecided.
_p("econ.claim_enemy_side", True, UNDECIDED)
# econ.ti_harvesters_early — titanium harvesters in the opening (nearest first).
#   NOT READ: no module of bots/v14 or bots/v15 reads this key (tools/params_lint.py; grep), so its value
#   changes nothing; the comment below is the design intent of docs/strategy-v2.md, not built.
#   왜: docs/strategy-v2.md 다-5. 출처: docs/strategy-v2.md:439 (a 라-3 axis 2/3/4, not raced). 상태: undecided.
_p("econ.ti_harvesters_early", 3, UNDECIDED)
# econ.ti_harvesters_max — titanium harvesters after the strike (expand_after_strike).
#   NOT READ: no module of bots/v14 or bots/v15 reads this key (tools/params_lint.py; grep), so its value
#   changes nothing; the comment below is the design intent of docs/strategy-v2.md, not built.
#   왜: docs/strategy-v2.md 다-8. 출처: same. 상태: undecided.
_p("econ.ti_harvesters_max", 8, UNDECIDED)
# econ.expand_after_strike — after the strike ends (or SIEGE) widen the economy to ti_harvesters_max.
#   NOT READ: no module of bots/v14 or bots/v15 reads this key (tools/params_lint.py; grep), so its value
#   changes nothing; the comment below is the design intent of docs/strategy-v2.md, not built.
#   왜: docs/strategy-v2.md 다-8. 출처: same. 상태: undecided.
_p("econ.expand_after_strike", True, UNDECIDED)

# =====================================================================================================================
# world_econ: the entrance loads of the lines (builder.line_ok, sources, pulse)
# =====================================================================================================================
_g("world_econ")

# econ.line_cap — harvesters one entrance line may carry.
#   왜: a conveyor moves one stack (10) a round and a harvester gives 2.5 a round (10 every 4 rounds, doc:1219):
#   10 / 2.5 = 4 (config.py comment). 출처: doc:1219 (R-HAR-02). 상태: default (a rule count).
_p("econ.line_cap", 4.0, DEFAULT)

# =====================================================================================================================
# world_threat: where the enemy turrets a unit knows can hit (world_threat.threat; hypotheses 2026-11-25 D3)
# =====================================================================================================================
_g("world_threat")

# debug.threat_check — diagnosis only: every builder turn compares world_threat's masks with MapMem's own counts
#   (rebuild_reach's 8-neighbour set, rebuild_danger's tiles) and counts mismatches in the report lines.
#   왜: the shared map must give the tiles the old per-module counts give (D3: "행동은 바꾸지 않는다", judged by identity
#   and by this check). 출처: docs/hypotheses-2026-11-25.md D3; R-SPK-01, R-TUR-02. 상태: default (diagnosis only;
#   never on in an upload entry).
_p("debug.threat_check", False, DEFAULT)

# =====================================================================================================================
# dec_posture: the round-0 map class (core_unit.posture_class, builder.posture_on)
# =====================================================================================================================
_g("dec_posture")

# posture.split — fix near/far at round 0; claim.first and claim.contest act on near maps only.
#   왜: G6 (a posture fixed at game head because the line order cannot be undone), argument 7 13.2 O11 (가설).
#   출처: docs/selection-argument-7.md 13.2 O11; posture.py TIDEF2. 상태: switch (off in SHIP3 and arm A, on in arm C).
_p("posture.split", False, SWITCH)
# posture.near_d — near when the Manhattan gap between the two 4x4 core rings is <= near_d for every enemy core still
#   possible.
#   왜: the near/far cut of the counts tidef2 rests on. 출처: experiments/2026-11-22-selection-7/count7.py header
#   ("near: D <= 20"). 상태: undecided (a cut chosen for counting, not a measured boundary).
_p("posture.near_d", 20, UNDECIDED)

# =====================================================================================================================
# dec_explore: where an idle worker walks (builder.compute_grid, explore, guard)
# =====================================================================================================================
_g("dec_explore")

# explore.grid — spacing of the exploration grid points.
#   왜: docs/design-v0.md 다-6. 출처: docs/design-v0.md:251. 상태: undecided.
_p("explore.grid", 4, UNDECIDED)

# =====================================================================================================================
# world_home: the core's view of its home line (HomeState; facts only, architecture 12 F2)
# =====================================================================================================================
_g("world_home")

# home.sense — HomeState and its alerts (no action by itself); every home-cut answer reads it.
#   왜: I6 H7 (가설), E4 (an alert that cannot change an action has no value, 확립).
#   출처: docs/selection-argument-homecut.md 5.1, 7; server verdict docs/decisions.md 2026-11-20 23:31 (scene, no
#   refutation). 상태: default.
_p("home.sense", True, DEFAULT)

# =====================================================================================================================
# dec_line: answers to a cut or hurt home line and the spike duels (linedef, homestate.make_alerts; architecture 12 F2:
# the line answer and the duel are one module)
# =====================================================================================================================
_g("dec_line")

# line.heal — a builder goes to a hurt line tile and heals it.
#   왜: I6 H1 (가설); the exchange count is P2 (+4 heal, R-HEAL-01, against 2 a hit, R-ATK-02).
#   출처: docs/selection-argument-homecut.md 5.2, 7; docs/decisions.md 2026-11-20 23:31 (no refutation). 상태: default.
_p("line.heal", True, DEFAULT)
# line.rebuild — a lost line tile reopens its ore for a rebuild.
#   왜: I6 H6 (가설: the cheapest revival). 출처: docs/selection-argument-homecut.md 5.3, 7; docs/decisions.md
#   2026-11-20 23:31 (no refutation, weak scene). 상태: default.
_p("line.rebuild", True, DEFAULT)
# line.duel.in_vision — the duel rule for enemy spikes in the core's vision that touch my line or ring (dec_line).
#   off: no duel there (diagnosis only) / v10: homecut 5.2's rule (no n_e limit, no clock, renamed when my spike dies,
#   a refusal does not end the target) / clocked: line.duel2's rules (n_e = 1, the 14-round spike clock, once per enemy
#   spike, a refusal ends it for the game).
#   왜: I6 "끊는 유닛을 침", H7 (가설); rule count P18 (a healed spike outlasts one spike), P8 (spike vs spike).
#   출처: v14 line.duel (v10, docs/selection-argument-homecut.md 5.2, 7; bots/v10/entries.py:27, never uploaded alone) and
#   line.duel2 (docs/selection-argument-3.md 5.4, 7; server verdict docs/decisions.md 2026-11-22 05:xx, SHIP default;
#   placebo check 16:5x, "효과는 음으로 기움", 가설, as corrected 17:3x: its "off" arm was v10 + guard, architecture
#   12 F8). Old names: as_cfg maps line.duel / line.duel2 / line.duel3 / ring.corners onto the three duel keys (ALIAS).
#   상태: switch (clocked in SHIP3; the v14 argument decides off / v10 / clocked).
_p("line.duel.in_vision", "clocked", SWITCH)
# line.duel.out_vision — enemy spikes out of the core's vision touching a delivering line of mine are reported; the core
#   names a duel on them (always the clocked rules). off / clocked.
#   왜: I6 H7 (가설); the counter-spike count of argument 3 P18. 출처: v14 line.duel3 (docs/selection-argument-5.md 5.2,
#   7, 13.2 O1-O2; local verdict docs/decisions.md 2026-11-22 07:xx, uploaded; 16:5x, kept). 상태: default.
_p("line.duel.out_vision", "clocked", DEFAULT)
# line.duel.guard — the builder that placed a duel spike keeps that duel when the core names it for another alert.
#   왜: the scene "AGAIN" (experiments/2026-11-21-v12-local/scene.txt): taking another alert dropped the duel silently and
#   a second builder re-dueled the same enemy spike. 출처: v12 line.duel2 5.4 items 2-3 (docs/selection-argument-3.md); in
#   v14 on whenever line.duel2 or line.duel3 was on (linedef.py:165; architecture 12 F8 made it its own step).
#   상태: switch (on in SHIP3; never judged apart).
_p("line.duel.guard", True, SWITCH)
# ring.hold — on an enemy barrier on my ring (or lost ring tiles) fill a free entrance with a conveyor facing the core.
#   왜: I6 H7 (가설), R-BLD-04. 출처: docs/selection-argument-homecut.md 7. 상태: switch (off).
_p("ring.hold", False, SWITCH)
# ring.hold2 — ring.hold triggered by an enemy barrier only, lost tiles not refilled.
#   왜: I8 H1-H3 (가설); count P16. 출처: docs/selection-argument-3.md 5.4, 7 (an add-on, not uploaded).
#   상태: switch (off).
_p("ring.hold2", False, SWITCH)
# ring.corners — a duel on an enemy spike at distance 2 takes a free corner tile of my ring as its spot.
#   왜: docs/selection-argument-4.md 5.3 (with the trigger of argument 5 5.4). 출처: docs/selection-argument-5.md 5.4, 7
#   (an add-on, not uploaded). 상태: switch (off).
_p("ring.corners", False, SWITCH)
# line.hold — an enemy spike stands beside a harvester of mine that a builder sees: that builder, when one healer holds
#   it and it reaches a stand tile out of the spike's reach in time, heals the harvester there until the spike or the
#   harvester is gone (dec_line.hold_sense, hold); a core alert for another tile does not take it away (DL keep).
#   The numbers are rules, not game results: a spike takes SPIKE_DMG every SPIKE_RELOAD rounds (R-SPK-01) and first
#   strikes the round after it is built (R-SPK-05); a heal gives HEAL_HP a round for 1 Ti (R-HEAL-01), not over max HP
#   (R-HEAL-02); a builder moves or acts in a round (R-ACT-01); the spike reach is world_threat's (R-SPK-01). So one
#   healer holds one spike (16 >= 12 a reload) and the reach check simulates the worst strike phase (hold_in_time).
#   왜: the harvester beside a 1st-place spike died at +7-9 rounds (45/48) and we healed that tile 5/49 times
#   (docs/hypotheses-2026-11-25.md 0 item 4, C1); the speed condition holds for one spike (I6 H1 (나), 1단계 가설),
#   the noticing delay is the open part (I6 H7). 출처: hypotheses C1 (the top-6 table, rank 1); cards I6 H1, H7.
#   상태: switch (off in SHIP3D; entries.HOLD, main_ship3d_hold.py).
#   "chain" (C1n, a value of this key; entries.HOLDN, main_ship3d_holdn.py): as True, and a take also needs (a) the
#   harvester's line to reach my core (world_home.line_to_core) and (b) one of its lines with no tile in the 8
#   neighbours of a known enemy spike (world_home.line_chains, world_threat spike_reach); the hold is let go as soon
#   as (a) or (b) fails (dec_line._line_clear, hold_sense, hold).
#   왜: then only the harvester is struck, and 0.75 Ti a round of heals holds 2.5 a round of delivery (R-HEAL-01,
#   R-SPK-01, R-HAR-02); with the line cut or in reach the hold keeps a producer whose output does not arrive (the
#   Birnbaum order: the cut link first, I6 3절). 출처: docs/selection-argument-9.md 8 W3 (124 of the 606 connected
#   takes lost H with the line alive, experiments/2026-11-25-arg9-review/recount.txt); card I6 3절 Birnbaum.
#   상태: switch (off in SHIP3D; True stays the C1 build of docs/build-c1b1-2026-11-25.md for comparison).
_p("line.hold", False, SWITCH)
# line.relay — R3: the builder that saw conveyors of my line die to an enemy spike lays the lost tiles back on the old
#   path in the old directions once they are free (docs/selection-argument-9.md 14.5, 14.7). False: nothing of R3 runs.
#   "shadow" (this build, docs/build-r3shadow-2026-11-25.md): everything R3 needs to know and decide, and no action, no
#   report, no memory another module reads; the builder only writes `R3S` lines on stderr (dec_line.relay_paths,
#   relay_note, relay_eval). True (the acting R3, docs/build-r3active-2026-11-25.md): the same knowledge and fire rule,
#   and at a fire the builder lays the bundle before its task (dec_line.relay_site, _act_step): each missing tile as a
#   conveyor in its old direction, re-checked every turn and by vision right before each build (tile empty, no enemy
#   spike within Chebyshev 1 of the tile or of H, H stands; my conveyor in the old direction = done; another direction or
#   another building = stop); any stop ends R3 for H in this builder (no retry); titanium waits at most FLOW_WINDOW
#   rounds in a bundle (dec_line.R3_TI_WAIT); another branch taking a turn of the bundle stops it (interrupted). The base
#   reopen_check of an H whose bundle R3 can still lay is held and sent once R3 can no longer act on it (F10, 14.7 item 7:
#   dec_line._r3_holds, _r3_release). Decision log: `line relay` at a fire (dot on H), `line relay_hold` at a held reopen.
#   What a shadow builder keeps: while my harvester H delivers on my map (Builder.delivered, at each output-period check),
#   the tiles of its lines with their directions (world_home.line_chains); when a conveyor of mine on such a line is seen
#   gone, its direction, H and whether a spike my map held stood within Chebyshev 1 at that turn (F1), copied before
#   MapMem.clear_building wipes the tile (MapMem.lost3). Would fire, at the place R3 sits in Builder.turn (before the
#   task, after defend / home_clear / emergency / the alert answer / pulse / tiebreak): H in my map and not delivering,
#   every lost tile of H empty in my map (my conveyor in the old direction = done), each lost with a spike beside (F1),
#   no known enemy spike beside a missing tile or beside H, the builder free (no alert, not squad / eco / pulser / cull),
#   not fired for this H before (once per H and builder), and (ROUND_LIMIT - 1 - r) x HARV_OUT >= CONV_TI x k (I6 4절
#   함정 ③).
#   왜: the Birnbaum order, the cut link first (card I6 3절, 1단계 가설); a spike strikes its 8 neighbours (R-SPK-01), so
#   one spike kills several tiles of a chain, and the old path's missing tiles re-laid in the old directions reconnect
#   86/86 cut-alive pairs (experiments/2026-11-25-r1-counts F6); 80% of truth-clear events were seen whole by one builder
#   (experiments/2026-11-25-r3-counts 2b). 출처: selection-argument-9 14.5-14.7 (14.7 item 8: the shadow first).
#   상태: switch (False in SHIP3D; "shadow" in entries.RELAY_SHADOW, main_ship3d_r3shadow.py; True in entries.RELAY,
#   main_ship3d_relay.py).
_p("line.relay", False, SWITCH)

# =====================================================================================================================
# dec_strike: the sentinel salvo, both sides: when to leave, who goes, when to place and fire (StrikeCtl), the rally
# and firing tiles of the squad builders (Squad)
# =====================================================================================================================
_g("dec_strike")

# strike.mode — "burst": the sentinel salvo (docs/strategy-v2.md 다-6, da-6).
#   왜: argument 7 P10 (our wins off the pit are almost all core kills by our sentinels, 관측). 출처: docs/design-v0.md
#   :303, :383; loop/queue.md:13. 상태: default (the bot's win engine since v3; no other mode is built).
_p("strike.mode", "burst", DEFAULT)
# strike.squad — builders in the squad.
#   왜: docs/strategy-v2.md 다-5/다-6 (3 builders build 6 guns in 4-6 rounds). 출처: same (design). 상태: undecided.
_p("strike.squad", 3, UNDECIDED)
# strike.guns — sentinels the squad builds (reinforce up to this).
#   왜: docs/strategy-v2.md 다-6 ("돈" model). 출처: docs/strategy-v2.md:438 (a 라-3 axis 4/6, not raced).
#   상태: undecided.
_p("strike.guns", 6, UNDECIDED)
# strike.depart_volt — Voltium stock at which the squad leaves PREP.
#   왜: docs/strategy-v2.md 다-5 (arrival with fire_volt by the travel model). 출처: docs/selection-argument-7.md:106.
#   상태: undecided.
_p("strike.depart_volt", 60, UNDECIDED)
# strike.depart — the departure gate's stock test (dec_strike.DEPART): threshold = the stock (ammo // 2 + Voltium) is at
#   least strike.depart_volt (v14). The slot for a formula method (the stock from a model of what the salvo returns
#   against what leaving costs the economy); the builders' questions (spend_ok, duel_pay_wait) ask the same method.
#   왜: the decision has a method slot so that a new rule is one function in dec_strike (architecture 4.1, 12 item 3).
#   출처: bots/v14/strike.py PREP (`stock < depart_volt`), as v15 dec_strike.depart_threshold. 상태: default
#   (threshold; any other method is a switch until judged).
#   fold (hypotheses 2026-11-25 E3 + A3, a switch until judged: entries.FOLD, main_ship3d_fold.py): the threshold, and
#   the core neither leaves nor sorts Voltium first while my installed titanium harvesters (the R_DONE-closed titanium
#   ores, less those my core sees lost, plus the standing harvesters whose R_DONE is not out yet that a builder's
#   heartbeat names) are fewer than the enemy titanium harvesters known (my core's sight and the builders' heartbeats,
#   titanium only by map memory): core_unit.ti_installed, dec_strike.fold_step. A tie does not fold; the fold starts after
#   FLOW_WINDOW rounds in a row of "behind" and ends at the first round of "not behind" (build fix 2026-11-25 b1e3fix,
#   docs/build-b1e3fix-2026-11-25.md 2: the count only lags the truth, a window at the end added to the lag). The
#   heartbeat carries the extras in the sender field's free bits only when that builder's own view says the team is
#   behind (comms.HB_EXT, HB_PEND; dec_strike.fold_heartbeat), so the store is the base store while no builder believes so. Entries: FOLD20.
#   왜: the longer clock should not race (I7 H6, H5; I5 H1, 1단계 가설); the measure is ours, no other team's number.
#   The test before (my inflow, an exponential mean from 0, against harvesters seen x HARV_OUT) set a lagging measure
#   against one that does not lag and a delivery against an installation: 7/16 misfires against a weak opponent.
#   출처: docs/hypotheses-2026-11-25.md E3, A3 (top-6 table rank 6); R-HAR-02; docs/selection-argument-9.md 6.4, 8 W6
#   ((가′) installed against installed, titanium only), 9 item 2 (the local threshold).
_p("strike.depart", "threshold", DEFAULT)
# strike.fire_volt — Voltium (plus ammo / 2) needed to place.
#   왜: docs/strategy-v2.md 다-6. 출처: docs/strategy-v2.md:438 (a 라-3 axis 100/140/220, not raced). 상태: undecided.
_p("strike.fire_volt", 140, UNDECIDED)
# strike.fire_ti — titanium needed to place.
#   왜: docs/strategy-v2.md 다-6 "돈" (the price of 4 sentinels, 341, with room; 모형). 출처: same. 상태: undecided.
_p("strike.fire_ti", 420, UNDECIDED)
# strike.reinforce — after placing, the squad builds up to guns when titanium allows.
#   왜: docs/strategy-v2.md 다-6 item 5. 출처: same. 상태: undecided.
_p("strike.reinforce", True, UNDECIDED)
# strike.arrive_wait — rounds after departure before placing with whoever arrived.
#   왜: docs/strategy-v2.md 다-6 item 2 (D + 25). 출처: same (design). 상태: undecided.
_p("strike.arrive_wait", 60, UNDECIDED)
# strike.hold_max — rounds of placing before the salvo is released anyway.
#   왜: docs/strategy-v2.md 다-6 item 4 ("8라운드를 넘으면"). 출처: same. 상태: undecided.
_p("strike.hold_max", 8, UNDECIDED)
# strike.retry_gap — rounds before a new squad leaves after a squad is lost.
#   왜: config.py comment. 출처: no recorded count. 상태: undecided.
_p("strike.retry_gap", 40, UNDECIDED)
# strike.home_keep — builders kept home while the squad is away.
#   왜: docs/strategy-v2.md 다-5 ("집에 2대가 남게"). 출처: docs/selection-argument-2.md:333. 상태: undecided.
_p("strike.home_keep", 2, UNDECIDED)
# strike.reburst_shots — after the ammo runs dry, hold fire until this many shots are stocked.
#   왜: config.py comment. 출처: no recorded count. 상태: undecided.
_p("strike.reburst_shots", 15, UNDECIDED)
# gate.reserve — who and how many stay home on departure (v10).
#   왜: I6 H5, I1 reading (가설). 출처: docs/selection-argument-homecut.md 7; refuted on the server (docs/decisions.md
#   2026-11-20 23:31), replaced by gate.reserve2. 상태: switch (off; refuted: a candidate to remove).
_p("gate.reserve", False, SWITCH)
# gate.flow — the inflow forecast in the departure gate (v10).
#   왜: I6 H5 (가설). 출처: docs/selection-argument-homecut.md 7 (not in any upload). 상태: switch (off).
_p("gate.flow", False, SWITCH)
# gate.reserve2 — every builder holding a live alert stays home on departure.
#   왜: I6 H5, I1 reading (가설); fixes gate.reserve's refutation. 출처: docs/selection-argument-2.md 5.4, 7; local
#   verdict docs/decisions.md 2026-11-21 01:05 (in), server 02:02. 상태: default.
_p("gate.reserve2", True, DEFAULT)
# gate.recall — a GO squad starved of Voltium for 2 x travel rounds is called home; PREP does not leave starved.
#   왜: I6 H5 (가설), 2D by calculation (모형). 출처: docs/selection-argument-3.md 5.3, 7 (an add-on, not uploaded).
#   상태: switch (off).
_p("gate.recall", False, SWITCH)
# gate.clock — PREP does not leave while the measured net core HP loss would end the core before the quickest salvo
#   ends theirs.
#   왜: I7 H1/H6 (가설), rule and model count. 출처: docs/selection-argument-5.md 5.3, 7 (an add-on, not uploaded).
#   상태: switch (off).
_p("gate.clock", False, SWITCH)
# gate.ahead — the salvo leaves PREP only while my measured titanium inflow is above 2.5 per enemy harvester any of my
#   units knows (R-HAR-02).
#   왜: I7 H6 ("strike only when the economy is ahead", map G4/G6; 가설). 출처: docs/selection-argument-7.md 13.2 O11;
#   docs/decisions.md 2026-11-22 16:0x; posture.py TIDEF2. 상태: switch (off in SHIP3 and arm A, on in arm C).
_p("gate.ahead", False, SWITCH)
# salvo.first4 — PLACE as soon as one squad builder arrived, FIRE held until min(guns, 4) sentinels.
#   왜: I7 H3 (가설); the build-time count P10. 출처: docs/selection-argument-2.md 5.1, 7, 13; left out (docs/decisions.md
#   2026-11-21 01:05: the gain sits in won games, review O2). 상태: switch (off).
_p("salvo.first4", False, SWITCH)
# salvo.reserve — from stock 140 until FIRE, new titanium ore claims and builder spawns pass the value rule.
#   왜: I7 H4 (가설). 출처: docs/selection-argument-2.md 5.2, 7, 13; left out (docs/decisions.md 2026-11-21 01:05: the
#   behaviour scene did not appear). Read by assign and spawn too (review F1, F18). 상태: switch (off).
_p("salvo.reserve", False, SWITCH)

# -- the rally and firing tiles (builder side, v14 squad.Squad)

# strike.ring_min — nearest Chebyshev distance of a firing tile from the enemy core block.
#   왜: within 2 a home spike on the core's ring reaches the tile (R-SPK-01; docs/strategy-v2.md 다-6).
#   출처: docs/strategy-v2.md 다-6 (rule-derived lower bound). 상태: default.
_p("strike.ring_min", 3, DEFAULT)
# strike.ring_max — farthest distance of a firing tile (a sentinel line reaches 5 straight, 4 diagonal: R-TUR-02).
#   왜: docs/strategy-v2.md 다-6. 출처: same; R-TUR-02. 상태: default (a rule bound).
_p("strike.ring_max", 5, DEFAULT)
# strike.avoid_spike — firing tiles in reach of a known enemy spike are left out.
#   왜: docs/strategy-v2.md 다-6 (R-SPK-01). 출처: same. 상태: default.
_p("strike.avoid_spike", True, DEFAULT)
# strike.rally_dist — the squad gathers at this Chebyshev distance from the enemy core.
#   왜: docs/strategy-v2.md 다-6 item 1 (7 tiles). 출처: same (design). 상태: undecided.
_p("strike.rally_dist", 7, UNDECIDED)

# strike.hold_fire — sentinels hold fire until the core's S_SQUAD fire bit.
#   (Asked by turret.sentinel_turn through dec_strike.holds_fire.)
#   왜: docs/strategy-v2.md 다-6 item 4 (start together, leave no time to heal). 출처: same. 상태: default.
_p("strike.hold_fire", True, DEFAULT)

# =====================================================================================================================
# dec_turret_fire: turret turns (turret.spike_turn, gunner_turn, hold_ok, sentinel_turn)
# =====================================================================================================================
_g("dec_turret_fire")

# turret.hold — a gunner stops on a target whose HP did not drop over two shots (resumes after the gun clock or a drop).
#   왜: rule count P4 (no card). 출처: docs/selection-argument-3.md 5.2, 7; server verdict docs/decisions.md 2026-11-22
#   05:xx (SHIP default); 16:5x (fired in 4 games only, no material, kept). 상태: default.
_p("turret.hold", True, DEFAULT)

# =====================================================================================================================
# dec_turret_answer: answers to enemy turrets and threats at home (defend.py, answer.py)
# =====================================================================================================================
_g("dec_turret_answer")

# defense.threat_r2 — squared radius around the core in which an enemy unit is a threat.
#   왜: docs/design-v0.md 라-3 item 1. 출처: docs/design-v0.md:307 (design). 상태: undecided.
_p("defense.threat_r2", 18, UNDECIDED)
# defense.alarm_r2 — squared radius in which an enemy sentinel/gunner raises the alarm.
#   왜: docs/strategy-v2.md 나-3 (r^2 50 around the core). 출처: docs/strategy-v2.md:227. 상태: undecided.
_p("defense.alarm_r2", 50, UNDECIDED)
# defense.alarm_hold — rounds without cause after which the alarm drops.
#   왜: docs/strategy-v2.md 다-5 ("20라운드 동안 둘 다 없으면 0"). 출처: same. 상태: undecided.
_p("defense.alarm_hold", 20, UNDECIDED)
# defense.anti_turret — "gunner": a gunner against an enemy turret at home once ammo >= ammo_reserve, else a spike.
#   왜: docs/strategy-v2.md 다-4 item 3; argument 7 5.6 (the gate is kept). 출처: docs/strategy-v2.md:440 (a 라-3 axis);
#   docs/selection-argument-7.md:164. 상태: undecided.
_p("defense.anti_turret", "gunner", UNDECIDED)
# defense.turret_r2 — enemy turrets within this of my core (or touching my buildings) are hunted.
#   왜: config.py comment. 출처: no recorded count. 상태: undecided.
_p("defense.turret_r2", 50, UNDECIDED)
# defense.ammo_reserve — ammo (+ 2 x Voltium) needed before a gunner is built.
#   왜: docs/strategy-v2.md 다-4 item 3. 출처: docs/strategy-v4.md:71. 상태: undecided.
_p("defense.ammo_reserve", 24, UNDECIDED)
# defense.max_gunners — most gunners of ours at home.
#   왜: docs/strategy-v2.md 다-4 item 3. 출처: same. 상태: undecided.
_p("defense.max_gunners", 2, UNDECIDED)
# defense.retire_gunner — a gunner with no target for 30 rounds is removed.
#   NOT READ: no module of bots/v14 or bots/v15 reads this key (tools/params_lint.py; grep), so its value
#   changes nothing; the comment below is the design intent of docs/strategy-v2.md, not built.
#   왜: docs/strategy-v2.md 다-6 (포탑의 턴). 출처: same. 상태: undecided.
_p("defense.retire_gunner", True, UNDECIDED)
# turret.verify — an answer to an enemy turret at home counts as covering it only inside the rule clock of that answer.
#   왜: I6 H1 mirror and H6 (가설); the clock count P4 (answer.py). 출처: docs/selection-argument-3.md 5.1, 7; withdrawn
#   (docs/decisions.md 2026-11-22 04:1x: behaviour scene missed, economy-collapse loop). 상태: switch (off; withdrawn).
_p("turret.verify", False, SWITCH)

# =====================================================================================================================
# defend: the switches only defend.py reads (defend.py is dec_turret_answer's file until it is moved: architecture 3.3;
# a group of its own so the owner rule holds for a new key, architecture 12 F1)
# =====================================================================================================================
_g("defend")

# defense.sentinel_first — the enemy sentinel whose firing line covers a tile of my core is the home builders' first
#   target (all pick the same one: focus), and the gunner or spike that answers it, and the builder's stand tile, are
#   off every known enemy firing line (world_threat line_reach); a spot on a line is left out (defend.core_sentinel).
#   왜: a sentinel hits only the tile it aims at, along a line walls and buildings do not stop (R-SEN-01, R-SEN-03;
#   lines R-TUR-02), so off the line our turret is not shot; core healing does not outlast a sentinel (A4: 18 a shot,
#   R-TUR-01, against +4 a heal per builder, R-HEAL-01). 출처: docs/hypotheses-2026-11-25.md A4, C5 (top-6 table rank
#   4); cards I6 H1, I7 H2, I4 H5 (1단계 가설). 상태: switch (off in SHIP3D; entries.SENTINEL, main_ship3d_sentinel.py).
_p("defense.sentinel_first", False, SWITCH)

# =====================================================================================================================
# dec_core_heal: builders heal the core (builder.emergency, heal_adjacent)
# =====================================================================================================================
_g("dec_core_heal")

# defense.heal — under alarm, builders within heal_radius heal the core.
#   왜: docs/strategy-v2.md 다-4 item 2 (+4 a heal for 1 Ti, R-HEAL-01). 출처: docs/strategy-v2.md:311. 상태: default.
_p("defense.heal", True, DEFAULT)
# defense.heal_radius — walking distance to the core within which a builder answers the alarm.
#   왜: docs/strategy-v2.md 다-4 item 2. 출처: docs/strategy-v2.md:311 (design). 상태: undecided.
_p("defense.heal_radius", 8, UNDECIDED)

# =====================================================================================================================
# act_move: the path costs and the narrow walk (builder.go*, nav)
# =====================================================================================================================
_g("act_move")

# c3.narrow — builders do not walk or stand in reach of a known enemy spike when another way exists (loop item 11).
#   왜: R-SPK-01 (the spike hits its 8 neighbours). 출처: loop/queue.md:20; docs/selection-argument-2.md:36 (off since
#   v4d, entries.V4D). 상태: switch (off).
_p("c3.narrow", False, SWITCH)
# c3.age — rounds after which an unseen spike reach lapses.
#   왜: config.py comment. 출처: docs/selection-argument-5.md:200, :377. 상태: undecided.
_p("c3.age", 60, UNDECIDED)
# defense.spike_cost — path cost added on the 8 tiles around a known enemy spike.
#   왜: docs/strategy-v2.md 다-3 item 2 (+8: one hit is 12, passing is allowed). 출처: docs/strategy-v4.md:96.
#   상태: undecided.
_p("defense.spike_cost", 8, UNDECIDED)
# defense.turret_line_cost — path cost added on an enemy turret's firing tiles.
#   왜: docs/strategy-v2.md 다-3 item 2 (+4). 출처: same. 상태: undecided.
_p("defense.turret_line_cost", 4, UNDECIDED)

# =====================================================================================================================
# act_build: mines (mines.probe, hit)
# =====================================================================================================================
_g("act_build")

# mines.detect — check the next tile for an enemy mine before stepping (can_fire on an empty tile).
#   왜: docs/strategy-v2.md 다-3 item 1. 출처: same. 상태: default.
_p("mines.detect", True, DEFAULT)
# mines.clear — a found enemy mine is removed.
#   왜: docs/strategy-v2.md 다-3. 출처: docs/strategy-v2.md:303. 상태: default.
_p("mines.clear", True, DEFAULT)
# mines.lay_home — mines laid on the home approach (stage B; not laid in stage A).
#   NOT READ: no module of bots/v14 or bots/v15 reads this key (tools/params_lint.py; grep), so its value
#   changes nothing; the comment below is the design intent of docs/strategy-v2.md, not built.
#   왜: docs/strategy-v2.md 다-4 item 4. 출처: docs/strategy-v2.md:318, :441 (a 라-3 axis); docs/strategy-v4.md:351.
#   상태: switch (off, 0).
_p("mines.lay_home", 0, SWITCH)
# mines.lay_lane — mines on the enemy's lanes (WER's form).
#   NOT READ: no module of bots/v14 or bots/v15 reads this key (tools/params_lint.py; grep), so its value
#   changes nothing; the comment below is the design intent of docs/strategy-v2.md, not built.
#   왜: docs/strategy-v2.md 라-3 axis 6. 출처: docs/strategy-v2.md:443. 상태: switch (off, 0).
_p("mines.lay_lane", 0, SWITCH)

# =====================================================================================================================
# dec_spike_home: a spike beside an enemy spike or mine near my core or my chains (spikes.home_clear)
# =====================================================================================================================
_g("dec_spike_home")

# spike.home_clear — the spike axis, home side (loop item 12).
#   왜: spikes.py docstring (+16 HP per 4 rounds healed against -12, R-SPK-01, R-HEAL-01). 출처: loop/queue.md:21;
#   docs/selection-argument-homecut.md:78 (off since v4d). 상태: switch (off).
_p("spike.home_clear", False, SWITCH)
# spike.home_r — "near my core": Chebyshev distance from the core block.
#   왜: config.py comment. 출처: no recorded count. 상태: undecided.
_p("spike.home_r", 4, UNDECIDED)
# spike.reach — builders this far (Manhattan) from a target go for it.
#   왜: config.py comment. 출처: no recorded count. 상태: undecided.
_p("spike.reach", 12, UNDECIDED)
# spike.reserve — titanium kept after paying for a spike.
#   왜: config.py comment. 출처: no recorded count. 상태: undecided.
_p("spike.reserve", 20, UNDECIDED)
# spike.guard_rounds — the builder stays beside its spike, healing it, this long at most.
#   왜: R-HEAL-01 (config.py comment). 출처: no recorded count. 상태: undecided.
_p("spike.guard_rounds", 40, UNDECIDED)

# =====================================================================================================================
# dec_spike_forward: spikes beside enemy chains (spikes.forward)
# =====================================================================================================================
_g("dec_spike_forward")

# spike.forward — the spike axis, forward side (loop item 13; the top teams' move).
#   왜: spikes.py docstring. 출처: loop/queue.md; docs/selection-argument-3.md:142, docs/selection-argument-6.md:14
#   (off since v4d). 상태: switch (off).
_p("spike.forward", False, SWITCH)
# spike.forward_min — enemy chain tiles a forward spike must touch.
#   왜: config.py comment. 출처: no recorded count. 상태: undecided.
_p("spike.forward_min", 2, UNDECIDED)
# spike.forward_per_builder — forward spikes per builder.
#   왜: config.py. 출처: no recorded count. 상태: undecided.
_p("spike.forward_per_builder", 3, UNDECIDED)
# spike.forward_gap — rounds between forward spikes.
#   왜: config.py. 출처: no recorded count. 상태: undecided.
_p("spike.forward_gap", 10, UNDECIDED)
# spike.forward_nums — builders numbered >= this go forward.
#   왜: config.py comment. 출처: no recorded count. 상태: undecided.
_p("spike.forward_nums", 2, UNDECIDED)

# =====================================================================================================================
# dec_raid: one idle home builder spikes the enemy's lines when my inflow is dry (spikes.raid, core_unit.raid_step)
# =====================================================================================================================
_g("dec_raid")

# raid.dry — the raid trigger of argument 6 5.1 (enemy spike touched my line, inflow 0 for 12 rounds, PREP, stock below
#   depart_volt, core HP not falling over alarm_hold rounds).
#   왜: I7 H6 (trigger), I6 H1/H2 mirror and I8 H3 (spot); all stage-1 (가설). 출처: docs/selection-argument-6.md 5,
#   7; not uploaded (docs/decisions.md 2026-11-22 07:xx: fails its own build-up rule). 상태: switch (off).
_p("raid.dry", False, SWITCH)
# raid.keep — the raider stays healing its spike.
#   왜: I8 H1 mirror (가설). 출처: docs/selection-argument-6.md 5.3, 7. 상태: switch (off).
_p("raid.keep", False, SWITCH)

# =====================================================================================================================
# dec_sweep: idle builders remove enemy buildings that take our output or sit on ore of our half (builder.sweep)
# =====================================================================================================================
_g("dec_sweep")

# sweep.on — idle builders remove such enemy buildings.
#   왜: docs/rules-audit.md fact 4 (config.py comment). 출처: same. 상태: undecided.
_p("sweep.on", True, UNDECIDED)
# sweep.min_ti — titanium needed before a sweep.
#   왜: config.py. 출처: no recorded count. 상태: undecided.
_p("sweep.min_ti", 60, UNDECIDED)

# =====================================================================================================================
# book: the map plans (eco_script, eco_sched; architecture 3.1 book_)
# =====================================================================================================================
_g("book")

# eco_mode.script — on a known economy map (fingerprint W, H, core, pit) run the recorded plan.
#   왜: docs/strategy-v2.md 다-7 item 1 (oresund, inari: eco_script_data.PLANS). 출처: docs/strategy-v2.md:380.
#   상태: default.
_p("eco_mode.script", True, DEFAULT)
# eco.v4_script_only — v4a's economy-map changes act only on a map whose plan matched (elsewhere v3's economy path).
#   왜: experiments/2026-11-20-v5-diag (config.py comment). 출처: same. 상태: default.
_p("eco.v4_script_only", True, DEFAULT)
# eco.stale — v4a economy change "stale" (by name, config.py).
#   왜: experiments/2026-11-20-v5-diag. 출처: same. 상태: default.
_p("eco.stale", True, DEFAULT)
# eco.yield — v4a economy change "yield".
#   왜: experiments/2026-11-20-v5-diag. 출처: same. 상태: default.
_p("eco.yield", True, DEFAULT)
# eco.conv_first — v4a economy change "conv_first".
#   왜: experiments/2026-11-20-v5-diag; docs/decisions.md:193. 출처: same. 상태: default.
_p("eco.conv_first", True, DEFAULT)
# eco.stand — v4a economy change "stand".
#   왜: experiments/2026-11-20-v5-diag. 출처: same. 상태: default.
_p("eco.stand", True, DEFAULT)
# eco.end_tb — v4a economy change "end_tb".
#   왜: experiments/2026-11-20-v5-diag. 출처: same. 상태: default.
_p("eco.end_tb", True, DEFAULT)
# eco.step_off — v4a economy change "step_off".
#   왜: experiments/2026-11-20-v5-diag. 출처: same. 상태: default.
_p("eco.step_off", True, DEFAULT)
# eco.generic_keep_ti — titanium kept on an economy map with no plan.
#   왜: config.py. 출처: no recorded count. 상태: undecided.
_p("eco.generic_keep_ti", 20, UNDECIDED)
# eco.generic_start_slack — the pulse start slack on an economy map with no plan.
#   왜: config.py. 출처: no recorded count. 상태: undecided.
_p("eco.generic_start_slack", 0, UNDECIDED)

# =====================================================================================================================
# world_rules: rule facts and definitions used as module constants (review F15). Every number is a rule of
# docs/florent-docs.md / rules/register.jsonl, not a game result. The modules import them from here.
# =====================================================================================================================
_g("world_rules")

# MAX_HP — max HP of the turret kinds the answer clocks read (answer.py).
#   왜: the clocks of turret.verify. 출처: doc:1370 ("Entity stats"). 상태: default (rule).
MAX_HP = _c("MAX_HP", {EntityType.GUNNER: 25, EntityType.SENTINEL: 40, EntityType.LAUNCHER: 30,
                       EntityType.SPIKE: 40}, DEFAULT)
# GUN_DMG — a gunner shot does 7, one shot a round.
#   왜: the gun clock ceil(HP / 7) + 1. 출처: doc:1080 (reload 1). 상태: default (rule).
GUN_DMG = _c("GUN_DMG", 7, DEFAULT)
# SPIKE_DMG — a spike strike does 12 to every enemy on its 8 neighbours.
#   왜: the spike clock. 출처: doc:1119, R-SPK-01. 상태: default (rule).
SPIKE_DMG = _c("SPIKE_DMG", 12, DEFAULT)
# SPIKE_RELOAD — a spike strikes every 4 rounds.
#   왜: the spike clock 4 x (ceil(HP / 12) - 1) + 2. 출처: R-SPK-01. 상태: default (rule).
SPIKE_RELOAD = _c("SPIKE_RELOAD", 4, DEFAULT)
# MAX_SPIKES — a second spike on the far side covers every orthogonal stand tile of the target: two spikes are the end
#   of the answer ladder.
#   왜: answer.py docstring. 출처: thresholds3.txt:18 (experiments of argument 3), docs/selection-argument-3.md 5.1
#   item 2. 상태: default (a rule count).
MAX_SPIKES = _c("MAX_SPIKES", 2, DEFAULT)
# HEALERS_NO_GUN — with h enemy healers a gunner's net is 7 - 4h, so h >= 2 means a gunner never removes the target.
#   왜: answer.py docstring. 출처: R-HEAL-01 with GUN_DMG. 상태: default (a rule count).
HEALERS_NO_GUN = _c("HEALERS_NO_GUN", 2, DEFAULT)
# D4 — the four orthogonal steps (dx, dy): N, E, S, W.
#   왜: heal and stand tiles are orthogonal (R-HEAL-01). 출처: definition. 상태: default.
D4 = _c("D4", ((0, -1), (1, 0), (0, 1), (-1, 0)), DEFAULT)
# D8 — the eight steps with their Direction, N first, clockwise.
#   왜: spike reach and sentinel lines (R-SPK-01, R-TUR-02). 출처: definition (squad.py). 상태: default.
D8 = _c("D8", ((0, -1, Direction.NORTH), (1, -1, Direction.NORTHEAST), (1, 0, Direction.EAST),
               (1, 1, Direction.SOUTHEAST), (0, 1, Direction.SOUTH), (-1, 1, Direction.SOUTHWEST),
               (-1, 0, Direction.WEST), (-1, -1, Direction.NORTHWEST)), DEFAULT)
# HEAL_HP — a heal gives +4 HP to my entities on one orthogonal tile for 1 Ti.
#   왜: the healer count g = ceil(k x HIT_DMG / HEAL_HP) (homestate.py). 출처: R-HEAL-01, doc:1028. 상태: default (rule).
HEAL_HP = _c("HEAL_HP", 4, DEFAULT)
# HIT_DMG — a builder hit does 2 damage for 2 Ti.
#   왜: homestate.py. 출처: R-SCALE-03, R-ATK-02, doc:1016. 상태: default (rule).
HIT_DMG = _c("HIT_DMG", 2, DEFAULT)
# FLOW_WINDOW — a harvester outputs every 4 rounds: inflow now is the mean over one output period.
#   왜: homestate.py. 출처: doc:1219. 상태: default (rule).
FLOW_WINDOW = _c("FLOW_WINDOW", 4, DEFAULT)
# CORE_VIS_R2 — the core's vision radius squared.
#   왜: in_core_vision (the in/out-of-vision split of the duels). 출처: doc:897. 상태: default (rule).
CORE_VIS_R2 = _c("CORE_VIS_R2", 36, DEFAULT)
# STACK — a stack is 10 units; one stack a round on a conveyor.
#   왜: homestate.py flow sums. 출처: doc:1219 ("10 Ti every 4 rounds"). 상태: default (rule).
STACK = _c("STACK", 10.0, DEFAULT)
# LINE — the entity types of a line (homestate.py).
#   왜: what a "line tile" is. 출처: definition. 상태: default.
LINE = _c("LINE", (EntityType.CONVEYOR, EntityType.HARVESTER, EntityType.SPLITTER), DEFAULT)
# LINEK — the MapMem kinds of a line (linedef.py).
#   왜: same as LINE on the map memory. 출처: definition. 상태: default.
LINEK = _c("LINEK", (K_CONV, K_HARV, K_SPLIT), DEFAULT)
# CHAIN — the MapMem kinds of a chain (spikes.py); the same set as LINEK.
#   왜: spike targets on chains. 출처: definition. 상태: default.
CHAIN = _c("CHAIN", (K_CONV, K_HARV, K_SPLIT), DEFAULT)
# STORE_LAG — an alert I just released is not taken again from the store for 2 rounds (the write and the read round).
#   왜: linedef.py docstring. 출처: R-STORE-03. 상태: default (rule).
STORE_LAG = _c("STORE_LAG", 2, DEFAULT)
# BUILDER_SCALE_TI — 26.4: one builder adds 20% to the scale, and need_ti's 4 sentinels move by 1.1 x 4 x 30 x 0.2.
#   왜: strike.py value rules. 출처: doc:1334 ("Cost scaling"). 상태: default (a rule count).
BUILDER_SCALE_TI = _c("BUILDER_SCALE_TI", 1.1 * 4 * 30 * 0.2, DEFAULT)
# HARV_OUT — a harvester outputs 10 every 4 rounds = 2.5 a round; also the passive core income.
#   왜: strike.py, gate.ahead. 출처: doc:1219, doc:1326, R-HAR-02. 상태: default (rule).
HARV_OUT = _c("HARV_OUT", 2.5, DEFAULT)
# ROUND_LIMIT — a game ends after 1000 rounds when no core is destroyed.
#   왜: line.relay's end-of-game guard (the rounds left to deliver). 출처: doc:21, doc:882. 상태: default (rule).
ROUND_LIMIT = _c("ROUND_LIMIT", 1000, DEFAULT)
# CONV_TI — a conveyor's base cost is 3 Ti (+1% scale a build).
#   왜: line.relay's end-of-game guard (a bundle of k conveyors costs at least 3k). 출처: doc:1701 (Entities table).
#   상태: default (rule).
CONV_TI = _c("CONV_TI", 3, DEFAULT)
# PRIO — turret target priority by kind (lower first): core, then sentinel/gunner, then spike/launcher, then builders.
#   왜: turret.py (shots only at tiles that hold an enemy entity, R-SEN-02). 출처: no argument section.
#   상태: undecided (an order with no recorded count).
PRIO = _c("PRIO", {EntityType.CORE: 0, EntityType.SENTINEL: 1, EntityType.GUNNER: 1, EntityType.SPIKE: 2,
                   EntityType.LAUNCHER: 2, EntityType.BUILDER_BOT: 3}, UNDECIDED)

_G[0] = None


# The v14 duel switch names (line.duel, line.duel2, line.duel3) are not settings any more; a named set may still use them
# (with ring.corners), and as_cfg lays them on the three v15 duel keys by the v14 code (linedef.py:165-166, :560-567,
# homestate.py:32-38, :174, :286-296, :490-498; architecture 1.3 as corrected in 12 F8):
#   in_vision  = clocked if line.duel2, else v10 if any of line.duel / line.duel3 / ring.corners, else off
#   out_vision = clocked if line.duel3, else off
#   guard      = line.duel2 or line.duel3
# They start at SHIP3's v14 values. They are recomputed after every set that names one of them, or names ring.corners
# once one of them has been named; a later set that names a v15 duel key wins over them.
ALIAS = {"line.duel": False, "line.duel2": True, "line.duel3": True}
DUEL_KEYS = ("line.duel.in_vision", "line.duel.out_vision", "line.duel.guard")
VALUES = {"line.duel.in_vision": ("off", "v10", "clocked"), "line.duel.out_vision": ("off", "clocked"),
          "line.duel.guard": (True, False)}


def duel_from_v14(duel, duel2, duel3, corners):
    """The v15 duel keys of a v14 setting of line.duel, line.duel2, line.duel3, ring.corners."""
    return {"line.duel.in_vision": "clocked" if duel2 else ("v10" if (duel or duel3 or corners) else "off"),
            "line.duel.out_vision": "clocked" if duel3 else "off",
            "line.duel.guard": bool(duel2 or duel3)}


def as_cfg(*sets):
    """The nested setting dict of the old code (bots/v14 config.merged): SHIP3's values with each named set laid on in
    order (later sets win). A set is a flat dict {"<section>.<key>": value}; an unknown key raises KeyError, a value a
    v15 duel key does not take raises ValueError. The v14 duel names are laid on as ALIAS says."""
    flat = dict(P)
    old = dict(ALIAS)
    named = False
    for s in sets:
        redo = False
        for k, v in s.items():
            if k in old:
                old[k] = v
                named = redo = True
                continue
            if k not in P:
                raise KeyError(k)
            flat[k] = v
            if k == "ring.corners" and named:
                redo = True
        if redo and not any(k in s for k in DUEL_KEYS):
            flat.update(duel_from_v14(old["line.duel"], old["line.duel2"], old["line.duel3"], flat["ring.corners"]))
    for k, vals in VALUES.items():
        if flat[k] not in vals:
            raise ValueError(k)
    return {sec: {key: flat[sec + "." + key] for key in keys} for sec, keys in CFG_LAYOUT}
