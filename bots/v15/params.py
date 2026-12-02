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

The values are the base's (the cleanup of 2026-11-26, docs/cleanup-r1-2026-11-26.md, docs/build-r1clean-2026-11-26.md): v20's
settings with the decision log off, entries.BASE26 + entries.MARK = v20's play. They are SHIP3's values (v13's upload entry =
v14 main_base.py) except the four that v20 changed and that are baked in now (their keys are gone, the notes sit at the
place of each key): rng.seed = spawn, rng.yield = tile, line.hold = chain, line.duel.in_vision = clocked. as_cfg(*sets) gives
the nested dict of the settings. The history of how SHIP3 was layered (DEFAULT all off, then V4D, BASE, SHIP, SHIP2,
DUEL3: bots/v14/entries.py) is in each entry's 출처 line."""
from fcode import Direction, EntityType

from mapmem import K_CONV, K_HARV, K_SPLIT

DEFAULT, SWITCH, UNDECIDED = "default", "switch", "undecided"
STATUSES = (DEFAULT, SWITCH, UNDECIDED)

P = {}         # setting name -> the base value (the keys of the nested cfg)
CONST = {}     # constant name -> value (module-level constants)
STATUS = {}    # name -> status
OWNER = {}     # name -> owner module
_G = [None]    # the current group while this file is read (import time only)

# the section/key order of bots/v14/config.py DEFAULT, kept so that as_cfg's dict iterates as merged's did
CFG_LAYOUT = (
    ("bots", ("n_open", "n_max", "respawn", "spawn_gap", "reserve_ti", "cull_idle", "idle_rounds", "eco_n_max",
              "eco_more_from", "eco_n_open", "lean", "lean_from", "lean_roam", "siege")),
    ("econ", ("ti_harvesters_early", "ti_harvesters_max", "max_chain", "max_chain_far", "build_order",
              "expand_after_strike", "claim_enemy_side", "far_ore", "claim_only_min_ti", "assign_timeout", "line_cap",
              "voltium")),
    ("volt", ("harvesters", "max_chain", "first", "retry", "keep")),
    ("mines", ("detect", "clear", "raid", "react")),
    ("strike", ("mode", "squad", "guns", "depart_volt", "fire_volt", "fire_ti", "ring_min", "ring_max", "avoid_spike",
                "hold_fire", "reinforce", "rally_dist", "arrive_wait", "hold_max", "retry_gap", "home_keep",
                "reburst_shots", "depart", "finish")),
    ("defense", ("heal", "heal_radius", "threat_r2", "alarm_r2", "alarm_hold", "anti_turret", "turret_r2",
                 "ammo_reserve", "max_gunners", "retire_gunner", "spike_cost", "turret_line_cost", "sentinel_first",
                 "rush", "rush_r2", "rush_spikes", "rush_keep", "rush_idle", "rush_ammo",
                 "rush_heal_keep", "heal_hold", "sen_face", "watch", "bank", "heal_free", "rush_free", "heal_budget",
                 "far_walk", "stale")),
    ("sweep", ("on", "min_ti")),
    ("eco_mode", ("script", "pulse", "pulsers", "keep_ti", "start_slack")),
    ("late", ("pulse_from", "pulse_keep_ti", "pulsers", "tiebreak_harvesters_at")),
    ("c3", ("narrow", "age")),
    ("eco", ("v4_script_only", "stale", "yield", "conv_first", "stand", "end_tb", "step_off", "generic_keep_ti",
             "generic_start_slack")),
    ("explore", ("grid",)),
    ("cpu", ("soft_us", "hard_us")),
    ("rng", ("ties",)),
    ("debug", ("report", "log", "defx", "mark", "placebo_from", "threat_check")),
    ("home", ("sense", "guard")),
    ("line", ("heal", "rebuild", "duel.out_vision", "duel.guard", "relay", "relink", "live", "relink_fix", "live_volt")),
    ("ring", ("hold", "hold2", "corners", "cover", "cover_early", "cover_volt", "cover_band", "cover_near")),
    ("gate", ("flow", "reserve2", "recall", "clock", "ahead")),
    ("spawn", ("safe",)),
    ("turret", ("hold", "rotate", "face_multi", "rotate_cover")),
    ("chain", ("ring", "path", "shield")),
    ("raid", ("dry", "keep", "off", "pass", "pick", "order", "sd", "spawn_after", "again", "eco_keep", "ferry")),
    ("siege", ("keep",)),
    ("claim", ("first", "contest", "ghost", "rekill", "assign", "chain_only", "backoff", "far_gate", "cut_idle")),
    ("posture", ("split", "near_d")),
    ("nav", ("launcher", "known_terrain", "bump_wait")),
    ("lau", ("snatch",)),
    ("unspike", ("on", "radius", "wait", "clock", "bad", "max_ne", "reserve", "trunk", "finish")),
    ("push", ("from", "pulse_from", "pulsers", "keep_ti", "reopen", "reopen_ti", "raid_stop", "busy")),
    ("regrow", ("on", "reuse", "reopen", "reopen_ti", "cap")),
    ("lam", ("on", "gate", "tier", "r_from", "r_less", "relink", "volt", "volt_k", "rush_volt", "rush_seen", "starve", "hold_all", "size")),
    ("race", ("pit_explore", "sched", "sched_fallback", "sched_cap", "sched_hold", "adopt", "keep", "die_now",
              "reroute", "tree", "alt", "detach", "own_rt")),
    ("medic", ("on", "n", "ti", "from", "hold", "wait")),
    ("rewatch", ("on", "quiet", "drop", "unmapped")),
    ("choke", ("mines", "n")),
    ("tl", ("plan",)),
    ("land", ("mines", "watch", "n", "keep", "first", "intercept", "ring", "deny", "deny_n")),
    ("guard", ("zone", "hop")),
    ("antilau", ("tiles", "keep", "mode")),
    ("throw", ("raid", "keep", "siege")),
    ("track", ("share", "word")),
    ("pocket", ("spike",)),
    ("front", ("guard", "auto", "fill")),
    ("apron", ("core", "trap", "siege")),
    ("side", ("spike",)),
    ("reconnect", ("on", "seal", "retake", "preempt")),
    ("end", ("dump", "contact_from", "keep", "spawn", "sched_blk")),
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
# cpu.hard_us — a walk of Builder.go_inner (nav.walk_bfs: nav._walk / nav.walk_cost) stops once the turn has used this much
#   CPU (us, the engine's clock ct.get_cpu_time_elapsed, checked every 64 tiles of the BFS and at every cost level of the
#   Dial walk); the builder then takes go_simple's step, as go_inner does when soft_us is passed before the walk, and walks
#   again next turn. 0 = off (no check: the base's walk).
#   왜: a slow turn here was never the bot's work. The 7 tled turns of the v64 build and the 3 of the v65 sweep were turns
#   that cost 0.2-1 ms in a rerun of the same game (the same seed gives the same game); the machine adds 3-15 ms to a
#   random unit's thread clock now and then (experiments/2026-11-29-v65-cpu/repeat.py, docs/build-v65-cpu-2026-11-29.md).
#   Such an added stall plus a long walk is what passes 10 ms; the check makes the walk, the turn's largest part (nav, the
#   profile of c_prof.py), give way. Below hard_us nothing changes (the bot's own largest turn: about 4 ms locally).
#   출처: the 6 ms of the v65 order (main session) — a design value, no count behind it.
#   상태: undecided.
_p("cpu.hard_us", 0, UNDECIDED)
# rng.seed, rng.yield — baked in (the cleanup of 2026-11-26, docs/cleanup-r1-2026-11-26.md 1; no keys any more).
#   rng.seed = spawn: a builder's tie-break generator (random_step's shuffle, chain_bfs ties) is seeded from the map width and
#   height, its birth tile and birth round (builder.Builder.__init__), not from its unit id (v14). rng.yield = tile: of two of
#   my builders facing each other on a walk, the one on the higher tile index y * W + x waits (builder.walk), not the higher id.
#   왜: the unit id is set by the match seed and by both teams' spawn order (R-CORE-08, P37), so with id the same game against
#   the same opponent differs from round 1-9 across match seeds (experiments/2026-11-22-rng-test, tests 1-2); a server pair
#   cannot then show what one switch did, and the same-game counterfactuals of docs/selection-argument-8.md 14 need the
#   deterministic seed. What the builder knows at birth is ours alone until our play differs.
#   출처: architecture 1.4, 6, 12 item 5; rng-test report (c_diag_seed, c_diag_noyield); in every upload since v15 (SHIP3D); no
#   judgment of the seed itself (docs/verdict-arg9.md:91), baked in as a base of measurement, not as a strategy claim.
#   상태: default (baked in; the id values were removed).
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
    ("chain.shield", "take"): (245, 40, 77),     # chain.shield took a path with fewer spike spots (trunk design 4.1)
    ("turret.answer", "offline"): (209, 40, 77),
    ("defense.rush", "spike"): (219, 40, 77),
    ("defense.rush", "attack"): (219, 80, 77),
    ("defense.rush", "open"): (219, 120, 77),
    ("defense.rush", "sentinel"): (219, 160, 77),
    ("defense.heal_budget", "hold"): (219, 200, 77),
    ("turret.rotate", "turn"): (207, 80, 77),
    ("turret.rotate", "cover"): (207, 120, 77),
    ("turret.face_multi", "pick"): (207, 160, 77),
    ("strike.finish", "gate"): (220, 40, 77),
    ("tl.plan", "on"): (221, 40, 77),
    ("tl.plan", "off"): (221, 80, 77),
    ("tl.plan", "volt"): (221, 120, 77),
    ("strike.finish", "sentinel"): (220, 80, 77),
    ("strike.finish", "fire"): (220, 120, 77),
    ("strike.finish", "light"): (220, 160, 77),
    ("line", "relay"): (210, 40, 77),
    ("line", "relay_hold"): (210, 80, 77),
    ("raid.off", "name"): (211, 40, 77),
    ("raid.off", "spike"): (211, 80, 77),
    ("raid.pass", "spike"): (212, 40, 77),
    ("nav.launcher", "known"): (213, 40, 77),
    ("nav.launcher", "avoid"): (213, 80, 77),
    ("nav.launcher", "forced"): (213, 120, 77),
    ("nav.launcher", "stepoff"): (213, 160, 77),
    ("nav.launcher", "stand_drop"): (213, 200, 77),
    ("ring.cover", "mine"): (214, 40, 77),
    ("ring.cover", "alert"): (214, 80, 77),
    ("line.relink", "build"): (215, 40, 77),
    ("line.relink", "alert"): (215, 80, 77),
    ("line.relink", "fix"): (215, 120, 77),
    ("claim.backoff", "skip"): (216, 40, 77),
    ("claim.far_gate", "skip"): (217, 40, 77),
    ("spike.unspike", "on"): (218, 40, 77),
    ("spike.unspike", "trunk"): (218, 80, 77),   # unspike.trunk (v106): took an enemy spike beside a cut trunk tile
    ("spike.unspike", "relay"): (218, 120, 77),  # unspike.trunk (v106): re-laid the cut trunk tile once the spike went
    ("push", "run"): (220, 40, 84),
    ("push", "reopen"): (220, 80, 84),
    ("push", "busy"): (221, 161, 78),
    ("push", "raid_stop"): (220, 120, 84),
    ("volt.retry", "open"): (221, 40, 84),
    ("regrow", "reopen"): (222, 40, 77),
    ("regrow", "reuse"): (222, 120, 77),
    ("econ.lambda", "lam"): (223, 40, 77),
    ("econ.lambda", "tier"): (223, 80, 77),
    ("econ.lambda", "heal"): (223, 120, 77),
    ("econ.lambda", "volt"): (223, 160, 77),
    ("econ.lambda", "starve"): (223, 200, 77),   # v87: lam.starve fired (a harvester / chain build kept no R*)
    ("mines.raid", "hit"): (231, 40, 77),
    ("mines.react", "lay"): (240, 160, 40),   # v99: a reactive mine on an enemy builder's next tile
    ("mines.react", "kill"): (240, 60, 40),   # v99: my reactive mine vanished and its enemy builder is no longer seen
    ("mines.react", "gone"): (200, 200, 40),  # v99: my reactive mine vanished, its enemy builder still seen   # v95: a walk without map memory found an enemy mine on its next tile
    ("raid.ferry", "build"): (224, 40, 77),
    ("raid.ferry", "throw"): (224, 80, 77),
    ("raid.ferry", "landed"): (224, 120, 77),
    ("raid.ferry", "timeout"): (224, 160, 77),
    ("lau.snatch", "build"): (225, 40, 77),
    ("lau.snatch", "kill_mine"): (225, 80, 77),
    ("lau.snatch", "kill_pit"): (225, 120, 77),
    ("lau.snatch", "push"): (225, 160, 77),
    ("lau.snatch", "retire"): (225, 200, 77),
    ("raid.off", "half"): (211, 120, 77),
    ("econ.lambda", "rvolt"): (223, 200, 84),
    ("econ.lambda", "rseen"): (223, 240, 77),
    ("medic", "on"): (226, 40, 77),
    ("bots.siege", "spawn"): (226, 120, 77),
    ("rewatch", "reopen"): (227, 40, 77),
    ("choke.mines", "mine"): (228, 40, 77),
    ("choke.mines", "skip"): (228, 80, 77),
    ("choke.mines", "gate"): (228, 120, 77),
    ("choke.mines", "launcher"): (228, 160, 77),
    ("land.mines", "mine"): (229, 40, 77),
    ("land.mines", "seen"): (229, 80, 77),
    ("land.mines", "rest"): (229, 120, 77),
    ("land.mines", "trig"): (229, 160, 77),
    ("land.mines", "post"): (229, 220, 77),
    ("land.mines", "relay"): (229, 200, 77),
    ("land.mines", "cap"): (229, 240, 77),
    ("land.intercept", "spike"): (234, 40, 77),
    ("land.intercept", "go"): (234, 80, 77),
    ("land.intercept", "arm"): (234, 120, 77),
    ("land.intercept", "hold"): (234, 160, 77),   # v128: a builder stays home after seeing an intruder
    ("home.guard", "see"): (250, 140, 20),     # v128: the core saw an enemy builder lingering by it late
    ("home.guard", "spawn"): (250, 90, 20),    # v128: the core spawned a home guard toward it
    ("home.guard", "hold"): (250, 190, 20),    # v128: a builder of mine was home (no guard spawned)
    ("home.guard", "full"): (250, 40, 20),     # v128: no free worker number for a guard
    ("core.apron", "spawn"): (253, 30, 150),   # v136: the core spawned its apron builder (surplus Ti, empty apron)
    ("core.apron", "react"): (253, 60, 150),   # v136: the same at once for a hot tile (an enemy builder / building by it)
    ("core.apron", "fill"): (253, 90, 150),    # v136: the apron builder built my barrier / spike on an apron tile
    ("core.apron", "done"): (253, 120, 150),   # v136: the apron builder plays on as a normal builder
    ("core.apron", "skip"): (253, 150, 150),   # v136: no spawn (hguard answers / a builder home / no number / no ring)
    ("spike.trap", "refuse"): (253, 180, 150),  # v136: a build that would wall the builder in was refused
    ("spike.duel", "finish"): (253, 210, 150),  # v136: unspike rebuilt / kept its spike on a nearly dead enemy one
    ("core.siege", "fight"): (253, 240, 150),   # v136: heal-first off, every builder fights the turrets on my core
    ("guard.zone", "spike"): (60, 200, 230),   # v110: a guard's spike beside an intruder near my harvesters / line
    ("guard.zone", "mine"): (60, 140, 230),    # v110: a guard's mine on an intruder's next step
    ("guard.zone", "go"): (120, 200, 255),     # v110: a guard walks to keep the distance edge
    ("guard.zone", "hold"): (120, 160, 255),   # v110: a guard holds its tile (no better tile within Manhattan 5)
    ("guard.zone", "line"): (170, 110, 250),   # v117: the line-safe guard refused a line tile for a spike / mine
    ("land.deny", "build"): (241, 40, 77),
    ("land.deny", "drop"): (241, 80, 77),
    ("land.deny", "go"): (241, 120, 77),
    ("land.deny", "gate"): (241, 160, 77),
    ("land.ring", "spike"): (239, 40, 77),
    ("land.ring", "mine"): (239, 80, 77),
    ("land.ring", "rest"): (239, 120, 77),
    ("land.ring", "gate"): (239, 160, 77),
    ("antilau.sentinel", "seen"): (233, 40, 77),
    ("antilau.sentinel", "build"): (233, 80, 77),
    ("antilau.sentinel", "rest"): (233, 120, 77),
    ("antilau.mode", "on"): (233, 160, 77),
    ("throw.raid", "spawn"): (230, 40, 77),
    ("throw.raid", "launcher"): (230, 80, 77),
    ("throw.raid", "throw"): (230, 120, 77),
    ("throw.raid", "spike"): (230, 160, 77),
    ("throw.raid", "walk"): (230, 200, 77),
    ("throw.raid", "broke"): (230, 240, 77),   # v122 commit: the siege raider holds (stock short of a barrier)
    ("throw.raid", "heal"): (230, 250, 160),   # v132 heal: the raider tends / heals / gives up its spike
    ("throw.raid", "side"): (250, 130, 30),    # v141 side: the raider's spike beside an enemy counter-spike and its healer
    ("throw.siege", "spike"): (236, 40, 120),
    ("throw.siege", "barrier"): (236, 80, 120),
    ("throw.siege", "wait"): (236, 120, 120),
    ("track.share", "pick"): (241, 40, 160),
    ("track.share", "use"): (241, 120, 160),
    ("defense.far", "skip"): (242, 40, 77),     # v116: defense.far_walk left an answer whose walk leaves defend's circle
    ("defense.far", "spot"): (242, 80, 77),     # v116: defense.far_walk walked to another spot than the base's
    ("defense.stale", "drop"): (242, 160, 77),  # v118: defense.stale left out an enemy spike whose touched buildings are gone
    ("defense.stale", "dead"): (242, 200, 77),  # v118: defense.stale "core_far": a spike by gone buildings only (answered inside the circle)
    ("pocket.spike", "spawn"): (246, 30, 200),     # v129 pocket.spike (pocket.py): the pocket builder's spawn on s
    ("pocket.spike", "launcher"): (246, 60, 200),  # its launcher on L
    ("pocket.spike", "throw"): (246, 90, 200),     # the launcher threw it onto T
    ("pocket.spike", "land"): (246, 120, 200),     # it stands on T
    ("pocket.spike", "spike"): (246, 150, 200),    # my spike on S
    ("pocket.spike", "heal"): (246, 180, 200),     # it heals that spike
    ("pocket.spike", "free"): (246, 210, 200),     # it leaves (self-destruct) after the quiet spell
    ("pocket.spike", "skip"): (246, 240, 200),     # spawn / launch / throw not done, or trapped
    ("front.guard", "spawn"): (249, 20, 160),     # v143 front.guard (fguard.py): the guard's spawn on s
    ("front.guard", "wall"): (249, 40, 160),      # its barrier on a wall tile beside my core-side harvesters
    ("front.guard", "see"): (249, 60, 160),       # the first enemy builder within `zone` of my core-side pieces
    ("front.guard", "spike"): (249, 80, 160),     # my spike beside that enemy builder
    ("front.guard", "counter"): (249, 100, 160),  # my spike beside an enemy spike that reaches my core-side pieces
    ("front.guard", "heal"): (249, 120, 160),     # it heals my spike
    ("front.guard", "attack"): (249, 140, 160),   # it attacks an enemy spike / an enemy building on my line tile
    ("front.guard", "rebuild"): (249, 160, 160),  # it builds a lost core-side harvester again
    ("front.guard", "end"): (249, 180, 160),      # it self-destructs (why=none / quiet / time)
    ("front.guard", "fill"): (249, 200, 160),     # v145 front.fill: my barrier on an empty tile beside a core-side harvester
    ("front.guard", "mine"): (249, 220, 160),     # v145 front.auto: my mine on the walking intruder's next tile
    ("front.guard", "shadow"): (249, 240, 160),   # v145 front.auto: it walks to stand by a walking intruder
    ("race.detach", "drop"): (230, 60, 60),       # v145 race.detach: a race builder left its order on contact
    ("side.spike", "take"): (243, 40, 200),     # v130: a builder took an enemy builder posted beside its own spike on my side
    ("side.spike", "build"): (243, 80, 200),    # v130: my spike on the tile that strikes both the posted builder and its spike
    ("side.spike", "hit"): (243, 120, 200),     # v130: the posted builder left its tile (dead or gone) while my side spike stood
    ("side.spike", "end"): (243, 160, 200),     # v130: the target ended (why=gone / wait / clock / mine_lost / no_tile / ...)
    ("nav.known_terrain", "load"): (248, 40, 120),   # v139: a builder's map memory got the map's static walls / pit
    ("nav.bump_wait", "wait"): (248, 120, 120),      # v139: a builder bot on my next tile, the way round is long: waited
    ("nav.bump_wait", "detour"): (248, 200, 120),    # v139: the way round is short: the base's bump (block + walk again)
    ("line.reconnect", "take"): (232, 40, 77),  # v135: a task on an abandoned harvester's ore promoted before the home guards
    ("line.reconnect", "done"): (232, 80, 77),  # v135: that ore delivers again (chosen after=<rounds since take>)
    ("line.reconnect", "seal"): (232, 120, 77), # v135: a home spike spot refused: it would cut a builder's walk
    ("line.reconnect", "retake"): (232, 160, 77),  # v135: a builder took again an ore it had ended (the core's re-give)
    ("line.reconnect", "preempt"): (232, 200, 77), # v135: the core gave a fresh cut line to a builder that held an expansion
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
# bots.lean — v36 (0 = off, the base). Off an economy map, from round lean_from, while there is no alarm, no strike away,
#   no HP loss (clock_rho 0), full core HP and no rush threat (defend.core_reserve 0): the builder target is the builders
#   with work (not idle) plus one when open ores outnumber the idle builders, never below `lean` and never above the base
#   target (core_unit.target_builders). So a dead builder is respawned only for queued work no idle builder can take, and
#   the cull (bots.cull_idle) removes idle surplus. A builder whose turns went to explore / guard / sweep for lean_roam
#   rounds with no task, no alert and no raid reports idle (Builder.lean_idle) and takes the cull. The raider, the squad,
#   pulsers and home-alert holders are never culled. The cull waits while the cost-scale saving to round 1000
#   (0.2 x income / scale per round) is below a later respawn's price (30 x scale; CoreUnit.lean_worth).
#   왜: a living builder adds +20% to every later price (R-SCALE-06, doc:1395); the v35b ledger put builders at +80-120%
#   of the r150 scale, the largest part (docs/build-v35b-2026-11-29.md); local v34d census: 7-30% of builder turns r60-400
#   went to explore (docs/build-v36-2026-11-29.md). 출처: docs/florent-docs.md:1050, 1395 (계산). 상태: switch.
_p("bots.lean", 0, SWITCH)
# bots.lean_from — v36: the first round of bots.lean (the opening's four builders stay).
_p("bots.lean_from", 80, SWITCH)
# bots.lean_roam — v36: rounds of explore / guard / sweep turns after which a builder counts as idle under bots.lean.
_p("bots.lean_roam", 20, SWITCH)
# bots.siege — v137 (0 = off, the base): siege healers above bots.n_max. Off an economy map, every round the core's HP is
#   below its maximum and below the HP 3 rounds before (it loses HP net of this round's heals) and the stock pays two
#   builders + 40 (the same "the stock also pays for the heals" test as the alarm target in target_builders) on top of
#   the base spawn's keep (reserve_ti + defend.core_reserve, the counter-sentinel's price while an enemy sentinel /
#   gunner is within rush_r2; econ.tier's R* when larger: the answer that kills the shooter goes first), the core
#   counts my builders on its 8 orthogonal ring tiles (the only tiles a heal of the core reaches: heal is orthogonal,
#   fcode _types.py heal) as healers h, estimates the damage per round as the net loss per round + 4 h (HEAL_AMOUNT per
#   healer) and, when h < ceil(damage / 4), spawns one builder on a free orthogonal ring tile out of the reach of an
#   enemy spike it sees (spawn.safe's reach) - without a worker number (it plays as a builder.Builder with no number,
#   the v129 / v134 free builder: defend, then the core heal, then explore; it never takes the board's tasks and never
#   takes the cull). Value: the most such builders spawned in a game (a budget, not a live count).
#   왜: server v85+ (docs/build-v137-builder-count-2026-12-02.md 3절): in our losses, rounds of "core losing HP while the
#   stock pays two builders" 605 (distinct games), 452 of them at the bots.n_max = 6 cap, with 0.3-3.1 of those builders
#   on the core's ring; our core died with 1,108-1,481 Ti in stock (dovre A Fable 2,510/1,990 Ti collected ahead, dovre
#   B TF 3,820/3,010 ahead, aland B TF). Opponents in the same state (rich, sieged by us) held 5.7-12 builders and
#   their cores lived to r1000 in 5/5 distinct games (Clankers tjorn B x2, lofoten A, samso B; TF dovre B).
#   The budget 3: dovre A Fable r278-338, damage ~22 HP/r (net 10.7 + 2.9 heals x 4) needs 6 healers, 3 stood there.
#   Marks: DL bots.siege spawn. 상태: switch.
_p("bots.siege", 0, SWITCH)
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
# board order, the contested ore, the assignment, the chain plan, the task pick)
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
# claim.ghost — "core": the core remembers, per ore, the worker numbers that ended that ore with R_DONE or R_BLOCKED and
#   gives that ore to none of them (dec_claim.assign_greedy; a number taken by a new builder is forgotten). Core side only:
#   a builder given an ore under another builder's live R3 act behaves as in the base (no defer, review B5).
#   Logs (debug.log only): `DL commit claim ghost skip ...`.
#   왜: a worker that ended an ore never takes it again (builder.finished), so a re-opened ore given to it is a ghost claim
#   (53 in 16 of the 35 argument-9 games, 150 rounds each); the core is the one place where every route of a re-open passes
#   (card I1, one owner per resource). 출처: docs/selection-argument-10.md 16 (15 is replaced). 상태: switch (False in the
#   base; "core" in entries.PKG1).
_p("claim.ghost", False, SWITCH)
# claim.rekill — "open": a builder that this turn senses one of my killed titanium harvester tiles (seen lost on its map,
#   MapMem.lost) empty — the tile and its 8 neighbours in its vision, no building on the tile, no enemy spike on the 8
#   neighbours (get_tile_building_id this turn, never the map alone) — and sees the ore closed on the board, sends the
#   existing R_REOPEN once for it (the core opens a closed ore, core_unit.process_reports). Titanium only.
#   Logs (debug.log only): `DL pkg2 rekill open|skip ...` (skip on a change of reason: unseen, own_bld, enemy_bld, spike,
#   notclosed).
#   왜: of my spike-killed tiles 50-64% see the spike leave, but only 6% are built again (T 26%); the rebuilt ones die again
#   61% of the time unless the ring covers them, so M2 goes with M1 (argument 11 1 item 6, 3.2; cards I6 4, H11, 가설).
#   The reopened ore must not go back to the worker that ended it: P5 (claim.ghost "core") is on in both arms (12.5).
#   출처: docs/selection-argument-11.md 3.2, 8 item 5, 12, 13 (verdict-arg10 V4: this turn's sensing only).
#   상태: switch (False in the base; "open" in entries.PKG2).
_p("claim.rekill", False, SWITCH)
# claim.chain_only — True (v32, docs/build-v32-2026-11-29.md 1): a titanium ore whose chain cannot be planned now (no path from
#   a source of mine to the ore within econ.max_chain / max_chain_far) gets no harvester at all: the task ends R_BLOCKED
#   (plan_far) instead of the econ.far_ore "claim_only" harvester. Off: the base (claim_only when the stock >= 300).
#   왜: a harvester raises every build cost by 5% (R-SCALE-01, doc:1334) and gives nothing without a chain (R-HAR-01/02);
#   of 309 of our Ti harvesters (60 server games) 93 were never connected, 73 of them with no chain started, median 12
#   tiles from our core (experiments/2026-11-27-cut-count/README.md 3); claim_only is the plan path that builds exactly
#   those (dec_claim.plan). The builder is free for the next ore at once. 상태: switch (off in BASE26; True in V32).
_p("claim.chain_only", False, SWITCH)
# claim.backoff — N rounds (0 off; v33r 30, docs/build-v33r-2026-11-29.md 2): a builder that sees a harvester or conveyor of
#   mine disappear on a tile inside the reach of a known enemy turret or spike (world_threat spike_reach | line_reach) keeps
#   the tile for N rounds; while it is kept and still in a known reach, the task does not build there again (a harvester:
#   the task ends R_BLOCKED `backoff`; a conveyor: one replan, and the same tile again means no other path: built) and
#   line.rebuild drops it. A harvester job on an ore inside a known turret's firing tiles (line_reach) is not built at all.
#   The chain.path "risk" planner then counts turret firing tiles as reach too.
#   왜: one builder rebuilt the same harvester five times under an enemy turret, each killed 5-9 rounds later
#   (experiments/2026-11-29-zero-conn/README.md M2, 81ea9_game_1); N = 30 = the longest spike life in that sample (8-30).
#   상태: switch (0 in V32B; 30 in V33R).
_p("claim.backoff", 0, SWITCH)
# claim.far_gate — True (v33r, docs/build-v33r-2026-11-29.md 3): the econ.far_ore "claim_only" harvester (no chain) is not
#   built on an ore nearer the enemy core than mine (the plan's max_chain_far case); our half keeps the base's claim_only.
#   왜: on hallands every never-connected harvester of the zero-connected games came from this path (local DL plan_far
#   lines: ore 17,9 / 21,5, path 28 / 20 > lim 12, ti >= 300), none was ever connected and two died to enemy builders
#   (experiments/2026-11-29-zero-conn/README.md M3); claim.chain_only gates our half too (it lowered local Ti built).
#   상태: switch (False in V32B; True in V33R).
_p("claim.far_gate", False, SWITCH)
# claim.cut_idle — v51 (False = off): assign_greedy gives a cut titanium line (an ore lam.on_cut marked) only to a free
#   builder that reported idle (R_IDLE); with none it stays open (medic "cut" then asks for a builder).
#   왜: v51 local cutt senja B: ore (22,17) cut r135, given r139 to a builder busy in another branch, never planned; 21 of
#   40 cuts with the spike gone and >= 150 Ti were never planned (experiments/2026-11-29-v51/cutan.py). 상태: switch.
_p("claim.cut_idle", False, SWITCH)
# chain.ring — the chain plan's step `ring` (dec_claim.ring_step): for the first titanium ore of the board only, after
#   its harvester and chain the builder puts a barrier on every empty tile among the harvester's 8 neighbours (ore
#   tiles, found mines and my core's ring tiles left open), when all of them can be covered and k x barrier price <=
#   harvester price (engine prices; one averted spike kill pays for the ring); else no ring.
#   왜: a building on a tile keeps the enemy from building there (R-BLD-04, my conveyors R-BLD-06) and a spike strikes
#   only its 8 neighbours (R-SPK-01), so a covered ring has no spike spot at distance 1; the first harvester first
#   (early cuts cost more: I6 H4). The prices scale together (R-SCALE-01). The builder turns and the +1% scale per
#   barrier (docs/florent-docs.md:1704) are not priced by the rule.
#   출처: docs/hypotheses-2026-11-25.md B1, E4 (top-6 table rank 2); cards I8 H1, H4, H6, I6 H4 (1단계 가설); the
#   distance-2 answer of R-SPK-04 is the known boundary. 상태: switch (off in the base; entries.RING20, main_ship3d_ring20.py on the v20 base).
#   Build fix 2026-11-25 (docs/build-b1e3fix-2026-11-25.md 1): "the first titanium ore" is the team's first titanium plan of
#   the game, named once by the core (the worker it gives the first titanium ore to; comms.pack_ring_owner, S_NEWNUM bits
#   26-29) and taken by that builder's first task made under the bit (dec_claim.ring_task_init); decided once per task.
#   Entries: RING (on SHIP3D), RING20 (on v20).
#   "mine" (M1, package 2 "가시 막기"): every titanium task (not the first plan only) gets, after its harvester and chain, a
#   mine on every free tile of the harvester's 8 neighbours (ore tiles included; walls, void, buildings, the plan's own
#   conveyor tiles, my core's 4 x 4 block and found enemy mines left out), dec_claim.mine_step / Builder.do_mine. No
#   shut-in rule and no k x price rule; the Ti gate: the balance after a mine stays >= the harvester price (else the ring
#   ends). Ends: done, h_lost, spiked, ti, nostand, fail (3 refused builds on one tile), task (the task left me);
#   defend, emergency, ld and the other branches pause it (DL pkg2 ring pause). Holes after `done` are not laid again
#   (12.2). My own mines are walkable and standable and yield (destroy, then build in the same round) to my conveyors and
#   harvesters (nav, Builder.standable, dec_claim.plan, Builder.do_task: R-MIN-05, R-MIN-09). Logs (debug.log only):
#   `DL pkg2 ring start|head|job|mine|pause|end`, `DL pkg2 mine_yield`.
#   왜 ("mine"): an enemy cannot build anything on my mine's tile (R-MIN-07, probe P41) and an enemy builder that steps on
#   it dies (R-MIN-08); 85-88% of my spike-killed Ti harvesters were killed from a ring tile free when the harvester stood,
#   and 47% of the placers stood on a ring tile; the top teams lay mines (2.16 within Chebyshev 2 of a live harvester).
#   Mines rather than barriers: they do not block my walks (B1 was cut to one map by its shut-in rule).
#   출처 ("mine"): docs/selection-argument-11.md 3.1, 4 (다), 8, 12 (wins), 13 (wins over 12); rules/probe-mines-2026-11-26.md.
#   상태 ("mine"): switch (entries.PKG2, PKG2_NOM2; off in PKG2_BASE, PKG2_NOM1).
_p("chain.ring", False, SWITCH)
# chain.path — the chain plan's path method (dec_claim.PATHS): bfs = the shortest conveyor path (nav.chain_bfs, v14);
#   risk = the bfs path, or, when it runs through the reach of a known enemy spike (world_threat), the cheapest path in
#   which a reach tile costs 1 + the plan's length limit (nav.chain_risk), taken when within the limit and with fewer
#   reach tiles (hypotheses 2026-11-25 A2, a switch until judged: entries.RISK, main_ship3d_risk.py).
#   왜: a conveyor in a spike's reach dies in two strikes (R-SPK-01) and a line laid again there is cut again (A2); the
#   walk already costs spike reach (Dial, defense.spike_cost) but the chain search did not. The reach weight is the
#   length budget itself, not a tuned number: a detour within the budget always beats a reach tile.
#   출처: docs/hypotheses-2026-11-25.md A2 (top-6 table rank 5); card I3 Dial (원문 미확보), I8 H2 (1단계 가설); the
#   bfs method is bots/v14 builder.plan's chain_bfs call.
#   상태: switch (판정 보류: bfs is the base; risk = A2, "스위치로 둠, 더 필요", docs/verdict-arg8.md:19; the status was
#   default until the cleanup of 2026-11-26, docs/cleanup-r1-2026-11-26.md 3).
#   v32 (docs/build-v32-2026-11-29.md 3): "risk" in entries.V32 (a re-planned chain after a cut goes round the spike that cut it).
_p("chain.path", "bfs", SWITCH)
# chain.shield — near my core the chain plan takes the path with fewer open neighbours (spike spots) when it is at most
#   `slack` tiles longer, from round r0 on (dec_claim.shield_path, nav.chain_cost). Value False (off, the base) or
#   (Z, w, slack, r0): inside
#   Chebyshev Z of my core block a free tile costs 1 + (w x open 8-neighbours) // 8; a known enemy spike's reach tile
#   costs 1 + lim more (as chain.path risk). Decision log `chain.shield take`.
#   왜: our belts die near our core (r400 전 코어 체비셰프 4 안 판당 우리 패 14.1 대 이긴 팀 4.0, docs/trunk-line-design-2026-12-01.md
#   1); a spike strikes its 8 neighbours (R-SPK-01) and needs a free tile (R-BLD-04), so a line hugging walls or my other
#   lane has fewer spots to be struck from; two lanes side by side share no spike spot but their ends (O(1)'s twin lanes,
#   docs/build-v98-others-defence-2026-12-01.md 3b). 출처: docs/trunk-line-design-2026-12-01.md 4 (가설, 1단계).
#   상태: switch (off; the test arms are in the design doc 5).
_p("chain.shield", False, SWITCH)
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
# volt.retry — (start, gap, n): the core opens its closed and blocked Voltium ores again when no new Voltium (stock 2 x
#   Voltium + ammo + ammo spent) came for gap rounds, from round start, at most n times (core_unit.volt_retry). Base
#   (100, 60, 3) is v14's rule; v39 (20, 20, 8) with volt.keep.
#   왜: fano v35 losses 4 of 5 built no Voltium harvester at all, 404 hallands/heimaey none either: the enemy's spikes at
#   r4-r11 beside my core cut the first Voltium chain while it was laid (its conveyors died r14-r16), the ore went to
#   volt_blocked on that R_BLOCKED, and the first reopen was at r100 at the earliest. No ammo, no gunner or sentinel shot
#   (doc:1320, doc:1070). A spike stands 15-30 rounds there (vh.py), so a try every 20 rounds meets a gone or known spike
#   (chain.path "risk" detours a known spike's reach). 출처: docs/build-v39-2026-11-29.md. 상태: switch (base rule; V39).
_p("volt.retry", (100, 60, 3), SWITCH)
# volt.keep — with volt.retry: no retry while ammo + 2 x Voltium is at least this (0 = no such gate, the base). The value
#   is defense.rush_ammo (the stock a counter-sentinel waits for), so the retries stop once one home turret can be armed.
#   출처: docs/build-v39-2026-11-29.md. 상태: switch (0; 40 in V39).
_p("volt.keep", 0, SWITCH)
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
#   answer the rule that leans on the order: the adjacent-ore wait).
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
# line.duel.in_vision — baked in (the cleanup of 2026-11-26, docs/cleanup-r1-2026-11-26.md 1; no key any more): the duel rule for
#   enemy spikes in the core's vision that touch my line or ring is the clocked rule (line.duel2's: n_e = 1, the 14-round spike
#   clock, once per enemy spike, a refusal ends it for the game; dec_line.duel, CoreLine). The off value (diagnosis only) and the
#   v10 value (homecut 5.2's rule) were removed.
#   왜: I6 "끊는 유닛을 침", H7 (가설); rule count P18 (a healed spike outlasts one spike), P8 (spike vs spike).
#   출처: v14 line.duel2 (docs/selection-argument-3.md 5.4, 7; server verdict docs/decisions.md 2026-11-22 05:xx, SHIP default;
#   placebo check 16:5x, "효과는 음으로 기움", 가설, as corrected 17:3x) and duel3 "올린다" (docs/decisions.md:899). This is
#   "the base's value kept", not a verdict that the other values are worse: they were never measured on the server.
#   상태: default (baked in).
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
# ring.cover — K1 "입구 고리 덮개" (package 4 "코어 입구 지킴", docs/selection-argument-13.md 3.1, 12.3, 12.10, 13, 14):
#   the core names, one tile at a time (CoreLine.cov_cur, the heaviest first), an empty tile at Chebyshev 2 of its 2x2 block
#   that touches (8 neighbours) a line tile of mine delivering titanium now (world_home.HomeState: an entrance conveyor that
#   held a titanium stack in the last FLOW_WINDOW rounds, or an entrance harvester on titanium, and the line tiles that
#   feed it, traced up from it in the core's vision), with no enemy spike among its 8 neighbours (I8 H2) and not a tile the
#   core keeps for K2 (relink_lost); the nearest home builder (any, a builder with a task too: its task waits) answers on
#   the alert branch: stands orthogonally beside it and lays my mine, when after the mine the stock still pays a harvester
#   at the scale the mine raises (R-SCALE-01). An enemy builder cannot build on my mine tile (R-MIN-07); ending a turn on
#   it costs it 40 HP (R-MIN-08); my builders walk it (R-MIN-05), my builds there destroy it first (R-MIN-09). The core
#   names a tile again whenever it is empty again (no timer).
#   Values: False | "mine_any" (§13, §14.3: the only form; the "mine" form, idle workers only, is not built).
#   왜: the d = 2 band is the nearest band an enemy spike may take (R-SPK-02) and the smallest cut set of every titanium
#   line at the core (I8 H3, I6 5절 요새화, 1단계 가설); 47/89 first spike cuts <= r150 were at d = 2 beside a live line.
#   출처: docs/selection-argument-13.md 3.1, 12.3 (라), 12.10, 13, 14.3. 상태: switch (off in BASE26; "mine_any" in PKG4).
_p("ring.cover", False, SWITCH)
# ring.cover_early — K1's cover also counts the line tiles of a standing line of mine into the core whose upstream holds a
#   titanium harvester, before it delivers (the line tiles traced from my entrance conveyors facing the core, and
#   entrance harvesters, with no line.live filter; only traces that reach a titanium harvester).
#   왜: the first line tile lost to the enemy dies at r11-r99 (13 of 18 by r50), mostly to enemy spikes at Chebyshev 2-4 of my core (v35 losses: 17 of the first three
#   lost line tiles at d 1, 13 at d 2), and K1 waits for the first delivered stack (local fano V34D seed 1: first cover mine
#   r23); an enemy builder cannot build on my mine (R-MIN-07) and one that ends a turn on it loses 40 HP (R-MIN-08).
#   출처: docs/build-v37-2026-11-29.md. 상태: switch (off; on in V37). Needs ring.cover.
_p("ring.cover_early", False, SWITCH)
# ring.cover_volt — with ring.cover_early: a standing line whose trace reaches a Voltium harvester (and an entrance
#   harvester on Voltium) is covered too. 왜: the six server losses with no turret had no Voltium by r150; the enemy's
#   early spikes stood at Chebyshev 2-4 of my core on the Voltium side (fano (5,6) (4,6) (4,7), r4-r11). 출처:
#   docs/build-v39-2026-11-29.md. 상태: switch (off; built for v39, off: local seat-B losses fano, heimaey against v38 that nocov won). Needs ring.cover and ring.cover_early.
_p("ring.cover_volt", False, SWITCH)
# ring.cover_band — v40: K1's cover tiles are the tiles at Chebyshev 2..band of my core block (2 = v39: the d = 2 band only),
#   beside a covered line tile (deliv, and with ring.cover_early the standing Ti lines); one tile at a time as before, the
#   heaviest first, then the nearest band. 왜: the server cuts of the v35 losses (experiments/2026-11-29-v37/cuts_log.txt)
#   took my line tiles at d 1-4 (43 of the first 46 losses) to enemy spikes born at d 2-4; the local cutter CUTT spikes at
#   d 2-6 (experiments/2026-11-29-v40). An enemy builder cannot build on my mine and one that ends a turn on it loses 40 HP
#   (R-MIN-07, R-MIN-08), so a mined tile beside my line is no spike spot (locally CUTT placed 23 spikes before r150
#   against v40log, 39 against v39log, in 6 games each; no CUTT builder died on a mine). 출처:
#   docs/build-v40-2026-11-29.md. 상태: switch (2; 4 in V40). Needs ring.cover.
_p("ring.cover_band", 2, SWITCH)
# ring.cover_near — v44: K1 names its cover tiles nearest band first (Chebyshev 2 of my core block, then 3, then 4), the
#   heaviest first inside a band (v40 cover_band: the heaviest first over the whole band 2..4, the nearer band only on a tie).
#   왜: the d = 2 band is the smallest cut set of every titanium line at the core (I8 H3, the ring.cover note above); the
#   outer band is added cover, not a replacement. With cover_band 4 and the heaviest-first order the d = 3 tiles (5,7) (2,7)
#   took the cover turns r18-22 and the d = 2 tile (6,4) came up only at r29 (local fano, rusht, our seat A, seed 1); its
#   alert took the builder whose task had just dropped on the enemy side, and the raid.pass spike (10,7) r34 plus sentinel
#   (8,7) r35 that v41 built with it (and that pulled rusht's builders into a gunner fight, spending its Ti) never came;
#   rusht pass-spiked my lines at (7,4) r35, (8,2) r40, (5,7) r49, (6,5) r54 and my core died r174 (v41 won r276, seeds 1-4:
#   v43 0 of 4, V43 with band 2 4 of 4). 출처: docs/build-v44-2026-11-29.md. 상태: switch (off; on in V44). Needs ring.cover.
_p("ring.cover_near", False, SWITCH)
# line.hold — baked in (the cleanup of 2026-11-26, docs/cleanup-r1-2026-11-26.md 1; no key any more): C1n, "chain". An enemy
#   spike stands beside a harvester of mine that a builder sees: that builder, when one healer holds it and it reaches a stand
#   tile out of the spike's reach in time, heals the harvester there until the spike or the harvester is gone (dec_line.hold_sense,
#   hold); a core alert for another tile does not take it away (DL keep). A take also needs (a) the harvester's line to reach my
#   core (world_home.line_to_core) and (b) one of its lines with no tile in the 8 neighbours of a known enemy spike (world_home.
#   line_chains, world_threat spike_reach); the hold is let go as soon as (a) or (b) fails (dec_line._line_clear). The numbers are
#   rules: a spike takes SPIKE_DMG every SPIKE_RELOAD rounds (R-SPK-01) and first strikes the round after it is built (R-SPK-05);
#   a heal gives HEAL_HP a round for 1 Ti (R-HEAL-01), not over max HP (R-HEAL-02); a builder moves or acts in a round (R-ACT-01);
#   so one healer holds one spike (16 >= 12 a reload) and the reach check simulates the worst strike phase (hold_in_time).
#   왜: the harvester beside a 1st-place spike died at +7-9 rounds (45/48) and we healed that tile 5/49 times (docs/hypotheses-
#   2026-11-25.md 0 item 4, C1); with the line cut or in reach the hold keeps a producer whose output does not arrive (the
#   Birnbaum order: the cut link first, I6 3절); then only the harvester is struck, and 0.75 Ti a round of heals holds 2.5 a round
#   of delivery (R-HEAL-01, R-SPK-01, R-HAR-02).
#   출처: docs/selection-argument-9.md 8 W3 (124 of the 606 connected takes lost H with the line alive); docs/verdict-arg9.md:13
#   (C1n "넣음": local hits 2, two opponents, wrongly-on 0; the harm pair "보지 못함", :111-112); card I6 3절 Birnbaum. The True
#   value (C1, wrongly on, docs/verdict-arg8.md:17) was removed.
#   상태: default (baked in; v20's value).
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
#   "act" (P1 R3c, docs/selection-argument-10.md 4.1, 6.1, 14.2; docs/build-pkg1-2026-11-26.md): True's knowledge, fire rule
#   and steps with five changes. (1) No hold: reopen_check sends the base reopen as in the base (no R3_HOLD_FLAG message,
#   no core hold). (2) The owner rule (14.2 item 1): the builder that starts an act on H owns H's re-link; no other act
#   starts on H while it is live. A fire goes out only in the builder's report round with a claim on H in its report slot
#   (an R_REOPEN on H whose stamp is the write round XOR dec_line.R3_CLAIM_START; the end of the act sends R3_CLAIM_END);
#   every builder reads both report slots each turn (dec_line.relay_claims) and keeps the owner of each H; the even worker
#   number of the round's report pair starts at once, the odd one the next round unless the even one claimed the same H in
#   the same round (then it yields). The core ignores a claim (dec_line.core_claim_msg). (3) Pause, not end (14.2 item 4):
#   another branch taking a turn of the act pauses it (Builder.commit_step, dec_line.relay_pause); W counts only the rounds
#   the act used the turn. (4) H delivering (Builder.delivered_on over connected_peek) ends the act first in each step:
#   `deliv` (14.2 item 5). (5) A conveyor of mine in another direction on a bundle tile ends it as `race_lost` (14.2 item 2).
#   Bookkeeping: with debug.log, `DL commit relay <fire|start|pause|resume|end|yield> ...` stderr lines (commit_step).
#   왜·출처: argument 10 14.2 (the review R3-R7: the R3 builder relinks faster than the base, 1/53 base relinks in 40 rounds).
#   상태: switch (False in the base; "shadow" in entries.RELAY_SHADOW; True in entries.RELAY20, main_ship3d_relay20.py;
#   "act" in entries.PKG1).
_p("line.relay", False, SWITCH)
# line.relink — K2 "잃은 입구 칸 하나 다시 잇기" (package 4, docs/selection-argument-13.md 3.2, 12.5, 12.10): a conveyor of
#   mine the core saw lost beside an enemy spike (world_home.HomeState.relink_lost, its direction and the line tiles that fed
#   it) is named by the core for re-laying once this round's sensing shows it empty, no enemy spike among its 8 neighbours
#   (espikes_all), in its vision, a conveyor paid for, and a feeder still standing (or a feeder that is itself such a lost
#   tile with a standing feeder up its line); the answering builder lays the conveyor in the lost direction (dec_line.rebuild)
#   unless its own map saw the line's harvester die (G1, `noharv`). The base never names these tiles: a spike-touched tile
#   is no heal alert (make_alerts: "a spike-touched tile dies before an answer arrives") and the rebuild needs the
#   answering builder's memory of the tile (ld["was"]).
#   Values: False | "core".
#   왜: I6 H11 (다시 잇는 때 = 위협이 떠남 + 생산자가 삶, 1단계 가설); 36 empty cases with a live upstream in 60 games.
#   출처: docs/selection-argument-13.md 3.2, 12.5, 12.10. 상태: switch (off in BASE26; "core" in PKG4).
_p("line.relink", False, SWITCH)
# line.live — "stack" (v32, docs/build-v32-2026-11-29.md 2): the core knows which of its line tiles carry titanium from a live
#   harvester: every conveyor / splitter of mine in the core's vision that holds a titanium stack this round is marked
#   (get_stored_resource), and a line tile is live while its last titanium stack is at most LIVE_WINDOW rounds old (a
#   titanium harvester of mine in vision is live while it stands). K1's delivering tiles (HomeState.deliv) are then traced
#   up from the delivering entrances through live tiles only (no dead side branch), and K2 names a lost conveyor only when
#   it was live when lost (no dead line is re-laid). LIVE_WINDOW = 4 x FLOW_WINDOW: a harvester outputs one stack every 4
#   rounds to the least recently used of up to 4 accepting neighbours (doc:1223), so a fed tile holds titanium at least
#   once in 16 rounds. Values: False | "stack". Needs home.sense and K1 or K2 to act.
#   왜: K1 laid 28/326 mines beside dead side branches and K2 re-laid 111 dead-line tiles (751 Ti): the core did not know
#   which entrance lines have a live titanium harvester upstream (docs/verdict-arg13.md 14, 22, 34).
#   상태: switch (off in BASE26; "stack" in V32).
_p("line.live", False, SWITCH)
# line.relink_fix — True (v33r, docs/build-v33r-2026-11-29.md 1): K2 with the facts as of before the cut. (a) a conveyor
#   lost to an enemy builder's hit (no spike beside) is kept for re-laying too; (b) a lost conveyor that was in last round's
#   delivering set (HomeState.deliv) counts as live; (c) a feeder that was live in the round before the cut stays a feeder
#   for RELINK_LIVE0 rounds (the line upstream of a cut may stop carrying titanium); a lost tile whose feeders the core did
#   not see is relinked on its own liveness for that time instead of ending `gone` at once; (d) builders record the
#   harvesters that deliver every round with no loss in sight (line.rebuild's reopen also covers a harvester cut before
#   the first output-period check). Needs line.relink.
#   왜: 23 cuts within 5 of our core, 4 relinked, 10 with no conveyor laid again (experiments/2026-11-29-zero-conn M1).
#   상태: switch (False in V32B; True in V33R).
_p("line.relink_fix", False, SWITCH)
# line.live_volt — line.live counts a Voltium stack (and a harvester on Voltium) as live, as titanium. Without it a
#   Voltium line is a dead branch for line.live: its conveyor lost beside an enemy spike is never re-laid by K2 (dead_skip)
#   and its feeders do not count as standing. 출처: docs/build-v39-2026-11-29.md (world_home._live_sense / _live_set read
#   only ResourceType.TITANIUM). 상태: switch (off; on in V39).
_p("line.live_volt", False, SWITCH)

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
#   against what leaving costs the economy); the builders' question (spend_ok) asks the same method.
#   왜: the decision has a method slot so that a new rule is one function in dec_strike (architecture 4.1, 12 item 3).
#   출처: bots/v14/strike.py PREP (`stock < depart_volt`), as v15 dec_strike.depart_threshold. 상태: default
#   (threshold; any other method is a switch until judged).
#   fold (hypotheses 2026-11-25 E3 + A3, a switch until judged: entries.FOLD, FOLD20, main_ship3d_fold20.py): the threshold, and
#   the core neither leaves nor sorts Voltium first while my installed titanium harvesters (the R_DONE-closed titanium
#   ores, less those my core sees lost, plus the standing harvesters whose R_DONE is not out yet that a builder's
#   heartbeat names) are fewer than the enemy titanium harvesters known (my core's sight and the builders' heartbeats,
#   titanium only by map memory): core_unit.ti_installed, dec_strike.fold_step. A tie does not fold; the fold starts after
#   FLOW_WINDOW rounds in a row of "behind" and ends at the first round of "not behind" (build fix 2026-11-25 b1e3fix,
#   docs/build-b1e3fix-2026-11-25.md 2: the count only lags the truth, a window at the end added to the lag). The
#   heartbeat carries the extras in the sender field's free bits only once a builder knows an enemy titanium harvester
#   (comms.HB_EXT, HB_PEND; dec_strike.fold_heartbeat), so the store is the base store before that. Entries: FOLD20.
#   왜: the longer clock should not race (I7 H6, H5; I5 H1, 1단계 가설); the measure is ours, no other team's number.
#   The test before (my inflow, an exponential mean from 0, against harvesters seen x HARV_OUT) set a lagging measure
#   against one that does not lag and a delivery against an installation: 7/16 misfires against a weak opponent.
#   출처: docs/hypotheses-2026-11-25.md E3, A3 (top-6 table rank 6); R-HAR-02; docs/selection-argument-9.md 6.4, 8 W6
#   ((가′) installed against installed, titanium only), 9 item 2 (the local threshold).
#   상태: switch (판정 보류: threshold is the base; fold = E3, FOLD20 "스위치로 둠", docs/verdict-arg9b.md 3절; the status was
#   default until the cleanup of 2026-11-26, docs/cleanup-r1-2026-11-26.md 3).
_p("strike.depart", "threshold", SWITCH)
# strike.finish — v49 (False = off, the base). Needs raid.order "entrance". (ammo_open, ammo_tl, cap, keep): the finish gate
#   is open while the raider has seen the enemy core (not a mirror guess) and knows no enemy sentinel or gunner within
#   r2 64 of a core tile; "tl" (turretless) when it has never known an enemy sentinel or gunner at all. While open and
#   ammo + 2 Voltium >= ammo_open (ammo_tl when tl) and Ti >= sentinel + keep, the raider builds a finishing sentinel at
#   Chebyshev 3-4 of the enemy core block (a core tile on its line, out of enemy spike reach), up to cap of them, and
#   heals it. While closed the siege is light: siege.keep (1, r0, r1, 1, 1) unless Ti >= sentinel + harvester + 2
#   spikes (slack). A sentinel whose line holds an enemy core tile fires without the squad's fire bit while no squad
#   is placing (phase PREP or GO), and shoots a builder beside that core first when the core did not lose HP over the
#   last 4 rounds (a healer: 40 HP = 3 shots; 18 - 8b per 2 rounds, experiments/2026-11-29-econ-theory).
#   왜: experiments/2026-11-29-fluid-strategy/README.md 2.3: we hit the enemy core in 9/49 games vs top teams and
#   converted 8; the window signal is no enemy turret by the core; Clankers builds no turrets and was core-killed in
#   14/134. 출처: same, R-SEN-01, doc:1706. 상태: switch.
_p("strike.finish", False, SWITCH)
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
# gate.flow — the inflow forecast in the departure gate (v10).
#   왜: I6 H5 (가설). 출처: docs/selection-argument-homecut.md 7 (not in any upload). 상태: switch (off).
_p("gate.flow", False, SWITCH)
# gate.reserve2 — every builder holding a live alert stays home on departure.
#   왜: I6 H5, I1 reading (가설); fixes the refutation of the removed gate.reserve (v10). 출처: docs/selection-argument-2.md 5.4, 7; local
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
# turret.rotate — v45 (False = off, the base). A gunner whose facing line holds no enemy turns (ct.rotate, 10 Ti, doc:1147)
#   to a line on which an enemy turret in its vision is its first target (ct.can_fire_from), sentinels first, then
#   gunners, spikes, launchers, the nearest to me first. 왜: local v44 vs rusht heimaey seat B (docs/build-v45-2026-11-29.md):
#   my gunner (19,11) faced south from r136 while the enemy sentinel (17,9), two diagonal steps away (r2 8 <= 13), shot
#   my core r141-551 (63 shots); my gunner (22,8) faced east while the enemy sentinel (21,8) beside it shot my core from
#   r185. Ammo stood at 812. A turn costs 10 Ti against a counter-sentinel's 87 (scale 2.9) and kills a 40 HP sentinel in
#   6 shots of 7 (doc:1080). No gunner in the code ever rotated. 출처: docs/florent-docs.md:1080, 1147, 1430 (규칙). 상태: switch.
_p("turret.rotate", False, SWITCH)
# turret.face_multi — v49 (False = off). At build time a turret's (tile, facing) among those that still cover the
#   original target is the one whose raw line (ct.get_attackable_tiles_from) holds the most threat tiles (known enemy
#   turrets, enemy builders in sight; for the strike sentinels also the enemy core's Chebyshev-1 ring); ties keep the
#   base choice. A sentinel cannot rotate (R-SEN-01) and a gunner turn costs 10 Ti (doc:1147), so the build is the free
#   choice. 왜: experiments/2026-11-29-alex-imitate/README.md 2.3 (his calculateDefensiveDirection); v45 heimaey B: the
#   enemy sentinel (17,10) on no gunner's line shot 33 times. 상태: switch.
_p("turret.face_multi", False, SWITCH)
# turret.rotate_cover — v49 (False = off). turret.rotate's turn only toward an enemy sentinel or gunner that no other
#   sentinel or gunner of mine in my sight has on its line, while Ti >= 10 + a sentinel's price, at most once per 25
#   rounds per gunner. 왜: v45's rotate turned 11 times a game (110 Ti) toward any turret, spikes included, and lost
#   earlier (docs/build-v45-2026-11-29.md). 상태: switch.
_p("turret.rotate_cover", False, SWITCH)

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
#   4); cards I6 H1, I7 H2, I4 H5 (1단계 가설). 상태: switch (off in the base; entries.SENTINEL; its entry file main_ship3d_sentinel.py was removed 2026-11-26).
_p("defense.sentinel_first", False, SWITCH)
# defense.rush — the anti-sentinel-rush answer (v34d, docs/build-v34d-2026-11-29.md): an enemy sentinel or gunner within
#   rush_r2 of my core is answered first by a counter-sentinel on its line (with rush_ammo in stock; the home sentinel
#   fires at once, defend.home_fire) or spikes beside it (rush_spikes of them), whichever the walk plus the kill time
#   makes sooner, each on a tile off every known enemy firing line and spike reach, then by home builders attacking it from
#   an orthogonal neighbour while titanium keeps a spike's price + rush_keep; the eco gate (b.eco) does not stop it, and
#   a builder that started the answer keeps it (promise slot Builder.rush, opened and closed in commit_step) ahead of
#   line.hold until the target is gone or rush_idle rounds pass without a step of it; while my core sees such a turret
#   within rush_r2, its builder spawn keeps a sentinel's price in the stock (defend.core_reserve).
#   왜: a spike strikes every enemy building on its 8 neighbours for 12 every 4 rounds with no ammo (R-SPK-01, R-SPK-03,
#   doc:1708), so two spikes kill a 40-HP sentinel (doc:1706) in 2 strikes (first strike the round after the build,
#   R-SPK-05), for 2 x 20 Ti; a sentinel hits only the tile it aims at, on its fixed line (R-SEN-01, R-TUR-02), so a spike
#   off that line is not shot by it; a gunner needs ammo (4 a shot, doc:1070; we often have none) and has 25 HP; a builder
#   hit is 2 dmg for 2 Ti (doc:1016, R-ATK-02). v32 server losses: 13 of 33 by sentinels 2-5 tiles from the core
#   (experiments/2026-11-29-v32-losses/README.md M1). 상태: switch (V34D).
_p("defense.rush", False, SWITCH)
# defense.rush_r2 — squared radius round my core (its corner tile) within which an enemy sentinel/gunner is a rush target.
#   왜: a sentinel reaches 5 straight / 4 diagonal (R-TUR-02): from the far core tile, diagonal 4 is r2 50 from the corner,
#   so 64 holds every sentinel that can reach the core and a tile more. 출처: R-TUR-02 (계산). 상태: undecided.
_p("defense.rush_r2", 64, UNDECIDED)
# defense.rush_spikes — my spikes beside a rush target before it counts as answered.
#   왜: 40 HP / 12 a strike: 4 strikes for one spike (13 rounds), 2 strikes for two (5 rounds); a third adds no strike
#   saved. 출처: doc:1706, doc:1708 (계산). 상태: undecided.
_p("defense.rush_spikes", 2, UNDECIDED)
# defense.rush_keep — titanium above a spike's price below which a builder does not attack a rush target (the spike first).
#   왜: the spike does 12 / 4 rounds for one payment, the attack 2 for 2 Ti each turn: the stock goes to the spike first.
#   출처: doc:1016, doc:1708 (계산). 상태: undecided.
_p("defense.rush_keep", 10, UNDECIDED)
# defense.rush_idle — rounds without a turn of the answer after which the promise slot closes.
#   왜: a slot no turn feeds must not hold the builder from line.hold. 출처: none (bookkeeping). 상태: undecided.
_p("defense.rush_idle", 6, UNDECIDED)
# defense.rush_ammo — ammo in stock before the rush answer builds a counter-sentinel (on the target's line, walls do not
#   stop it: R-SEN-03), and the home sentinel fires at once (defend.home_fire, not the salvo's hold).
#   왜: 3 shots of 10 kill a 40-HP sentinel (doc:1070, doc:1706); 40 leaves one shot to spare. 출처: same (계산).
#   상태: undecided.
_p("defense.rush_ammo", 40, UNDECIDED)
# defense.rush_heal_keep — while my core is hurt, titanium left above the price of a rush spike or sentinel (for heals).
#   왜: a heal is +4 HP for 1 Ti (R-HEAL-01), an answer takes its walk plus 5-13 rounds against 9 a round per sentinel
#   (doc:1706): 30 Ti heals 120 HP, about that time against one sentinel. v34d vs rusht heimaey (2026-11-29): with
#   ~60 Ti every builder walked to a spike and the core, healed in v34e, died at r94 (v34e r276). 출처: same (계산, 관측).
#   상태: undecided.
_p("defense.rush_heal_keep", 30, UNDECIDED)
# defense.bank — v41 (0 = off). With defense.rush on: while my memory holds an enemy spike, sentinel or gunner within
#   rush_r2 of my core, and for this many rounds after the last such sighting, a task build (Builder.do_task) leaves the
#   rush answer's price in the stock (a sentinel's while the ammo is >= rush_ammo, else a spike's; defend.rush_bank), and
#   the rush counter-sentinel is built at its own price while the core is hurt (no rush_heal_keep on top).
#   왜: local v39 vs rusht heimaey (docs/build-v41-2026-11-29.md): the second wave found Ti 9-28 against a sentinel price
#   near 90 (scale about 3: 50 conveyors, 7 harvesters, 4 builders, 2 gunners, doc:1334) with 1152 ammo in stock; every
#   Ti had gone to task conveyors while enemy spikes stood at Chebyshev 2-4 of the core (r137-178). With no enemy turret
#   near my core it is 0, so a game without a rush is unchanged. 출처: same (관측, 계산). 상태: switch.
_p("defense.bank", 0, SWITCH)
# defense.rush_free — v43 (False = off, the base). The rush answer (defend.rush) leaves out of its spike and
#   counter-sentinel tiles those that hold a builder bot I see (either team, defend._bot_held). 왜: no building goes on a
#   tile with a unit on it; local v43log vs rusht heimaey A (docs/build-v43-2026-11-29.md): an enemy builder mending its
#   sentinel stood on the chosen spike tile (7,11) r88-107 and two of my builders waited at its stand tiles with 100-190
#   Ti (can_build_spike False every turn) while that sentinel shot my core. 출처: same (관측). 상태: switch.
_p("defense.rush_free", False, SWITCH)
# defense.far_walk — v116 (False = off, the base). The anti-turret answer (defend.defend) counts a gunner / spike spot
#   only when one of its stand tiles is reachable by a walk that stays inside defend's own circle (core walk distance
#   <= heal_radius + 6, the "far" gate of the same function); with no such spot the builder does not take the answer
#   (way out "unreach") and the turn goes to the next branch. Mark: `DL defense.far skip|spot` when the choice differs
#   from the base's (the base would walk / would walk to another spot).
#   왜: defend returns "far" for a builder outside that circle, so a walk that leaves it can never reach its stand tile:
#   the builder steps out (defend), the next branch steps it back in, defend steps it out again. Server v70-v80 tjorn B
#   vs Clankers (10 games, all lost on Ti collected): our builders spent 55-94 % of their rounds at core distance 14/15
#   and crossed that edge 521-3,387 times a game, while the stock sat at 500-2,800 Ti for 255-925 rounds (150 Ti
#   collected); locally the faithful clk78_tjorn_B game shows every builder in `defend go (12,17) to (9,17)` (an enemy
#   spike by our dead first harvester) whose only walk goes round the north of the map.
#   출처: docs/build-v116-ti-hoard-2026-12-01.md 1–2 (관측). 상태: switch (per-map overrides only).
_p("defense.far_walk", False, SWITCH)
# defense.stale — v118 (False = off, the base). The anti-turret answer's target list (defend.threats) counts an enemy
#   spike's touch of my conveyor / harvester only while that building is not known to be gone (defend._stale). A spike
#   whose every touch is gone is no target (sentinels / gunners near the core and touches of the core are the base's).
#   "core": the core names, in turn, the tiles where its own memory saw my conveyor / harvester disappear and holds no
#   building now (S_ENEMY threat fields, kind 3, only on a round they are free: no threat of its own, no track.share
#   tile); a builder drops a touch of such a tile when that word is newer than its own last sight of the tile.
#   "core_far": as "core", but such a spike stays a target (it still bars the ore of the dead building) and is answered
#   only from a stand tile reached inside defend's circle (the defense.far_walk pick for that target alone; mark
#   `DL defense.stale dead` once, then `DL defense.far skip|spot` when the pick differs from the base's).
#   True ("kill", tried and not adopted): the tile has not been in this builder's vision for longer than ceil(max HP / 12)
#   x 4 rounds (harvester 12, conveyor 8; SPIKE_DMG every SPIKE_RELOAD, R-SPK-01), counted from the later of that sight
#   and the round the builder first held the spike (wrong while another builder heals it: the v118 mirror).
#   Mark: `DL defense.stale drop r<R> b<k>@<birth> u<id> <building tile> t=<spike> age=<rounds unseen>` once per spike and
#   builder.
#   왜: a builder's memory clears a building only when it sees the tile empty (mapmem.sense), so a builder that walked
#   away keeps answering a spike beside a harvester that died long ago. Local clk80_tjorn_B (faithful, seed 1): every
#   builder's target r20-r999 is the spike (12,17) by its memory's harvester (13,16) (id 545313927), which the replay
#   shows destroyed at r85; the walk to that answer is the v116 far-edge loop. With no heal (a healer sees the
#   building), a spike destroys it within the kill time, so an answer from a builder that has not seen it for longer
#   comes after it is gone.
#   출처: docs/build-v118-stale-defend-2026-12-01.md (관측, 계산). 상태: switch (per-map overrides only).
_p("defense.stale", False, SWITCH)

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
# defense.heal_hold — v35b (0 = off, the base). With defense.rush on: a builder beside my core does not heal it while the
#   core has >= heal_hold HP, a rush target is known (defend.rush_targets) and the stock is below spike + rush_heal_keep;
#   it stays beside the core (Builder.heal_hold, asked by emergency and the turn-end heal_adjacent). 왜: a heal is +4 HP for 1 Ti at any HP (R-HEAL-01, not scaled), so the
#   heals spent each Ti as it came and the rush answer (spike at Ti >= spike + rush_heal_keep while the core is hurt)
#   never paid: local v34d vs rusht tjorn 453 Ti of heals by r242, Ti 11-20 from r90 (experiments/2026-11-29-v35b).
#   An earlier v35b arm that cleared the hurt bit instead (the builders left the core) lost heimaey r96 against r194.
#   출처: docs/florent-docs.md:1028, R-HEAL-01 (계산). 상태: switch.
_p("defense.heal_hold", 0, SWITCH)
# defense.heal_free — v43 (False = off, the base). Builder.emergency walks a builder to the core's ring tiles that hold
#   none of my other builders (and around them), not to the nearest ring tile. 왜: local v42 vs rusht heimaey seat A
#   (docs/build-v43-2026-11-29.md): the walk with danger costs sent all three builders to the one ring tile (5,5) out of
#   the enemy sentinel lines; the first stood there and healed, the other two waited behind it (go_inner's yield, which
#   never ends while the first stays) for r67-96, so one builder healed (+4 a round, R-HEAL-01) against three sentinels
#   (27 a round, doc:1706) and the core fell from 446 to 110 by r84 (v41 at the same rounds: three healers).
#   Second part: an even-numbered builder that the rush answer keeps for the heal (defend.rush heal_first, half and
#   half) is not taken by the base answer in defend.defend (it walked every builder off the core r85-104, no heal).
#   출처: same (관측, 계산). 상태: switch.
_p("defense.heal_free", False, SWITCH)
# defense.heal_budget — v45 (False = off, the base). With defense.rush on: while an enemy sentinel/gunner that reaches my
#   core (attack r2 from a core tile: sentinel 32, gunner 13, doc:1370) is a rush target and the stock is below the rush
#   answer's price (a counter-sentinel while the ammo is >= rush_ammo, else a spike + rush_heal_keep; the same choice
#   as defend.rush), a builder does not heal my core while its HP is above what it needs to live until that price is
#   paid from the passive income alone and the answer has killed: dps x ((price - Ti) / 2.5 + walk + kill), dps 9 a
#   sentinel and 7 a gunner, walk isqrt(rush_r2), kill 5 rounds for a sentinel (3 shots, reload 2) and 13 for a spike
#   (Builder.heal_hold, defend.heal_budget). 왜: local v44 vs rusht heimaey seat B (docs/build-v45-2026-11-29.md): one
#   enemy sentinel (17,9) shot my core from r141, the heals took 152 Ti in r150-200 against the 125 of passive income
#   (Ti 3-52 to the end) and the counter-sentinel (87 Ti at scale 2.9, ammo 812 in stock) was never paid; each heal
#   buys 4/9 of a round, the answer ends the 9 a round. A rule from the game's rates (doc:943, 1028, 1092), no tuned
#   number. 출처: docs/florent-docs.md:943, 1028, 1092, 1370 (계산). 상태: switch.
_p("defense.heal_budget", False, SWITCH)
# defense.sen_face — the rush answer counts a target as answered by my sentinel only when the target is on that
#   sentinel's facing line within reach (5 straight, 4 diagonal); a sentinel whose facing my memory lacks counts on any line
#   (the v34d check).
#   왜: a sentinel hits only the tiles of its facing line and cannot rotate (R-SEN-01, doc:1092, doc:1147); v34d counted a
#   target on any of a sentinel's 8 lines as answered, so a second rush sentinel beside a home sentinel facing elsewhere
#   got no answer (The Flotte senja v35: six enemy sentinels r82-93, two of ours, Ti 474 and ammo 600 at r79).
#   출처: docs/build-v37-2026-11-29.md. 상태: switch (off; on in V37).
_p("defense.sen_face", False, SWITCH)
# defense.watch — the approach answer: a home builder (within heal_radius + 6 of my core) that sees an enemy builder within
#   rush_r2 of my core, not on a home sentinel's facing line, builds a sentinel whose facing line holds that builder's
#   tile, while my home sentinels (within rush_r2 + 16) number fewer than this value, the ammo is at least rush_ammo and the
#   stock keeps a harvester's price after it (no core reserve: tried, no change). 0: off. The sentinel tile is at Chebyshev 2 or more from the core block,
#   off every known enemy firing line and spike reach, and at most WATCH_WALK steps away.
#   왜: a rush sentinel fires the round it is placed (core damage the next round in 8 of the 13 v35 core losses) and kills
#   a 40 HP sentinel or builder in 3 shots (18 a shot, reload 2, doc:1706); an answer that starts after the enemy turret
#   stands is late (R3: 4 losses, ours 1-17 rounds after theirs). A sentinel standing on the approach line shoots the
#   builder that carries the rush, and the turret it places on that line in the round it is placed. A gunner or sentinel
#   with no ammo does nothing (doc:1320), hence the ammo gate.
#   출처: docs/build-v37-2026-11-29.md. 상태: switch (0; tried 1 locally: B-seat heimaey lost to v34d with Ti 860/4440, so
#   off in V37).
_p("defense.watch", 0, SWITCH)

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
# mines.raid (v95) — the walks that had no mine check (race orders and their keepers, race trees, throw.raid raiders) check
#   the next tile the same way (mines.step_guard): an enemy mine there is attacked, not stepped on.
#   왜: Clankers lays its mines in its own half (368 of 376 in 474 server games v60-v71), 64% of them kill one of my
#   builders within a median 4 rounds of laying (242 builders); 132 of those were walking, not landing
#   (docs/build-v95-clankers-mines-2026-12-01.md 1). 출처: experiments/2026-12-01-v95-clankers-mines/rules_table.txt.
#   상태: switch.
_p("mines.raid", False, SWITCH)
# mines.react (v99) — (rad, keep, cap, walk): a home builder that sees an enemy builder within Chebyshev rad of my core
#   block lays a mine on its next tile (heading, then nearer my network, then the other empty orthogonal neighbours) when
#   it stands beside that tile (walk 1: after one step), at most cap mines per enemy builder per builder of mine, keeping
#   keep Ti and, under a turret threat, the threat R* (rmine.py).
#   왜: Clankers' mines are reactive: 242 of 376 killed our builder, 160 laid beside a standing victim that stepped on it
#   a median 4 rounds later; our pre-laid mines kill 2 % (docs/build-v99-reactive-mines-2026-12-01.md 1).
#   출처: experiments/2026-12-01-v99-reactive-mines/study_summary.txt. 상태: switch.
_p("mines.react", False, SWITCH)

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
# raid.off — package 3 part C1 "원정 가시": the core names one idle worker the raider (not a board claim owner, pulser,
#   cull, squad or home holder; argument 12 14.1: also a worker whose last busy heartbeat came from an explore, guard or
#   sweep turn, flagged by comms.HB_ROAM, written only with raid.off on; R_IDLE first, then the lowest number) on the
#   first round with no economy map, an enemy core known or guessed
#   and my core not losing HP over alarm_hold (clock_rho 0); one raider a game, never again after its end (dead, hit,
#   nocand, nopath). The raider's promise slot (Builder.rd) opens and closes only in Builder.commit_step; its turn comes
#   after defend, emergency and ld and before pulse in the builder's chain (state "raid"); it finds its targets by its
#   own sight (spikes.raid_off: _raid_find when its sense added an enemy chain tile, every 5 rounds, or within Chebyshev 3
#   of the enemy core) and places a spike when Ti >= spike + harvester (engine prices). The core gives it no ore, no
#   squad seat, no home alert. Logs: `DL pkg3 raid ...` (debug.log), decision-log dots raid.off name / spike.
#   왜: the top teams place attack spikes beside our economy in 93% of non-oresund games, we in 3% (I6 2 interdiction
#   proxy, I8 H1 exchange; all stage-1 hypotheses). 출처: docs/selection-argument-12.md 3.1, 12.2, 12.6, 12.8-12.10, 13.1,
#   13.3, 14.1; docs/build-pkg3-2026-11-27.md. 상태: switch (off; never on together with raid.dry: as_cfg and
#   tools/params_lint.py refuse it).
_p("raid.off", False, SWITCH)
# raid.pass — package 3 part C2 "지나가며 가시": a builder that is not the raider, in the enemy half (nearer the enemy core
#   block than mine), on an explore, guard or sweep step or the squad's rally wait, places a spike on an orthogonal
#   neighbour that keeps spikes.raid_rule when Ti >= spike + harvester (+ the salvo's titanium when it is a squad member in
#   GO or later) instead of that step. Task, defend and ld turns are left alone (`pkg3 pass skip`). Logs `DL pkg3 pass ...`,
#   dot raid.pass spike.
#   왜: our builders that reach the enemy half stand beside a raid tile with the Ti gate open in 62% of games and place
#   nothing (argument 12 count 3c). 출처: docs/selection-argument-12.md 3.2, 12.6, 12.8, 12.10 C2, 13.3.
#   상태: switch (off).
_p("raid.pass", False, SWITCH)
# raid.pick — v33 (C1' of argument 12 15.1, 16.3; docs/build-v33-2026-11-29.md): "roam" = v31's C1 (the core names an idle
#   or exploring founding builder); "spawn" = the core spawns a dedicated raider once the C1 conditions hold, the economy
#   builders (n_eco, the raider left out) are at target_builders, a free number < n_max exists and Ti >= builder +
#   harvester + reserve_ti (the next harvester is not starved); the raider is named the round it is born.
#   왜: the roam raider was a founding builder that would soon get ore work (counterfactual G median 4); its economy delay
#   was most of C1's cost (docs/verdict-arg12.md). 출처: docs/selection-argument-12.md 15.1, 16.3, 16.9 B2. 상태: switch.
_p("raid.pick", "roam", SWITCH)
# raid.order — "core" = v31 (nearest the enemy core block first); "ring" = enemy harvesters beside the tile first, then
#   enemy chain tiles beside it, then nearest me (argument 12 15.2: gain per spike ring 107 vs cut 46). 상태: switch.
_p("raid.order", "core", SWITCH)
#   "entrance" (v47, spec B of experiments/2026-11-29-top7-study/README.md 5): the raider's spots are the enemy core
#   block's Chebyshev-2 ring (then 3), the tile covering the most spawn-ring tiles not yet covered plus enemy chain
#   tiles first, inside enemy spike reach too (spikes._siege_off / _siege_find; raid.pass keeps raid_rule).
#   왜: top-7 games, r200 siege spikes (r2 <= 64 of the enemy core) winner > loser 194 vs 51; Clankers 6.7 a game, we
#   2.3; far enemy-line spikes do not separate (paired_sides.txt, spike_split.txt). 상태: switch.
# siege.keep — v47, with raid.order "entrance": False or (n, r0, r1, cap, hv): while r0 <= r < r1 the raider keeps >= n
#   siege spikes (mine, Chebyshev <= 3 of the enemy core block) alive, re-placing a killed one, and places more up to
#   cap when Ti >= 3 spikes + harvester (below n: spike + hv x harvester; a hurt siege spike beside the raider is healed
#   first; no spot under two enemy spikes); with raid.pick "spawn" a dead raider is spawned again 20 rounds later while
#   r < r1, and a hit on my core does not end the raid inside the window. 출처: the same study (M2; siege_defense.txt:
#   the siege spikes die to the defender's spikes 66-77%, the side that re-places wins). 상태: switch (False).
_p("siege.keep", False, SWITCH)
# raid.sd — with raid.pick "spawn": the raider self-destructs at the first of its raid's end (hit, nocand, nopath) and
#   this round (0 = only at the raid's end), removing its +20 from our cost scale (R-SCALE-06, P47).
#   출처: docs/selection-argument-12.md 16.3. 상태: switch (0).
_p("raid.sd", 0, SWITCH)
# raid.spawn_after — v33b, with raid.pick "spawn": False (spawn as soon as v33's conditions hold, r4 in the 12 local games)
#   or (n, R): the raider is spawned only once the core sees >= n of my Ti lines delivering into it (HomeState.n_live_in:
#   entrance conveyors with a titanium stack within FLOW_WINDOW, entrance Ti harvesters; needs ring.cover or line.relink)
#   or at round R, whichever first. 왜: v33's r4 spawn took a builder's cost and +20 scale from the opening (local r150
#   connected Ti 1.90 vs v32b 2.90, docs/build-v33-2026-11-29.md). 상태: switch (False).
_p("raid.spawn_after", False, SWITCH)
# raid.again — v33x, with raid.pick "roam": False (v31: one raider a game) or R: after a raider's end (dead; hit: the name
#   went back; its own nocand / nopath) another raider is named by the same C1 conditions while r < R, never a worker
#   that already raided (its rd_done), at least 40 rounds after a nocand / nopath end, and only when >= 2 other
#   workers stay home (not the candidate, not pulsing, not in the squad; the home-defence guard: the raider is never the
#   last home builder). Each re-name logs `raid name ... again=k`.
#   왜: v32's one roam raider killed 516 enemy buildings by b+9 in 35 server games (experiments/2026-11-29-server-v31v32);
#   argument 12 12.9 left a second raider as a hypothesis. 출처: docs/build-v33x-2026-11-29.md. 상태: switch (False).
_p("raid.again", False, SWITCH)
# raid.eco_keep — v35b: titanium a C1 raider's spike (spikes._raid_off) and a C2 pass spike (spikes._pass_spot) leave
#   above spike + harvester (0 = v33x). 왜: the home economy builders pay a harvester or a conveyor from the same stock;
#   with the v33x gate a raid spike is bought the round the stock reaches spike + harvester, so our lines wait. Local
#   ledger (experiments/2026-11-29-v35b/ledger.py, v34d seat A, 12 games, r<300): raid spikes 2465 Ti (11% of all
#   spending, +10% cost scale each while alive), 793 Ti of them destroyed within 40 rounds; enemy entities they killed
#   713 Ti at base cost. 출처: 계산 (ledger_log.txt). 상태: switch (0).
_p("raid.eco_keep", 0, SWITCH)
# nav.launcher — package 3 part C3 "런처 곁 피하기": a known enemy Launcher's 8 neighbours (MapMem.lau_adj) get the spike
#   path cost; the walk (nav.walk_bfs) leaves them out while another walk exists (with c3.narrow's spike reach first,
#   then alone) and takes the forced walk through them only on a mandatory branch (task, defend, emergency, ld, hold,
#   squad; the optional raid, pass, explore, sweep and guard get no walk); the stand sets (Builder.narrow, spikes.stands,
#   defend's walk distances) drop them; a builder that starts its turn on one steps off first (state "stepoff"). Not on
#   economy maps. Logs `DL pkg3 lau known|avoid|forced|refuse|stepoff|noexit|stand_drop`, dots nav.launcher *.
#   왜: 149 of the 162 enemy-mine deaths of our builders in the count sample were throws, 131 from beside a live enemy
#   launcher; a Launcher picks up only from Chebyshev 1 (R-LAU-05, P45) and does not run in its build round (R-LAU-06, P46).
#   출처: docs/selection-argument-12.md 3.3, 12.4, 12.5, 12.10 C3, 13.2. 상태: switch (off).
_p("nav.launcher", False, SWITCH)
# nav.known_terrain — v139: a builder's map memory starts with the static walls and pit of the rotation map (kterr.py:
#   mapid's map name -> enddump_data.BOARD), so every search that read an unseen tile as open ground (nav walks,
#   spikes.spot_ok, Builder.standable, foetrack._dist, chain plans, defend's walk distances) and the throw.raid raider's
#   passable (no map memory: the board itself) no longer plan through or onto a wall it has not seen. Empty and ore tiles
#   stay unknown (ore discovery and the symmetry vote as before); a seen tile that differs from the board takes the
#   preset back out. Off the 15 maps (no name) nothing changes. Mark `DL nav.known_terrain load map=<name> walls=<n>`.
#   왜: dovre B d85551c5 g6 (docs/review-dovre-b-d85551c5-2026-12-02.md 2): the raid.off raider picked the wall (14,8) as
#   its target and walked into the dead end (11,1); the maps are fixed and fully known (maps/*.map26).
#   "raid": only a raid.off raider, from its first raid turn (spikes.raid_off), and the throw.raid raider; every other
#   builder keeps the base's memory (v139 4: with True the home builders' job choice moved too - dovre B ring.cover
#   mines, SPIKER s1-2 W->L).
#   출처: docs/build-v139-nav-fixes-2026-12-02.md. 상태: switch (off).
_p("nav.known_terrain", False, SWITCH)
# nav.bump_wait — v139: False or W (rounds). When a builder bot (either team) stands on the next tile of my walk, the base
#   blocks that tile for 3 rounds and walks again (Builder.go_inner's bump); with W the way round without that tile is
#   measured first and, when it is longer than the path by more than the rounds still allowed on that tile (W minus the
#   rounds already waited there), the builder waits this round instead (Builder.bump_wait). After W waits, or with a short
#   way round, the base's bump. Marks `DL nav.bump_wait wait|detour`.
#   왜: dovre B d85551c5 g6: the choke builder bumped an enemy builder crossing (21,21) at r39 and took a 7-step way round
#   (the corridor mine r48, the raider had crossed at r38-40); the raid.off raider bumped one at (13,5) r56 and went round
#   to the east for 8 steps. 출처: docs/build-v139-nav-fixes-2026-12-02.md. 상태: switch (False).
_p("nav.bump_wait", False, SWITCH)
# raid.ferry — v52 (spec D of experiments/2026-11-29-top7-study/README.md 5, 2.4 of experiments/2026-11-29-alex-imitate/
#   README.md): False or R. With raid.off, a raider named at r <= R builds, within 8 rounds of its name and once per raid,
#   a launcher on the neighbour facing the enemy core (an even tile: lau.py's parity rule) when it stands more than 8 from
#   the enemy core block and Ti >= launcher + harvester + reserve_ti, and waits beside it; the launcher's first run throws
#   it to the tile in r2 26 nearest the enemy core block (off visible enemy spike / launcher reach and turret lines, never
#   across a pit too wide to clear) and self-destructs in the same turn (its +10 off the scale; probe ferry_q). Lines: dl
#   raid.ferry build / throw / landed / timeout; dl raid.off half (the raider's first round in the enemy half, every
#   raid.off raider, a count line). 왜: first arrival in the enemy half Fable r7, Pantheon r12, we r37; top teams throw
#   their own builders 1.3-1.7 a game before r30, we 0 (top7-study M5, throws.txt). 출처: the two specs; R-LAU-02..06,
#   R-PIT-03/04, probe rules/probes/bots/ferry_q (docs/build-v52-2026-11-29.md). 상태: switch (False).
_p("raid.ferry", False, SWITCH)
# lau.snatch — v52 (2.2 of experiments/2026-11-29-alex-imitate/README.md, his ratnap + throw): False or (cheb_r, retire,
#   cap). A home builder (not the raider, not in the squad) that sees an enemy builder within Chebyshev cheb_r of my core
#   block, lingering (one stood within Chebyshev 1 of it in my last turn), with no launcher of mine within Chebyshev 2 of
#   it builds a launcher on an odd neighbour Chebyshev 1 of it (Ti >= launcher + harvester + reserve_ti, one build in 10
#   rounds, at most cap builds per builder; the nearest of my builders walks up to 5 to such a stand); the launcher
#   throws an enemy builder beside it onto a mine of mine (it dies, R-MIN-06), else across a pit too wide to clear (lost,
#   R-PIT-04), else to the tile farthest from my core (>= 3 farther), and self-destructs after retire rounds with no enemy
#   builder within Chebyshev 2. Lines: dl lau.snatch build / kill_mine / kill_pit / push / retire.
#   왜: top teams throw enemy builders 0.6 a game (Clankers 0.61, Fable 0.65), we 0 (top7-study throws.txt); the siege
#   (M2) is done by enemy builders beside my core. 출처: the spec; probe ferry_q (a launcher sees its own mine and may
#   throw onto it). 상태: switch (False).
_p("lau.snatch", False, SWITCH)
# unspike.on — spike.unspike (v34e): a builder whose next conveyor/harvester tile or home-alert tile is in a known enemy
#   spike's reach, or that is the nearest builder it sees to a known enemy spike within unspike.radius of my core, builds a
#   spike of mine beside it from a stand out of every known enemy spike's reach and heals it while the enemy one stands
#   (unspike.py; branch after emergency, before the home alert; never on economy maps, in the squad or as the raider).
#   Logs `DL pkg4 unspike take|build|end`, dots spike.unspike on.
#   왜: two spikes beside each other hit each other (R-SPK-01, R-SPK-03; 40 HP, 12 per 4 rounds); a heal gives 16 per 4
#   rounds from Chebyshev 2 (R-HEAL-01), so mine outlasts one or two enemy spikes. v32 server losses: 66 of 75 spike
#   deaths of our builders walked into the reach of a spike that already stood; 44 died to 9 spikes that killed again
#   (experiments/2026-11-29-v34e/README.md). 출처: same; docs/build-v34e-2026-11-29.md. 상태: switch (off; on in V34E).
_p("unspike.on", False, SWITCH)
# unspike.radius — Chebyshev distance from my core block within which a known enemy spike is a target without blocking a
#   job of mine. 왜: cuts are enemy spikes within about 5 of my core (experiments/2026-11-27-cut-count). 상태: undecided.
_p("unspike.radius", 5, UNDECIDED)
# unspike.wait — rounds after the target was taken within which my spike must go up, else I let it go and go back to my
#   work. 왜: local games (experiments/2026-11-29-v34e) showed three takes that ran the whole clock (41 rounds) unbuilt.
#   상태: undecided.
_p("unspike.wait", 20, UNDECIDED)
# unspike.clock — rounds after my spike went up before I let the target go.
#   왜: 4 strikes of mine take 13-16 rounds; past 40 the enemy spike is healed or out-hits mine. 상태: undecided.
_p("unspike.clock", 40, UNDECIDED)
# unspike.bad — rounds a target that was let go is not taken again by this builder. 상태: undecided.
_p("unspike.bad", 150, UNDECIDED)
# unspike.max_ne — most known enemy spikes beside my spike's spot (two: 24 a cycle against a heal's 16, mine still lasts
#   5 cycles, more than the 4 strikes it needs). 상태: undecided.
_p("unspike.max_ne", 2, UNDECIDED)
# unspike.reserve — titanium kept above the spike's price before building it. 상태: undecided.
_p("unspike.reserve", 5, UNDECIDED)
# unspike.trunk — Z (0 = off): a known enemy spike on or beside a tile where my conveyor / splitter was lost within
#   Chebyshev Z of my core block (a cut trunk tile) is the first target of unspike, before job / ld / zone, with a short bad
#   mark (unspike.wait rounds, not unspike.bad); when it is gone the same builder re-lays the cut conveyors beside it in
#   their old direction (upstream first: a tile with a standing feeder of mine or a harvester beside it). Dots / DL
#   `spike.unspike trunk take|relay`.
#   왜: server games of 2026-12-01 (docs/trunk-line-design-2026-12-01.md 1.2): our belts destroyed within Chebyshev 4 of
#   our core before r400 14.1 a game (winners 4.0), 98% beside an enemy spike; that spike stays 68 rounds (winners 17);
#   we re-lay after 105 rounds and 71% never (winners 38, 17%). line.relink waits for the spike to go (dec_line
#   _k_relink_alerts `spike`) and drops the tile when its feeder is gone too; unspike's zone source sorts by distance and
#   its 150-round bad mark (a `wait` drop for want of titanium) outlives the whole cut window. 상태: switch (0, v106).
_p("unspike.trunk", 0, SWITCH)
# unspike.finish — v136 (False = off, the base): (hp, tries). When my unspike spike is lost (mine_lost) or its clock runs out
#   while the target enemy spike / building is in my sight with at most `hp` HP and no enemy builder on an orthogonal
#   neighbour of it (nobody heals it: my strikes win the heal race), the builder does not let it go (no bad
#   mark): it builds my spike beside it again (another spot when that one is taken), at most `tries` times per target.
#   Mark: DL spike.duel finish.
#   왜: user review 2026-12-02 02:4x ⑤ (docs/RULINGS.md): tjorn B vs O(1) (3a8dc32c g2) my spike (15,16) r53-65 against
#   O(1)'s healed spike (14,17), which was down to 4 HP; my spike died r65 and the builder left - unspike's mine_lost drop
#   marks the target bad for unspike.bad = 150 rounds. 출처: docs/build-v136-core-apron-2026-12-02.md. 상태: switch.
_p("unspike.finish", False, SWITCH)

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
#   왜: the answer clocks (the ladder of the removed turret.verify used them too). 출처: doc:1370 ("Entity stats"). 상태: default (rule).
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
# D8 — the eight steps with their Direction, N first, clockwise.
#   왜: spike reach and sentinel lines (R-SPK-01, R-TUR-02). 출처: definition (squad.py). 상태: default.
D8 = _c("D8", ((0, -1, Direction.NORTH), (1, -1, Direction.NORTHEAST), (1, 0, Direction.EAST),
               (1, 1, Direction.SOUTHEAST), (0, 1, Direction.SOUTH), (-1, 1, Direction.SOUTHWEST),
               (-1, 0, Direction.WEST), (-1, -1, Direction.NORTHWEST)), DEFAULT)
# HEAL_HP — a heal gives +4 HP to my entities on one orthogonal tile for 1 Ti.
#   왜: the healer count g = ceil(k x HIT_DMG / HEAL_HP) (homestate.py). 출처: R-HEAL-01, doc:1028. 상태: default (rule).
# WATCH_WALK — the farthest walk (steps) to a defense.watch sentinel tile.
#   왜: the approach answer is for a home builder; a longer walk leaves its task for a builder that may be gone (no basis
#   for the number beyond "home": heal_radius is 8). 출처: docs/build-v37-2026-11-29.md. 상태: undecided.
WATCH_WALK = _c("WATCH_WALK", 8, UNDECIDED)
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


# The v14 duel switch names (line.duel, line.duel2, line.duel3) and the key line.duel.in_vision are gone (the cleanup of
# 2026-11-26: in_vision is plain clocked code; the alias layer that laid the v14 names on the duel keys went with it). The
# =====================================================================================================================
# push (v35t): the late titanium push, core_unit.push_on / control / push_step, spikes.passing
# =====================================================================================================================
_g("push")

# push.from — v35t (0 = off, the base). Off an economy map, from this round, collected titanium is the only thing the
#   stock still buys before round 1000 (the first tiebreak counts delivered titanium, not the stock: R-TIE-01), so the
#   switches below turn the stock into deliveries.
#   왜: v32+v35 server Ti-tiebreak losses (experiments/2026-11-29-v35t/tb_count_log.txt, late_probe_log.txt): our stock at
#   r950 median 680 and >= 2000 in 8 of 35, nothing built after r600 in 7; the late pulse ran in 4 of 35 (3 oresund).
#   출처: those logs (재현). 상태: switch.
_p("push.from", 0, SWITCH)
# push.pulse_from — v35t: the push pulse's first round. The gate is "my core lost no HP for alarm_hold rounds" (the
#   base's late pulse waits for no alarm, and the alarm stays on while any enemy gunner / sentinel is in the core's view:
#   400 of 400 rounds in 4 of those losses), and a run starts whenever the stock pays one pulse over keep_ti (the base
#   asks the stock to carry the run to round 994: a stock unspent at 1000 is worth 0, each pulse adds 7.5 delivered for
#   one harvester price, experiments/2026-11-26-topteam-count/README.md B). Only idle workers become push pulsers.
_p("push.pulse_from", 650, SWITCH)
# push.pulsers — v35t: builders that may pulse in the push (the line rule of builder.pulse still picks a line with room).
_p("push.pulsers", 2, SWITCH)
# push.keep_ti — v35t: titanium the push pulse leaves for defence and line repairs.
_p("push.keep_ti", 250, SWITCH)
# push.reopen — v35t (0 = off): every this many rounds in the push, while the stock is >= reopen_ti, every closed
#   titanium ore goes back on the board as open (the R_REOPEN form), so idle builders try its harvester and chain again
#   (a standing delivering harvester ends at once as "delivered"). 왜: 4 builders idle from r254 with 2050 Ti (v32 dovre
#   jazz 2), lines near the core cut r125-150 and never relaid (late_probe_log.txt and the probe in the build note).
_p("push.reopen", 0, SWITCH)
# push.reopen_ti — v35t: the stock from which push.reopen reopens.
_p("push.reopen_ti", 200, SWITCH)
# push.raid_stop — v35t: in the push the raider's name goes back (it returns to the base's work) and no raid or raid.pass
#   spike is placed (enemy buildings killed after the push no longer change their collected titanium much: 전부 추론).
_p("push.raid_stop", False, SWITCH)
# push.busy — v55 (None = off, the base; (margin, from)): in the push pulse from round `from`, while the stock is >= keep_ti
#   + margin + one harvester price per pulser, a worker with a task may be named a pulser when too few are idle (idle ones first; never the squad, the raider
#   or a culled one). 왜: V54 v V54 dovre seed 1 ended at r1000 with 5874 and 4130 Ti unspent (k=2, kk=2, pulsers=[] from
#   r650: push.reopen keeps every worker on a task, so the idle-only rule names none); a stock unspent at r1000 is worth 0
#   to the first tiebreak (docs/florent-docs.md:21, experiments/2026-11-29-econ-theory/README.md 0), each pulse adds 7.5
#   delivered (docs/florent-docs.md:1223). busy keeps two late harvester-and-line packages (2 x (C + 10 conveyors) ≈ 400
#   at C ≈ 70) for the tasks the pulser leaves. 출처: docs/build-v55-2026-11-29.md. 상태: switch.
_p("push.busy", None, SWITCH)

# =====================================================================================================================
# race (v55, docs/build-v55-2026-11-29.md): the economy race on a map whose pit no thrown bot clears (core_unit.eco, the
# observable trigger at round 0: ct.get_pit() and not ct.pit_crossable()) when no stored plan matched (eco_script), i.e.
# every economy map we have not seen. builder.explore
# =====================================================================================================================
_g("race")

# race.pit_explore — v55: on an economy map the exploration grid (explore.grid) drops the points in the pit and across
#   it, where no builder can stand (doc:1692: a void tile is not passable and the pit splits the board).
#   왜: the base walks a builder toward such a point until nopath or six blocked steps put it in `unreach`, one point at
#   a time; V54 v V54 b149_rot_16x22_isl seat B saw its four nearest ores at rows 20-21 only after r90 and built two
#   harvesters all game (7400 Ti v 17670). On 28 bank island maps (pit width >= 3), both seats, v V54: +1.2% Ti on the 20
#   not looked at first, +4.2% on the first 8 (docs/build-v55-2026-11-29.md). 출처: same (재현). 상태: switch.
_p("race.pit_explore", False, SWITCH)

_g("race_sched")

# race.sched — v61 (False = off, the base): a map name; on that map, when race_sched_data.SCHEDS has an observed build
#   order for our seat (key: our core position), the core and builders play it round by round (race_sched.py), late but
#   never early, an action stuck 25 rounds skipped. Set only per map (mapcfg.MAPCFG), never in an entry set.
#   왜: on the race maps (varanger, oresund, inari) nothing of the enemy reaches us and the winner is the titanium
#   delivered by r1000 (doc:21); the best team's order is the best known plan and is deterministic (the same 64,430 /
#   25,330 / 75,260 in both seats over many games, experiments/2026-11-29-map-plans/sides_new.jsonl), while ours ends at
#   25,900 / 25,080 / 71,500 (docs/build-v61-race-2026-11-29.md). 출처: 모방 (TF). Marks: "race <map> ...". 상태: switch.
_p("race.sched", False, SWITCH)
# race.sched_fallback — v61: "enemy": a race unit that sees an enemy unit (builder r² 20, core r² 36) sets S_CTRL to
#   race_sched.DROP and every race unit of the team plays on as a normal unit; "end": that, and also once the last
#   order of the seat is done (a contested map: normal play keeps the lines); False: never (the order to the end);
#   왜: an order taken from another game is no plan once the enemy is here (gotland, a thrown builder). 상태: switch.
_p("race.sched_fallback", "enemy", SWITCH)
# race.sched_hold — v63: 0 = off; N > 0 (with sched_fallback): up to round N an enemy seen ends the core's order only (it
#   plays on as a normal core and spawns normal builders); each race builder keeps its own order to round N and then
#   falls back as sched_fallback says ("end": also once its order is done). 왜: gotland seat A met the enemy at r49 and
#   every order ended at ~1/5, 15,960 Ti, while seat B met it at r98 and kept 34,350 (vs V60 a70af8b, seed 1;
#   docs/build-v62-race-opt-2026-11-29.md). 출처: 자체 가설. Marks: "race-drop ... end|enemy". 상태: switch.
_p("race.sched_hold", 0, SWITCH)
# race.sched_cap — v62: 0 = off; N > 0: from round N + 1 the team plays on as normal units even if the order is not done
#   (an OPENING: race_open_data.OPENS holds the first 14 rounds of the strongest team of a contact map, copied builder by
#   builder; with sched_fallback "enemy" the first enemy seen ends it earlier). 왜: the first ~10 builds of a top team repeat
#   across games (experiments/2026-11-29-opening-determinism), contact comes after. 출처: 모방. Marks as race.sched. 상태: switch.
_p("race.sched_cap", 0, SWITCH)
# race.die_now — v77 (False = off, the base): a race builder whose order is done and whose death round has come
#   self-destructs in the same turn as its last op (before: the next turn). 왜: TF's new oresund order (server
#   2026-11-30) removes builder 0 in the round of its last harvester (r13); our copy lived one more round, and every
#   builder alive raises the build price, so its stock ended 225 vs TF's 231 - the third tiebreak (stock) that TF won
#   (docs/build-v77-new-tf-2026-11-30.md). 출처: 모방 (TF). 상태: switch.
_p("race.die_now", False, SWITCH)
# race.skip_mines — v102 (False = off, the base): a tuple of (x, y) tiles; the race order's mine builds on them are left out
#   of each race builder's ops (the other ops keep their rounds). 왜: gotland's TF order lays 19 mines a seat; on the server
#   (v55-71, 48 / 58 games) 16 / 13 of those tiles never killed a builder, while each stands as +1 % cost scale
#   (docs/build-v102-mine-cuts-2026-12-01.md). 출처: experiments/2026-12-01-v102-mine-cuts/audit102.txt (재현). 상태: switch.
_p("race.skip_mines", False, SWITCH)
# race.adopt — v63 (False = off, the base): when a race order ends (contact, cap, or the end), the normal units take over what
#   it made: the core takes the race builders as workers (number = spawn index) and puts the ores under my harvesters in
#   sight on its board, each race builder keeps that number and reports the ores of the harvesters it built, and the chain
#   plan may end a line on the open tip of my own conveyor chain beside the ore (dec_claim.chain_tips). Set only per map
#   with an opening (mapcfg.MAPCFG). 왜: v62's openings left the race builders with no worker number (no task, no report)
#   and the new core spawned others; Ti income stayed near 0 (fano r100 connected Ti 0 v 3, docs/build-v62-openings-2026-11-29.md).
#   출처: docs/build-v63-adopt-2026-11-29.md (재현). Marks: "race-adopt ...". 상태: switch.
_p("race.adopt", False, SWITCH)
# race.keep — v66 (False = off, the base): a race builder whose order ends (done, contact, the hold round) becomes a keeper
#   (race_sched.Keeper): it walks back and forth along the tiles it stood on and builds again, on the same tile with the
#   same kind and direction, any harvester / conveyor / splitter of its own order that is gone, one per round, when the
#   stock pays. Exit: a walk blocked 80 rounds in a row (no detour) hands it to normal play. Set only per map (mapcfg.MAPCFG).
#   왜: on gotland the order's 17 near harvesters were cut by siege spikes r150-r260 and normal play, which never had
#   their ores on its board, laid them again only after r420 (V65 mirror seat B: 17 -> 5 connected, 3,500-4,100 Ti
#   unspent r200-r420); Clankers builds a killed harvester again on the same tile 7-15 rounds later and keeps 16-20
#   (experiments/2026-11-30-v66-gotland-dovre/, docs/build-v66-gotland-dovre-2026-11-30.md). 출처: 모방 (Clankers).
#   Marks: "race-keep ...". 상태: switch.
_p("race.keep", False, SWITCH)
# race.reroute — v81 (False = off, the base; set per seat in the seat's "race" dict, race_sched.rp): a race builder whose
#   next order steps (the next REROUTE_LOOK move / build tiles) or own tile lie on an enemy building or within an enemy
#   spike's reach (r^2 2), or whose move is blocked by an enemy unit, skips those steps (no STUCK wait) and walks round
#   the blocked tiles to the first later move tile that is clear, then goes on with the order; none, or no closer for
#   12 rounds: normal play (race.adopt) takes it over (marks "race-reroute <map> b<k> r<round> <why> x,y i=../.. -> j",
#   "... rejoin"). Not set anywhere (v81: tjorn seat A CUTT 2/2 -> 0/2 with it on).
#   왜: server v61 tjorn seat A 0/3 (Clankers, Coreflood, Merch; r1000 Ti 160 / 310 / 0 vs 11,720 / 450 / 11,180):
#   enemy spikes r14-65 beside the order's centre ore, on the x=0 line and in the top corner; the order walked its
#   builders into them (2 of 4 dead by r40) and every later step waited STUCK 25 rounds
#   (docs/build-v80-tjorn-2026-11-30.md "v81 다시 잡기"). 출처: 자체 가설. 상태: switch.
_p("race.reroute", False, SWITCH)
# race.tree — v84 (False = off, the base; set per seat in the seat's "race" dict, race_sched.rp): the seat order's joseki
#   tree (seat["tree"], race_tree.py): a branch whose predicate fires (an enemy spike / gunner beside a listed tile or my
#   next order tiles, by a round) switches the builder to its reply (a counter-spike duel, then back to the order; or a
#   replacement order); a deviation no branch covers plays as before (STUCK skip, race-drop -> adopt). Set on tjorn
#   seat A (race_sched_v84). Marks "race-branch <name> r<round> b<k> spike=x,y", "race-duel b<k> r<round> build|end".
#   왜: server v61 tjorn seat A 0/3, the order cut by enemy spikes r14-63 beside its centre line, lanes and top corner
#   (docs/build-v80-tjorn-2026-11-30.md "서버 v61 결과"); the duel is Coreflood's / Clankers' own reply to our spikes
#   beside their centre ore (server v61 seat B). 출처: 모방 (Coreflood, Clankers). 상태: switch.
_p("race.tree", False, SWITCH)
# race.alt — v113 (False = off, the base): a data set name ("v113"); the seat's order is race_sched_v113.SCHEDS_V113
#   [name][my core position] instead of the active one (race_sched.seat_for_cfg), when that set has one. Set only per seat
#   (mapcfg "<map>@<core x>,<core y>"). Mark: "race-alt <set> <map> core r<round>" (and the order's src in "race ... src=").
#   왜: on the sealed maps the active orders copy TF's and tie on all three r1000 tiebreaks (collected Ti, harvesters,
#   stored Ti); the v113 order is the same order with Ti-neutral reassignments that end with more stored Ti
#   (docs/build-v113-sealed-intake-2026-12-01.md). 출처: v113 local search. 상태: switch.
_p("race.alt", False, SWITCH)
# race.own_rt — own economy planner (False = off, the base): 1 = on a map mapid does not know (no map table: the
#   map's name is None), 2 = on every map (the mapcfg-free test path). The core and its builders read the board as they
#   see it, pick ores and conveyor routes by BFS and lay them (bots/v15/econ_rt.py); contact hands every unit to normal
#   play (race.sched's DROP). Marks "own-rt core ...", "own-rt pick ...", "own-rt drop ...".
#   왜: the sprint may be played on unseen maps; the copied race orders cover only known boards (user, 2026-12-02:
#   "우리만의 로직으로도 같은 무브가 가능하게"). 출처: 자체 (tools/econ_plan, docs/build-own-econ-plan-2026-12-02.md). 상태: switch.
_p("race.own_rt", False, SWITCH)
# race.detach — v145 (False = off, the base): (d_bot, d_turret). A race builder leaves its order (race_sched.drop
#   "contact", the normal builder takes over; the other race units keep theirs) when an enemy builder stands within
#   Chebyshev d_bot of it or of a core-side piece of mine it sees (my harvester / conveyor within Chebyshev 6 of my core
#   block), or an enemy spike / sentinel / gunner within Chebyshev d_turret of it. Mark: DL race.detach drop.
#   왜: hardcode audit 2026-12-02 공통 수정 2 (22 / 43 / 13 scripted deaths on sognefjord A / tjorn A / sognefjord B: a
#   scripted builder walks into enemy spikes); user 2026-12-02: move toward an attack at once. 상태: switch.
_p("race.detach", False, SWITCH)

# =====================================================================================================================
# regrow (v46, "econ.regrow"; experiments/2026-11-29-top7-study/README.md 5 A, docs/build-v46-2026-11-29.md): one more
# connected titanium harvester all game long, and a cut line laid again. core_unit.regrow_step, dec_claim.plan, builder.do_task
# =====================================================================================================================
_g("regrow")

# regrow.on — v46 (False = off, the base): the master switch of the keys below (each acts only with it on).
#   왜: the top-7 study (330 server games): winners have more connected Ti harvesters at r100 (174 vs 29 games) and r200
#   (215 vs 22); Clankers 1.5 -> 4.0 (r50 -> r200), we 0.7 -> 0.9; after a drop we get back 21% of the time (Clankers
#   70%), 80% of our games have a 50+ round blackout. Local v44 dovre (docs/build-v46-2026-11-29.md 1): a line cut r80 near
#   the core is never laid again in 920 rounds, the stock reaches 3700, and every new plan fails (plan_far, path none)
#   because the cut line's own dead conveyors and a duel spike close the maze's corridors. 상태: switch.
_p("regrow.on", False, SWITCH)
# regrow.reuse — the chain plan (nav.chain_bfs / chain_risk) may run over my own conveyors that are not connected to my
#   core in the builder's memory (a cut line's dead half); the build destroys such a conveyor and lays the new one in the
#   same round (destroy is free and takes no cooldown, doc "Destroy"), only when the conveyor is still not connected and
#   the break of its old line is in the builder's vision now (so a line another builder laid again is not taken). A dead
#   conveyor already facing the planned way is kept as it is (job_done).
#   왜: Clankers place 13.2 conveyors per 100 blackout rounds, we 7.5 (blackout.txt); the dovre scene above. 상태: switch.
_p("regrow.reuse", True, SWITCH)
# regrow.reopen — every this many rounds (0 = off), while the core's titanium inflow (rate / 2.5 = harvesters delivering,
#   R-HAR-02) is below the target 1 + r / 40 (at most regrow.cap), every closed titanium ore goes back on the board as open
#   (push.reopen's form, from round 0): a standing delivering harvester ends at once as delivered, a cut one gets its chain
#   planned again (with reuse), a blocked ore is tried again (its corridor may be free now).
#   왜: an ore that ended R_BLOCKED (plan_far) stays closed for the game (core_unit.close) until push.reopen at r600;
#   target 1 + r / 40 is the study's spec A (Clankers' r50..r200 curve). 상태: switch.
_p("regrow.reopen", 20, SWITCH)
# regrow.reopen_ti — the stock from which regrow.reopen reopens (one harvester and a few conveyors).
_p("regrow.reopen_ti", 40, SWITCH)
# regrow.cap — the most connected titanium harvesters the target asks for.
_p("regrow.cap", 8, SWITCH)

# =====================================================================================================================
# lam (v48, "econ.lambda"; experiments/2026-11-29-econ-theory/README.md 1, 2, 4, 5, docs/build-v48-2026-11-29.md): one
# shadow price of titanium for the optional uses, one reserve R* (econ.tier), relink first, Voltium just in time.
# world_econ.LamState (core), world_econ.b_reserve / b_gated (builders), comms.pack_lam (S_CTRL bits 12-15)
# =====================================================================================================================
_g("world_econ")

# lam.on — v48 (False = off, the base): the core computes lambda each round = the rho (value / price) of the first use, in
#   rho order, that the stock less R* cannot pay (0 when every candidate is paid): cut lines (rho 54), a siege spike while a
#   raider is named (12), the open titanium ores (2.5 A(h, q, 30, 1000 - r - lag) / (harvester + n conveyors), h the
#   gamma-Poisson cut hazard, q the share of cut lines laid again), a K1 cover mine (1.3), a late pulse (0.14), and
#   publishes its level and the threat bit. Marks: DL econ.lambda lam (a level change), V3CLOG lam (every 10 rounds).
#   왜: our stock median 48 < a 131 harvester package: titanium is bound mid-game (lambda ~ 4.4), and the fixed keeps of
#   each module do not compare uses (theory 1). 상태: switch.
_p("lam.on", False, SWITCH)
# lam.gate — the optional uses that wait while their rho < lambda: "cover" (K1 cover mines, dec_line), "pulse" (the late
#   and push pulses, core_unit.control), "raid" (no raider named, core_unit.raid_off_step), "heal" (a core heal above half
#   HP, rho 2: Builder.heal_hold). Relink and new harvesters are not gated (they define lambda).
#   왜: theory 1 table (mines on all 8 tiles rho 1.3, a late pulse 0.14 < lambda ~ 4.4). 상태: switch.
_p("lam.gate", (), SWITCH)
# lam.tier — econ.tier: a task build (Builder.do_task) and a spawn (core_unit.spawn) leave R* (world_econ.reserve) in the
#   stock, in place of defense.bank's rush price and bots.reserve_ti + core_reserve: from lam.r_from two spikes less
#   lam.r_less, the full two spikes while a threat is seen (an enemy turret or builder at my core within 100 rounds, or a
#   rush turret in the builder's memory), 0 from r990.
#   왜: theory 4 (newsvendor quantile 0.81 at p_rush 0.04: R* ~ 70 at r200, 110-120 under threat; we lost 14 cores with a
#   median stock of 34.5). 상태: switch.
_p("lam.tier", False, SWITCH)
# lam.r_from — the round from which the calm R* is kept (theory P4.1: r80).
_p("lam.r_from", 80, SWITCH)
# lam.r_less — the calm R* is two spikes less this (the income over the answer's lead time, I x tau = 4 x 10).
_p("lam.r_less", 40, SWITCH)
# lam.relink — relink first: a cut line (an R_REOPEN of an ore of mine that had delivered) goes first in the board order
#   (dec_claim.key0) and its build keeps no calm R* (world_econ.b_reserve). With regrow.on (reuse, reopen) of v46.
#   왜: relink is rho 54 and 4x any economic use per builder-round; our recovery 21% vs Clankers 70% (theory 1, 2). 상태: switch.
_p("lam.relink", False, SWITCH)
# lam.volt — Voltium just in time: Voltium ores are held closed on the board until 2 titanium harvesters deliver (rate / 2.5)
#   or a threat is seen, and again while ammo + 2 V >= lam.volt_k (core LamState.volt_step; volt_retry is off with it).
#   Standing Voltium harvesters are kept. 왜: theory 5 (we fire 32% of the ammo made; P5.1 +0.5 connected Ti at r100).
#   상태: switch.
_p("lam.volt", False, SWITCH)
# lam.volt_k — K, the ammo (+ 2 V) at which no new Voltium line opens: two threats' kill (30 ammo each, theory 5).
_p("lam.volt_k", 60, SWITCH)
# lam.rush_volt — (v53, docs/build-v53-2026-11-29.md) the answer's ammo: while a threat is seen (the core's threat bit) and
#   ammo + 2 V < lam.volt_k and none of my Voltium ores is claimed, an open Voltium ore goes ahead of titanium on the board
#   (dec_claim.key0, below a cut line; no adjacency wait in assign_greedy), and
#   a builder's Voltium line build keeps no R* while ammo + 2 V < lam.volt_k (world_econ.b_rush_volt): without ammo no
#   counter-sentinel can be built (defense.rush_ammo), so the R* that waits for one only starves the line that arms it.
#   왜: server v41 (V48) TF senja: enemy sentinel r26, our ammo 0 until r80, 0 sentinels by r60 (v40: 4); local V50 vs
#   rusht heimaey A: Voltium reopened r70 but never named, ammo 0 all game, core lost r500. 이론: fluid-strategy 2.4 규칙 1의
#   예외(돌격형이면 집 센티넬 하나 몫의 탄약은 포탑을 본 턴부터). 상태: switch.
_p("lam.rush_volt", False, SWITCH)
# lam.rush_seen — (v53) a builder that sees an enemy sentinel or gunner anywhere up to this round latches the threat for the
#   rest of the game (its R* is the full answer, world_econ.b_reserve); 0 = off.
#   왜: fluid-strategy 2.2 (S1): seen by r80, the core is hit by r400 in 57% of games vs 18%; the core's threat bit lapses
#   100 rounds after the last sighting (local V50 vs rusht heimaey A: thr 0 at r250-270, stock 20-28). 상태: switch.
_p("lam.rush_seen", 0, SWITCH)
# lam.starve — v81 (0 = off, the base): (N, cores): while a builder knows fewer than N of my titanium harvesters (its
#   map memory) its harvester / chain builds keep no R* (world_econ.b_reserve), on the seats whose core position is in
#   `cores` (() = every seat). Mark "starve-build b<k> r<round> hv=<n> R*=<kept before>" (debug.mark, once per 50 rounds).
#   왜: local v80 vs the server v61 tjorn puppets (seat A): after the order the builders held every harvester build for
#   R* = 2 spikes (104-128 Ti, the enemy spikes by my core set the threat) while raids / spikes / respawns spent the
#   stock first, so the stock stayed 5-106 and no titanium harvester stood r72-r330 (Ti collected 0-160 by r300).
#   With no titanium income the reserve only fills from the passive 2.5 a round. Not set anywhere (v81: tjorn seat A
#   CUTT 2/2 -> 0/2 with it on). 출처: 자체 가설. 상태: switch.
_p("lam.starve", 0, SWITCH)
# lam.hold_all — v85 (False = off, the base; docs/build-v85-rstar-2026-12-01.md): with lam.tier, while a threat is seen
#   every titanium spend that is not the threat's answer also keeps R* (world_econ.hold): raid / siege / passing spikes and
#   their heals, finishing and strike sentinels, launchers (lau ferry / snatch, throw.raid), throw.raid spawns, cover
#   mines (dec_claim.mine_lay, dec_line.cover_respond) and ring barriers, a sweep attack on an enemy line, an unspike of
#   an enemy spike away from my core (src "job" outside defense.rush_r2), and a respawn above two builders (the class-1
#   R* of lam.size). Answers do not ask: defend (counter-sentinel, rush spikes, gunners), antilau, the duel / race.tree
#   spikes, unspike near my core, relinks, core heals. Mark "rstar-hold <kind> b<k> r<R> ti=.. R*=.. c=<class>".
#   왜: local v80 vs the server v61 tjorn puppets: R* (104-128) held every harvester build while raids / unspike spikes /
#   launchers / respawns spent the stock (5-106), no titanium harvester r72-r330: R* was a tax on harvesters only
#   (AlexT study 7.1: Apollo's reserved ships count as spent for every later choice, strategy.rs:1849-1852).
#   True holds every kind above; a tuple holds only the kinds named (the mark's <kind>: raid, raid_heal, siege, siege_heal,
#   passing, finish, strike, throw_spawn, throw_lau, throw_spike, ferry_lau, snatch_lau, ring_barrier, cover_mine,
#   unspike, sweep, raid_spawn, respawn). Not set anywhere: local tjorn seat A vs CUTT (6 paired seeds) 6/6 -> 0/6 with
#   lam.size, 3/6 alone, 5/6 without the raid spikes and respawns (held raid / passing spikes let CUTT keep 28-34
#   conveyors at r150-450 against 14 and build 4 sentinels; the v84 tree already ends the tjorn puppets' starvation).
#   출처: 상위 팀 모방(AlexT) + 자체 관측. 상태: switch.
_p("lam.hold_all", False, SWITCH)
# lam.size — v85 (0 = off, the base): (spk_n, r2_on, r2_off, off_spike, off_core): the threat R* by what the threat can
#   destroy (world_econ.b_threat_cls): class 2 (the core's threat bit, the rush_seen latch, an enemy sentinel / gunner in
#   my memory within defense.rush_r2 of my core in the last off_core rounds) keeps two spikes; class 1 (only enemy spikes:
#   a spike cannot strike the core, R-SPK-02) keeps spk_n spikes; on at a spike within r2_on of my core, kept on by a
#   spike within r2_off, off off_spike rounds after the last. Replaces defense.bank's "any turret = two spikes" in
#   b_reserve. Mark "rstar-cls b<k> r<R> c=<old>-><new> R*=..".
#   왜: AlexT study 7.3 (Apollo's defence value = what the threat takes, strategy.rs:895-960; cambc on 150 / off 100,
#   comeback.cc:23-29); tjorn: spikes alone set the full two-spike R*. 출처: 상위 팀 모방(AlexT). 상태: switch.
_p("lam.size", 0, SWITCH)

# tl.plan — v69 (docs/build-v69-anticlankers-2026-11-30.md; False = off, the base): the anti-turretless plan, (r0, ammo,
#   cap, keep, vgoal). Detection: a raider whose finish gate reads "tl" at the enemy core (it saw the core and never knew an
#   enemy sentinel / gunner) tells the core (R_ENEMY_CORE, stamp comms.TL_STAMP); with the plan on builders report every
#   enemy sentinel / gunner they see (R_ETURRET, not only those within r2 100 of my core). Core (core_unit.tl_step): from
#   round r0, once told and while no enemy sentinel / gunner was ever known (my sight or any report), not on an economy
#   map, the plan is on (S_ENEMY bit 31; off for good at the first sighting). While on and ammo + 2 V < vgoal an open
#   Voltium ore goes first on the board (dec_claim.key0, no adjacency wait); while on and ammo + 2 V >= ammo a task build
#   leaves a sentinel's price + keep (world_econ.b_reserve; not the raider). Raider (spikes.fin_need): while its gate is
#   "tl" and the bit is on, finishing sentinels need ammo + 2 V >= ammo and Ti >= sentinel + keep, up to cap of them.
#   왜: Clankers (#4) builds no turret in 134/134 decoded games (experiments/2026-11-29-fluid-strategy/fluid_sides.jsonl)
#   and loses only to core kills (14/134, every one by sentinels at Chebyshev 2-5 with 90-1,850 ammo,
#   experiments/2026-11-29-top7-study/killers.jsonl); our server games vs Clankers had ammo 0 on 9 of 15 maps
#   (experiments/2026-11-30-v69-anticlankers/ourgames.txt). 상태: switch.
_g("core_unit")
_p("tl.plan", False, SWITCH)

# duel keys that remain take these values:
VALUES = {"line.duel.out_vision": ("off", "clocked"), "line.duel.guard": (True, False),
          "ring.cover": (False, "mine_any"), "line.relink": (False, "core"),
          "raid.pick": ("roam", "spawn"),
          "race.sched": (False, "varanger", "oresund", "inari", "gotland", "senja", "fano", "dovre", "hallands", "tjorn", "heimaey", "sognefjord", "aland", "andoya", "lofoten", "samso"), "race.sched_cap": (0, 6, 10, 14, 40, 60, 70, 80, 90, 100, 110, 120), "race.adopt": (False, True), "race.keep": (False, True), "race.die_now": (False, True), "race.sched_hold": (0, 40, 60, 70, 80, 90, 100, 110, 120, 140, 150, 250, 1000), "race.sched_fallback": (False, "enemy", "end"), "raid.order": ("core", "ring", "entrance")}       # package 4 (argument 13 12.10 2, 14.3)


def as_cfg(*sets):
    """The nested setting dict (bots/v14 config.merged's form): the base values with each named set laid on in order
    (later sets win). A set is a flat dict {"<section>.<key>": value}; an unknown key raises KeyError, a value a duel key
    does not take raises ValueError."""
    flat = dict(P)
    for s in sets:
        for k, v in s.items():
            if k not in P:
                raise KeyError(k)
            flat[k] = v
    for k, vals in VALUES.items():
        if flat[k] not in vals:
            raise ValueError(k)
    for k in ("ring.cover", "line.relink"):
        if flat[k] is True or (flat[k] is not False and not isinstance(flat[k], str)):
            raise ValueError(k)                        # a str value or False only (1 == True would pass the tuple test)
    if (flat["ring.cover"] or flat["line.relink"]) and not flat["home.sense"]:
        raise ValueError("ring.cover / line.relink need home.sense")   # HomeState is off without it (world_home.py:90)
    if flat["raid.dry"] and flat["raid.off"]:
        raise ValueError("raid.dry and raid.off")      # two raid triggers on one raider slot (argument 12 12.10 item 1)
    if (flat["raid.pick"] != "roam" or flat["raid.order"] != "core" or flat["raid.sd"] or flat["raid.spawn_after"]) \
            and not flat["raid.off"]:
        raise ValueError("raid.pick / raid.order / raid.sd need raid.off")
    return {sec: {key: flat[sec + "." + key] for key in keys} for sec, keys in CFG_LAYOUT}

# =====================================================================================================================
# medic (v51, "econ.medic"; docs/build-v51-2026-11-29.md): hands for the cut lines. core_unit.medic_extra
# =====================================================================================================================
_g("core_unit")

# medic.on — v51 (False = off, the base): target_builders asks medic.n more builders (at most bots.n_max) while the core's
#   titanium inflow (rate / 2.5) is below regrow's target (1 + r / 40, at most regrow.cap) less 0.5 and the stock pays a
#   builder plus medic.ti; then for medic.hold rounds. Marks: DL medic on, V3CLOG medic on.
#   왜: v50 local (experiments/2026-11-29-v51/cutan.py on 24 games): of 80 cuts 21 laid again by r400; in 46 of the 59
#   others no plan for the ore at all while the builders were in ld / unspike / raid (task 30-40% of builder rounds), with
#   300-1100 Ti in stock and 4 builders (n_open). Theory 2 (experiments/2026-11-29-econ-theory/README.md): q is the lever.
#   상태: switch.
#   "cut" (v51): only while a cut titanium line (an ore lam.on_cut marked, from rewatch or a builder's R_REOPEN) waits on
#   the board untaken medic.wait rounds; True = the inflow form above (tried: local recovery 23-26% vs v50 35-38%).
_p("medic.on", False, SWITCH)
# medic.n — the extra builders (one more than the ld + unspike share of 4 builders takes on average, about 1.2).
_p("medic.n", 2, UNDECIDED)
# medic.ti — the stock above a builder's cost from which the extra builders are spawned (a harvester and a short chain).
_p("medic.ti", 60, UNDECIDED)
# medic.from — the first round (the opening's own builders are out by then).
_p("medic.from", 60, UNDECIDED)
# medic.hold — rounds the extra builders stay wanted after the last round the condition held.
_p("medic.hold", 60, UNDECIDED)
# rewatch.on — v51 (False = off, the base): the core watches its entrance tiles; an entrance that delivered titanium and
#   then held none for rewatch.quiet rounds reopens the closed titanium ores whose chain joined there, as cut lines (first
#   on the board with lam.relink). Marks: DL rewatch reopen, V3CLOG rewatch reopen.
#   왜: v50 local (experiments/2026-11-29-v51/cutan.py, 24 games): in 46 of 59 cuts never laid again by r400 the ore was
#   not planned again at all; the core counted cut=0 (no builder saw the loss), e.g. cutt-v50 dovre B: a line cut r67 at
#   d = 1, its spike dead 16 rounds later, 410 Ti, the ore given again only at r441 (regrow's guard: other work open).
#   상태: switch.
_p("rewatch.on", False, SWITCH)
# rewatch.quiet — rounds without titanium on a delivering entrance before it counts as cut (a harvester's stack comes
#   every 4 rounds, R-HAR-02; three missed stacks).
_p("rewatch.quiet", 12, UNDECIDED)
# medic.wait — rounds a cut line waits on the board untaken before medic "cut" asks for its builder.
_p("medic.wait", 5, UNDECIDED)
# rewatch.drop — 0 = off; else an entrance whose titanium rounds in the last 20 are this many fewer than in the 20 before
#   (one harvester is 5 stacks in 20 rounds, R-HAR-02) fires too, at most once in 40 rounds: a cut in a merged line.
#   왜: v51 local (rewatch quiet only): the r67 dovre cut fed entrance (27,26) with two other chains, which never went
#   quiet. 상태: undecided.
_p("rewatch.drop", 0, UNDECIDED)
# rewatch.unmapped — a fire also reopens the delivered titanium ores (lam.done) that no R_JOIN mapped to any entrance
#   (29 of 47 fires reopened nothing: the ore's entrance was never reported). 상태: switch.
_p("rewatch.unmapped", False, SWITCH)

# =====================================================================================================================
# choke (v61, docs/build-v61-choke-2026-11-29.md): mines on a map's narrowest crossing. choke.py (Builder.turn branch)
# =====================================================================================================================
_g("choke")

# choke.mines — v61 (False = off, the base): False or (r_end, ((core_x, core_y), tiles), ...): per seat, the top-left of
#   that seat's core and its tiles ((x, y), ...) in engine coordinates (a builder keeps the tiles of its own core's
#   entry: the map is known from mapid.py, its seats from the map file). Until r_end the builder
#   numbered choke.n (not the raider, not in the squad, not on an economy map) walks to each kept tile still without a
#   building of mine and lays a mine on it from an orthogonal neighbour while the stock after the mine still pays a
#   harvester (dec_claim.mine_gate's rule); a tile it cannot reach or build on within 30 rounds of its first try is skipped. A conveyor of mine
#   may later be built over the mine (R-MIN-09), so the mines never close my own lines. Marks: DL choke.mines mine / skip.
#   Meant only for MAPCFG (per-map tiles), never for an entry set.
#   왜: every walking enemy builder that enters my side crosses the narrowest cut (max flow = the cut width, map-plans
#   mapfeat.py `cut`); one mine kills one builder (MINE_DAMAGE 40 = builder HP, R-MIN-06) and an enemy cannot build on a
#   mined tile (R-MIN-07). aland: cut 2 at walk 3 of each core, the enemy siege spikes that cut seat B's two pocket
#   harvesters r93 / r112 (local V60 self-play) came through it. 출처: experiments/2026-11-29-map-plans/README.md 7, 11;
#   experiments/2026-11-29-v61-choke/README.md. 상태: switch (False; per-map overrides only).
#   v120: a seat entry's dict may carry "from": that seat's choke builder starts at that round (dovre B 36), and "near":
#   a tile is started only from within that Manhattan distance of it (dovre B 6) (choke.py).
_p("choke.mines", False, SWITCH)
# choke.n — the builder number (0-3 of the opening four) that lays the choke mines. 상태: undecided.
_p("choke.n", 1, UNDECIDED)
# choke.order — v93 (False = off, the base: the nearest kept tile first): True = the kept tiles in their listed order
#   (the first one still without a building of mine). Marks as choke.mines.
#   왜: fano seat A (docs/build-v93-fano-2026-12-01.md): the first walker of Clankers / Coreflood / Fable / Pantheon
#   crosses (6,6) r8-12 and (5,6) r12-13 in every server game v61-v69, but nearest-first laid the v64 TF tiles
#   (8,4)-(10,4) r6-11 first and (6,6) only r32 (local, puppet clk69_fano_A seed 1). 출처: 자체 관측. 상태: switch.
_p("choke.order", False, SWITCH)

# =====================================================================================================================
# land (v67, docs/build-v67-throwmaps-2026-11-30.md): mines on the enemy's landing tiles on the width-2 pit maps.
# landmine.py (Builder.turn branch, after choke)
# =====================================================================================================================
_g("land")

# land.mines — v67 (False = off, the base): False or (r_end, ((core_x, core_y), tiles), ...): per seat, the top-left of
#   that seat's core and its landing tiles in priority order (engine coordinates). Until r_end the builder numbered
#   land.n (not the raider, not in the squad, not on an economy map) lays a mine on each listed tile (and each watched
#   one, land.watch) that has no building of mine, again after the mine went off, while the stock after the mine keeps
#   land.keep; the nearest of the first three such tiles goes first; a tile not done within 30 rounds rests 60.
#   Titanium ore, wall and pit tiles are left out (Voltium ore is not). Meant only for MAPCFG (per-map tiles), never for an entry set.
#   Marks: DL land.mines mine / seen / rest.
#   v71: a tile may be (x, y, "b") or (x, y, "s"): a barrier or a spike there instead of a mine (the gotland seal,
#   docs/build-v71-midmaps-2026-11-30.md); a seat the set leaves out lays nothing.
#   v72: a seat entry may be ((core_x, core_y), tiles, {"n": k, "first": bool}): that seat's land builder and land.first
#   (missing keys take land.n / land.first; landmine.seat_opts). Used on gotland: seat A keeps its seal (builder 0,
#   land.first), seat B mines its corridors with builder 1 (docs/build-v72-blackout-2026-11-30.md).
#   v76: the seat options may also carry "from": that seat's land builder starts at this round (default 0); used where
#   the mines must wait until my first harvesters stand (docs/build-v76-hallands-samso-2026-11-30.md).
#   v96: the seat options may also carry "relay": "sent": each listed tile is mined once; a tile whose mine went off is
#   laid again only after this builder has known an enemy sentinel (TF's signature on fano; Clankers / RUSHT build none).
#   Mark: DL land.mines relay. (docs/build-v96-fano-2-2026-12-01.md)
#   왜: on andoya / sognefjord the top teams throw builder after builder onto a few tiles of my side and the landed
#   builders spike my lines (server v43-v49 vs the top 7: 0 wins, 30-40 conveyors lost by r200; andoya seat A 110 of
#   259 landings on (10,2)); a bot thrown onto an enemy mine sets it off (doc: Launcher), 40 damage = a builder's HP
#   (R-MIN-06); Merch Trader beats Clankers on andoya with one mine on (10,2), laid again after each kill.
#   출처: experiments/2026-11-30-v67-throw/README.md. 상태: switch (False; per-map overrides only).
_p("land.mines", False, SWITCH)
# land.watch — with land.mines: an enemy builder seen on my side within this many tiles of the pit puts its tile first
#   in the list (0 = off). 왜: the enemy throws onto the same tiles again (above). 상태: switch (0).
_p("land.watch", 0, SWITCH)
# land.n — the builder number (0-3 of the opening four) that lays the landing mines. 상태: undecided.
_p("land.n", 0, UNDECIDED)
# land.keep — the stock a landing mine must leave (Ti). 왜: one mine (6 Ti) averts a landed builder's spikes (20 Ti each,
#   2-3 conveyors each); the harvester price gate of choke.mines held them back while the stock was low. 상태: undecided.
_p("land.keep", 10, UNDECIDED)
# land.first — v71 (False = off, the base): with land.mines and an observed order (race.sched), the builder numbered
#   land.n leaves the order at its first turn and works its list from the normal branches (the seal of gotland:
#   docs/build-v71-midmaps-2026-11-30.md; TF seals both 3-wide corridors by r51-75 with spike + barriers + mines and is
#   never reached). Meant only for MAPCFG. 상태: switch.
_p("land.first", False, SWITCH)
# land.intercept — v91 (False = off, the base): (r2, keep, cap, walk[, core tile]); with a fifth element only the seat
#   whose core stands there. A home builder that sees an enemy builder
#   lingering within r2 of my core (it stood within Chebyshev 1 of a tile seen there last turn), with no spike of mine
#   beside it, builds a spike on a free tile beside it while the stock keeps `keep` after the spike; else the nearest of
#   my builders within `walk` (Chebyshev) walks there. At most `cap` spikes per builder, one per 4 rounds (icpt.py).
#   왜: server losses v55-v69 vs the top teams: the enemy builders that built turrets on my half were hit by nothing of
#   mine before their first build in 86-100 % of games on most maps and stood still 5-80 rounds while building / mending
#   (TF andoya B: one builder held (18,10) r23-79, 9 sentinels, core lost r151 with ammo 0); a spike needs no ammo, hits
#   every enemy beside it 12 per 4 rounds (R-SPK-01) from the next round (R-SPK-05): 4 strikes > 40 HP.
#   출처: experiments/2026-12-01-v91-claim/intr91.py, docs/build-v91-claim-intercept-2026-12-01.md. 가설(출처: 사용자
#   2026-12-01). 상태: switch (False; per-map overrides only).
#   v104: a sixth element h2 (fifth None = both seats) puts healers first: an enemy builder within h2 of my core standing
#   orthogonally beside a damaged enemy building (heal +4/round beats one counter-spike's -3: Pantheon 550 heals on 3 of 5
#   spikes, Clankers 542 on 9 of 22, docs/build-v99-reactive-mines-2026-12-01.md 6) is a target even outside r2 and before
#   it was seen twice, and is served first (icpt.py). 출처: docs/build-v104-intercept-all-2026-12-01.md.
#   v108: a seventh element r_from (0 / absent = from the start): off before that round; an eighth r_arm: a builder
#   intercepts only after it saw an enemy builder within r2 by round r_arm itself (DL land.intercept arm). 출처:
#   docs/build-v108-samso-fano-a-tf-2026-12-01.md.
#   v121: a ninth element `still` (truthy): a foe only where it stops - an enemy builder seen on the very same tile in
#   this builder's last turn too (a walker moves a tile a round, so the Chebyshev-1 rule holds all along its walk; server
#   TF samso A v84-v88 stepped out of every new spike's reach and walked round, and the r20-26 spikes cost my (7,9) Ti
#   harvester). Mark detail ` st=1`. 출처: docs/build-v121-samso-a-tf-stop-2026-12-01.md.
#   v128: a tenth element `hold` (rounds; 0 / absent = off): a builder born at or after r_from that saw an enemy builder within r2 itself in the
#   last `hold` rounds (from r_from, below its cap) stays within Chebyshev 2 of my core block instead of other work (mark
#   DL land.intercept hold). 출처: docs/build-v128-dovre-a-fable-2026-12-02.md.
_p("land.intercept", False, SWITCH)
# land.ring — v94 (False = off, the base): (r_end, ((core_x, core_y), tiles[, {"n": k, "keep": t}]), ...): per seat, the
#   top-left of that seat's core and its tiles in order, (x, y) / (x, y, "s") a spike, (x, y, "m") a mine. Until r_end
#   the builder numbered n (default 0; not the raider, not in the squad, not on an economy map) builds each tile that
#   has no building, again after it is gone, while the stock after it keeps `keep` (default 0); the nearest of the
#   first four such tiles goes first; a tile not done within 20 rounds rests 40 (ring.py). Marks: DL land.ring.
#   v121 seat option "now": True builds in the same turn as the step that reaches the stand (mark detail ` now=1`).
#   왜: Pantheon's builder stands by my core from r8-13 and spikes its entrance band (Chebyshev 2) from r9-14 (server:
#   we 8-165 on the six open maps, 120 core kills); "we eat rocks" spikes its core's four diagonal corners at r2-6 and
#   beats Pantheon fano 16/18, hallands 7/8: the corner spikes' reach covers the whole entrance band (R-SPK-01).
#   출처: docs/pantheon-center-2026-12-01.md (R1-R7), docs/build-v94-ring-intercept-2026-12-01.md.
#   상태: switch (False; per-map overrides only).
_p("land.ring", False, SWITCH)
# land.deny — v107 (False = off, the base): (r_end, ((core_x, core_y), tiles[, {"n": k, "from": r, "keep": t}]), ...):
#   per seat, the top-left of that seat's core and its tiles in order, (x, y, kind, give_up[, gate]) with kind "b"
#   barrier, "s" spike, "m" mine. Until r_end the builder numbered n (default land.deny_n; not the raider, not in the
#   squad, not on an economy map, after a scripted order) builds each tile once, in list order, from an orthogonal
#   neighbour; a tile is dropped when it holds a building, after its give_up round, or 40 rounds after the first try.
#   Gates: None, "nosent" (dropped once an enemy sentinel is known), "sent" (only once one is known); seat option
#   "gate_tur": (r_by, tiles) - nothing until the builder knows an enemy turret on a listed tile by r_by. Marks: DL land.deny.
#   왜: the top teams expand in a fixed order (72 map x team cells, first three harvesters repeat at median 1.00): a tile
#   they always take can be taken first (barrier on the ore / the 1-wide corridor to it, spike beside the line).
#   출처: docs/expansion-targets-2026-12-01.md, docs/build-v107-deny-targets-2026-12-01.md. 가설(출처: 사용자
#   2026-12-01). 상태: switch (False; per-map overrides only).
_p("land.deny", False, SWITCH)
# land.deny_n — the default builder number of land.deny. 상태: undecided.
_p("land.deny_n", 2, UNDECIDED)

# =====================================================================================================================
# guard (v110, docs/build-v110-zone-guard-2026-12-01.md): the distance-edge guard of my harvesters and core-side line.
# zguard.py (Builder.turn branch, after land.intercept)
# =====================================================================================================================
_g("zguard")

# guard.zone — v110 (False = off, the base): (r2, h, keep, cap, n[, z[, m[, busy_walk[, safe]]]]). Intruders = enemy builders
#   within r2 of my core on my side (seen, plus the track.share board's); threatened tiles = free tiles touching >= m of my
#   harvesters / near-core (Chebyshev z) line tiles, within Manhattan h of an intruder (and among foetrack.cands when
#   known). Each intruder (up to n) gets the lowest-scoring free builder of mine I see, score max_t(|me - t|_1 -
#   (|intruder - t|_1 - 1)) (my build takes a round). A guard spikes beside an urgent intruder (Manhattan 2 of a
#   threatened tile, or standing still; not within Chebyshev 2 of my core block), else mines its next step; only a spare
#   builder (no task, idle or guarding last turn) takes a greedy step / holds. Spends keep `keep` (+ the threat R* while a
#   turret threat is seen), at most cap per builder; skipped once the turn used 4 ms (zguard.py).
#   Marks: DL guard.zone spike / mine / go / hold.
#   v117 ninth element safe (default 0 = v110): 1 = the line-safe guard: no spike / mine on my task's planned tiles, my
#   lost conveyors' tiles, my lines' tips, my core's 8 entrance tiles, nor on a harvester's last outlet; a spike only
#   beside an intruder that stood still beside a damaged building of mine (attacking it), a walking one gets the mine;
#   a spare builder walks / holds only while its intruder is within Manhattan 2 of a threatened tile
#   (docs/build-v117-zone-guard-rollout-2026-12-01.md). Mark DL guard.zone line (a refused line tile).
#   왜: 사용자 아이디어 "거리 우위 수비"(출처: 사용자, docs/RULINGS.md 2026-12-01 16:1x): our builders did not answer
#   enemy builders on our side (fano A sentinel (3,7), samso A tempo, hallands B (23,26) spike fort). Builders move only
#   cardinally (Direction.is_cardinal) so Manhattan is the walking distance. Server losses: 93% of the enemy harmful
#   builds beside our critical tiles came while no builder of ours kept the user's inequality (edge110.py, 527 games).
#   출처: docs/build-v110-zone-guard-2026-12-01.md. 상태: switch (False; MAPCFG fano@3,3 and hallands@28,28 only).
_p("guard.zone", False, SWITCH)
# guard.hop — v131 (False = off, the base): with guard.zone on, an intruder's distance to a threatened tile dE(t) counts
#   one launcher hop: mgraph.hop1(intruder, t) = min(|intruder - t|_1, 2 + the walk from the throw disc of a launcher on
#   a cardinal neighbour of the intruder) instead of |intruder - t|_1 (walls and the pit ignored: a lower bound, so the
#   guard keeps its edge against a builder that can hop). Off: zguard does not import mgraph, game for game the same.
#   왜: 사용자 아이디어 "이동 그래프"(출처: 사용자, docs/RULINGS.md 2026-12-02 00:3x UTC): a step is 1 round, a hop 2
#   rounds + one launcher's Ti; TF / Fable throw builders 5-7 tiles per 2 rounds (server chains sognefjord / samso /
#   tjorn r2-r8, predicted to the round by the graph: docs/build-v131-movegraph-2026-12-02.md 3). 출처: 같은 문서.
#   가설 (no server or puppet evidence that the guard loses to a hopping intruder yet). 상태: switch (False, no MAPCFG).
_p("guard.hop", False, SWITCH)

# =====================================================================================================================
# home guard (v128, docs/build-v128-dovre-a-fable-2026-12-02.md): the core spawns a guard when an enemy builder lingers by
# it late and no builder of mine is home. hguard.py (core_unit.turn, before the base's spawn)
# =====================================================================================================================
_g("hguard")

# home.guard — v128 (False = off, the base): (r_from, cheb, stand, keep, cap, gap[, my core tile: that seat only]). From
#   round r_from the core watches enemy builders within Chebyshev cheb of my core block; one that stays within Chebyshev
#   1 of a tile seen in the core's last turn for `stand` turns in a row is an intruder. With an intruder, no builder of
#   mine within Chebyshev cheb + 1 of the block, a free worker number and the stock keeping `keep` after the price, the
#   core spawns one builder on the free ring tile nearest it (not in an enemy spike's reach), at most cap guards, one per
#   gap rounds. The guard is an ordinary worker; land.intercept (same MAPCFG cell) makes it spike beside the intruder.
#   Marks: DL home.guard see / spawn / hold / full.
#   왜: server dovre A vs Fable Maximus v87-v92 (5 games, core lost r330-r338 while we led on Ti): its r80 builder stands
#   by my core from r190 and builds the sentinel (4,5) r223; no builder of mine is within Chebyshev 5 of my core r190-r224
#   and the core answers only after the first hit (r225-226). 출처: docs/fable-o1-losses-2026-12-01.md 1 (D),
#   docs/build-v128-dovre-a-fable-2026-12-02.md. 상태: switch (False; MAPCFG dovre@2,2 only).
_p("home.guard", False, SWITCH)

# =====================================================================================================================
# core apron (v136, docs/build-v136-core-apron-2026-12-02.md): no empty tile in front of my core when Ti is surplus, and a
# spike at once on the tile an enemy builder walks up to. apron.py (core_unit.turn after home.guard; Builder branch
# "apron" before the core heal; botcore wraps the builder controller for spike.trap)
# =====================================================================================================================
_g("apron")

# apron.core — v136 (False = off, the base): (r_from, ch, keep, cap, gap[, opts]). From round r_from the core fills the
#   empty tiles within Chebyshev ch of my core block (not ore, not two kept ring tiles, not a line tip, not an entrance
#   unless opts "ent", never one that cuts the area's ways out) through one apron builder it spawns when the stock pays a
#   builder + the barriers + keep (at most cap, gap rounds apart); a hot tile (an enemy builder within Chebyshev 2, or an
#   enemy building stacked within Chebyshev 2 of my core beside it) spawns it at once and takes my spike; the front tiles
#   take my spike while fewer than `spikes` of mine stand in the apron, then barriers; my harvesters' outlets stay open.
#   opts: ring_keep (2), ent (False), react (True), keep_r (30), gap_r (6), fill (8), for (80), spikes (2), sd (False),
#   seat ((x, y): that seat only).
#   Coordination: no reactive spawn while home.guard is set for the seat and an enemy builder is in sight. Marks: DL
#   core.apron spawn / react / fill / done / skip.
#   왜: user review 2026-12-02 02:4x ④ (docs/RULINGS.md): dovre A vs Fable (8eb799a5 g3) my stock 1,075-1,365 Ti r190-r224
#   with no builder home while Fable barriered my free entrances (4,3) r197 / (2,4) r199 and put sentinels on (4,5) r223,
#   (5,3) r237, (2,5) r303 (tiles held only by my 5-HP mines): "do not leave empty space in front of our ground". 출처:
#   docs/build-v136-core-apron-2026-12-02.md. 상태: switch (False; MAPCFG cells only).
_p("apron.core", False, SWITCH)
# apron.trap — v136 (False = off): a builder's can_build_* is False for a tile orthogonally beside it whose building would
#   leave it no passable orthogonal neighbour (apron.TrapCT). Mark: DL spike.trap refuse.
#   왜: user review ⑤: tjorn B (3a8dc32c g2) my builder built spikes (13,15) r72 and (14,14) r76 around its stand (13,14)
#   (walls on the other two sides) and stood there to the end. 상태: switch.
_p("apron.trap", False, SWITCH)
# apron.siege — v136 (False = off): n. defense.rush's heal-first rule (a builder within heal_radius of my hurt core heals
#   it and even-numbered builders never walk to answer, defend.rush) is off while n or more enemy sentinels / gunners are
#   rush targets: every builder attacks one beside it, else walks beside one (or builds the rush spike). Mark: DL
#   core.siege fight. 왜: user review ④: dovre A (8eb799a5 g3) r230-r329 my builders' actions by my core were 100% core
#   heals (17-30 a 10-round band), 0 attacks, while sentinels (4,5) r274, (5,3) r286/294, (2,5) r303 (no free spike tile
#   beside any: my conveyors and walls) shot 27 a round against 12 of heals. 상태: switch.
_p("apron.siege", False, SWITCH)

# =====================================================================================================================
# antilau (v79, docs/build-v79-senja-tf-2026-11-30.md): a sentinel on the line of the enemy's wall launcher.
# antilau.py (Builder.turn branch, after core healing, before choke)
# =====================================================================================================================
_g("antilau")

# antilau.tiles — v79 (False = off, the base): False or (((core_x, core_y), (sx, sy, facing)[, {"until": r}]), ...): per
#   seat, the top-left of that seat's core, a sentinel tile of my side and its facing ("north", ...). When a builder
#   knows an enemy launcher on that sentinel's line (get_attackable_tiles_from) and the tile is empty, it walks beside it
#   and builds the sentinel (again after it is gone, while the launcher is still known) while the stock keeps
#   antilau.keep above the price. A game without such a launcher is unchanged. Meant only for MAPCFG.
#   Seat options: "until" (last round), "more" ((sx, sy, facing), ...) further sentinels built once the team is switched
#   (antilau.mode) from round "more_from" while the stock keeps "more_keep" over the price (tried, not used: build note 3).
#   Marks: DL antilau.sentinel seen / build / rest.
#   왜: senja TF seals its side of the wall gaps and throws builder after builder from one launcher by the wall
#   ((21,14) / (21,11)); the thrown builders' sentinels tie my builders to the rush answer and their harvesters take my
#   side's ores (V75 v the TF senja puppets: 13,760 / 17,710 and 8,860 / 20,120 Ti). A sentinel's line passes walls
#   (R-SEN-03), 5 straight (R-TUR-02); 18 a shot v a launcher's 30 HP (doc constants). 출처: experiments/2026-11-30-v79-senja-tf/
#   (관측: puppet throws, 계산). 상태: switch (False; per-map overrides only).
_p("antilau.tiles", False, SWITCH)
# antilau.keep — the stock the anti-launcher sentinel must leave (Ti). 상태: undecided.
_p("antilau.keep", 10, UNDECIDED)
# antilau.mode — v79 (False = off): False or (("<section>.<key>", value), ...): the settings every unit of my team
#   switches to once the enemy launcher on my seat's antilau line is known (a builder sees it and reports it as
#   R_ETURRET; the core then sets S_NEWNUM bit 12, antilau.AL_BIT, every builder switches when it reads it). The opening
#   before that is the base's own. Meant only for MAPCFG. Mark: DL antilau.mode on.
#   왜: an opponent's opening is told by that launcher (senja TF r16, seen r21); what beats it (its economy race) loses
#   to the other opponents when played from round 0 (docs/build-v78-cells-2026-11-30.md 4). 상태: switch (False).
_p("antilau.mode", False, SWITCH)

# =====================================================================================================================
# throw (v67, docs/build-v67-throwmaps-2026-11-30.md): the launcher raid on the width-2 pit maps. throwraid.py (botcore
# unit dispatch: Raider, ThrowLauncher; CoreHook on the core)
# =====================================================================================================================
_g("throw")

# throw.raid — v67 (False = off, the base): False or (first, period, cap, ((core_x, core_y), L, Q, T), ...): from round
#   first, every period rounds, cap times, the core spawns a raider (when the stock pays a builder + throw.keep); a
#   builder born on such a round walks to Q (orthogonal neighbour of L), builds the launcher on L when there is none,
#   is thrown onto the next tile of T (round the list) and, landed, builds spikes beside the enemy lines it sees (else
#   walks to the enemy core). Per seat: the top-left of that seat's core, L, Q, T (engine coordinates). Meant only for
#   MAPCFG. Marks: DL throw.raid spawn / launcher / throw / spike.
#   왜: on andoya / sognefjord every top team throws builders that spike the enemy lines (decoded top-vs-top: the
#   winner built 10-20 spikes on the loser's side by r200; we threw 0-2); its local copy (thx) beat V65 16 of 16.
#   출처: experiments/2026-11-30-v67-throw/README.md. 상태: switch (False; per-map overrides only).
_p("throw.raid", False, SWITCH)
# throw.keep — the stock a raider spawn, its launcher and each of its spikes must leave (Ti). 상태: undecided.
_p("throw.keep", 40, UNDECIDED)
# throw.siege — v98 (False = off, the base): False or (dmax, bar, hvd): a landed throw.raid raider works the enemy core's
#   ring instead of any line it sees. Spike spots are free tiles at Chebyshev 2..dmax of the enemy core block, scored
#   2 x enemy conveyors / splitters / harvesters touching it + the enemy core entrances (the 8 tiles orthogonally touching
#   the core block) touching it that no spike of mine covers yet; enemy harvesters within Chebyshev hvd of the core count
#   at any distance <= dmax + 1. With nothing to spike and bar True, it puts a barrier on a free entrance tile or a free
#   Ti ore tile within Chebyshev 3 of the enemy core (a tile a line or a harvester needs); bar 2 puts the barrier on a
#   free core-side Ti ore tile (Chebyshev <= 3) before any spike. Then it waits on the Chebyshev 3 ring. Marks: DL throw.siege spike / barrier / wait.
#   왜: O(1) beat Clankers on sognefjord (48a73b2b g1, core kill r553) by two builders thrown at r17/r19 that stayed
#   at Clankers' core all game: spike (28,12) r27 killed the two core-side harvesters, 4 spikes at Chebyshev 2 covering
#   all 8 entrances ((30,12)(32,9)(35,11)(33,14)), barriers on 3 entrances and the 2 core-side ore tiles; Clankers'
#   collected Ti stopped at 440 from r100. Our raiders (same landing (19,13)) spiked mid-map lines: 0-2 spikes near
#   Clankers' core, Clankers 16-19k. 출처: docs/build-v98-others-defence-2026-12-01.md. 상태: switch (False; MAPCFG only).
_p("throw.siege", False, SWITCH)


# =====================================================================================================================
# track (docs/nypc-port-plan-2026-12-01.md P1): foetrack.py (core_unit.sense / write_all, Builder.read_comms, icpt.step)
# =====================================================================================================================
_g("foetrack")

# track.share — P1 (False = off, the base): (r2, stale[, "still"]). With "still" (v112) land.intercept answers a board
#   intruder only while it stands on one tile (two sightings on the same tile: building / mending), not one walking past
#   (a rusher drew my builders out: aland A RUSHT, docs/build-v112-track-share-2026-12-01.md). The core writes the enemy builder it sees within r2 of my core on
#   my side of the map (the nearest to my core) into the S_ENEMY threat tile as kind 2 when it writes no other threat (on
#   odd rounds over a turret); builders put it on a board with their own sightings (dropped after `stale` rounds unseen)
#   and land.intercept answers a lingering intruder of the board that the builder does not see itself. foetrack.cands
#   narrows where an intruder is heading (for guard.zone). Marks: DL track.share pick / use.
#   왜: builders answer only intruders in their own sight (r2 20); the core (r2 36) shares an enemy builder only while it
#   is being hit (core_unit.sense) and builders do not read kind 2 (Builder.read_comms). 출처: NYPC 2026 2nd place
#   OPP_TRACKING.md / mybot.cpp 685-760 (destination sets) and 3842-3870 (attribution); docs/nypc-port-plan-2026-12-01.md
#   3 item 1. 가설. 상태: switch (False).
_p("track.share", False, SWITCH)

# track.word — v119 (False = off, the v110-v118 rule): which rounds the core's S_ENEMY threat word carries the shared
#   intruder (track.share). False: every round it writes no threat of its own, and on odd rounds also over a turret
#   (kind 1). "free": only on rounds it writes no threat of its own - a turret it reports (kind 1, the one word that
#   tells builders out of sight of an enemy sentinel / gunner where it stands, Builder.read_comms) is never displaced.
#   왜: samso B RUSHT seeds 10 / 11 (docs/build-v119-samso-b-clankers-2026-12-01.md): RUSHT's turrets hit my core r96+;
#   the core, being hit, reports them every round, and track.share put the walking intruder over them on odd rounds.
#   Builders learn a turret only from a kind-1 word; with half the reports gone a builder learned / refreshed the turret
#   tiles at other rounds, its danger map and path changed (r108 first different move) and the game was lost (W r492 ->
#   L r975 / L r1000) with no guard.zone mark. 출처: replay diff (experiments/2026-12-01-v119-samso-b/). 상태: switch.
_p("track.word", False, SWITCH)

# =====================================================================================================================
# pocket (v129, docs/build-v129-tjorn-choke-2026-12-02.md): my spike on the door of a walled pocket by my core, put there
# by a builder my own launcher throws in at once. pocket.py (botcore: Hook on the core, PocketBuilder, PocketLauncher)
# =====================================================================================================================
_g("pocket")

# pocket.spike — v129 (False = off, the base): False or (R, s, L, T, S, opts): the core spawns a builder on ring tile s
#   at round R (stock >= builder + launcher + spike + keep) - or, opts "racer", the builder of mine on s at R..by that
#   sees an enemy builder in opts "zone" - it builds my launcher on L, is thrown onto T, builds my
#   spike on S and stays on T healing it (pocket.py docstring). Meant only for a seat set MAPCFG["<map>@<core x>,<core y>"].
#   Marks: DL pocket.spike spawn / launcher / throw / land / spike / heal / free / skip.
#   v134 opts "walk" (L None): no launcher - the first core turn of rounds R..by on which my core sees an enemy building
#   on T or an enemy builder on S, it spawns one builder on s that walks to and spikes each listed tile in turn, then
#   plays on as a normal builder (docs/build-v134-tjorn-a-pocket-spike-2026-12-02.md; marks "spawn walk", "spike walk",
#   "free walk done|clear|time").
#   왜: tjorn (7,10) / (14,10): a sentinel there shoots the seat's core and only a builder on (8,10) / (13,10) reaches
#   it (tools/chokes.py: deg4 1); TF throws a builder there by r8 and builds that sentinel at r9 in every server tjorn
#   game since v76 (A 19/19, B 19/19). User review 2026-12-02 00:2x ("스파이크를 먼저 그 길목에 배치").
#   출처: user + server decode (docs/build-v129-tjorn-choke-2026-12-02.md 2). 상태: switch (False; per-seat overrides only).
_p("pocket.spike", False, SWITCH)

# =====================================================================================================================
# fguard (v143, docs/build-v143-sognefjord-a-fable-2026-12-02.md): a builder born in the first round outside the race
# order that walls the empty tiles beside my core-side harvesters and answers the first enemy builder at my core-side
# lines. fguard.py (botcore: Hook on the core, Guard; race_sched: built_already, the own-building reroute)
# =====================================================================================================================
_g("fguard")

# front.guard — v143 (False = off, the base): False or (R, s, walls, zone, cap, wait_by, quiet, by). The core spawns one
#   builder on ring tile s at round R; it never takes a worker number, keeps off the race order's tiles, and each turn
#   (1) counter-spikes an enemy spike that reaches a core-side piece of mine (Chebyshev 6 of my core block) on the tile
#   that reaches most of its heal tiles, heals that spike, attacks the enemy spike; (2) spikes beside an enemy builder
#   within Chebyshev `zone` of such a piece, on the tile that reaches most of the tiles from which a spike could be built
#   onto my pieces; (3) rebuilds a lost core-side harvester whose ore no enemy spike reaches, attacks an enemy building on
#   a tile of my line; (4) builds my barrier on each tile of `walls` once the order no longer stands there; at most
#   `cap` spikes; it self-destructs (its +20 % cost scale) at round wait_by if no enemy builder came, `quiet` rounds
#   after the last one, or at round `by` (fguard.py docstring). Per seat set MAPCFG["<map>@<core x>,<core y>"] only.
#   Marks: DL front.guard spawn / wall / spike / counter / heal / attack / rebuild / see / end.
#   왜: sognefjord A vs Fable Maximus 0-13 on the server: my first two builders play a scripted copy of Fable's opening
#   to r70 and the core spawns nothing else, 434-444 Ti idle r2-r11; Fable's r0 builder walks to (9,11) r18-20, spikes
#   (7,11) (the only empty tile beside both core-side harvesters) r23-25 and kills them r32 / r40, never rebuilt; my first
#   counter-spike r38 (local) / r84 (server). User review F1 2026-12-02 11:xx ("처음만 막으면 될것 같아").
#   출처: user + docs/review-f1-sognefjord-a-fable-2026-12-02.md. 상태: switch (False; per-seat overrides only).
_p("front.guard", False, SWITCH)
# front.auto — v145 (False = off, the base): False or a dict of options. The generalised front.guard
#   (docs/build-v145-front-defense-2026-12-02.md): the core (fguard.Hook) spawns ONE guard builder in rounds 0..until
#   (default 30) on the first round its script spawns nothing, the stock pays a builder + `reserve` (default 100) and a
#   ring tile is free (not a script spawn tile, not on the script's walk; the ring tile nearest the map centre first);
#   it names the new id XOR fguard.GMAGIC in S_NEWID. The guard plays fguard.Guard with no listed tiles: the core-side
#   pieces are my harvesters / conveyors / splitters / barriers within Chebyshev 6 of my core block as it sees them;
#   counter (enemy spike on them: my spike on the free tile beside it that reaches most of its heal tiles and its
#   healers, my stand out of its reach; heal; attack while it stands), intercept (an enemy builder within `zone` of them
#   that stopped: my spike beside it; a walking one: my mine on its next tile when I stand beside that tile, else I walk
#   to stand by it), rebuild a lost harvester once no enemy spike reaches it, attack an enemy barrier on my line / ore /
#   core ring. Options: until, reserve, zone (3), cap (4 spikes), mines (2), wait_by (80), quiet (15), by (250).
#   It self-destructs as front.guard (none / quiet / time).
#   왜: user review 2026-12-02 (docs/RULINGS.md): empty tiles by my harvesters, the first rusher, opening Ti idle (Ti
#   430-470 r2-r11 on scripted seats), the enemy spike first then the harvester, enemy walls on my line. v143 did it for
#   one seat with listed tiles; this is the same rules with tiles found at run time. 상태: switch (per-map MAPCFG).
_p("front.auto", False, SWITCH)
# front.fill — v145 (0 = off): n. With front.auto (or front.guard) the guard puts my barrier on up to n empty tiles
#   within Chebyshev 1 of a core-side harvester of mine that already delivers (an orthogonal conveyor / splitter / core
#   of mine), not an ore's outlet (no free ore orthogonally beside it), not my core ring, not a tile my race order still
#   uses, and only when its passable orthogonal neighbours stay joined without it (a walk round within 3 tiles).
#   Mark: DL front.guard fill. 왜: user 2026-12-02 "하베스터 옆 빈칸을 비워 두지 말고 벽이나 지뢰로 채워라": an enemy
#   spike is built only on an empty tile, and the tiles within its reach of a harvester are those. 상태: switch.
_p("front.fill", 0, SWITCH)


# =====================================================================================================================
# end (v74, docs/build-v74-endgame-harvesters-2026-11-30.md): the endgame harvester dump for the second tiebreak.
# enddump.py (botcore: Dumper.pre before a builder's turn, Dumper.post after the core's)
# =====================================================================================================================
_g("enddump")

# end.dump — v74 (False = off, the base): in the last rounds builders walk to free ore they reach by r999 and spend the
#   stock on harvesters (any ore, connected or not); on a race map only after the seat order's last op, and the
#   varanger order is TF's newer one whose builder 4 lives after r975 (race_sched_v74). The core spawns one dump builder
#   when none can (oresund: r994, 6 steps). Contact maps: a builder leaves its job only from end.contact_from, just in
#   time for its walk. Marks: "end-dump ...".
#   왜: the r1000 tiebreak is titanium collected, then live harvesters, then stock (doc:21); spent titanium is not taken
#   off. Varanger seat A lost to TF 24 v 25 harvesters (TF builds one at r999), oresund A and the mirrors were coin flips
#   with the same harvesters (experiments/2026-11-30-tiebreak/README.md). 출처: 모방 (TF, varanger r999) + 자체 가설. 상태: switch.
_p("end.dump", False, SWITCH)
# end.contact_from — v74: with no race order on, no builder leaves its job for the dump before this round, and the core's
#   dump spawn waits for it. 왜: defence before ~r980 stays as it was (a 500 HP core is not lost in 20 rounds). 상태: undecided.
_p("end.contact_from", 980, UNDECIDED)
# end.keep — v74: on contact maps a dump build before r996 and the dump spawn leave this much titanium (repairs). 상태: undecided.
_p("end.keep", 30, UNDECIDED)
# end.spawn — v74: the core's dump spawn (True) or builders only (False). 상태: switch.
_p("end.spawn", True, SWITCH)
# end.sched_blk — v77 (False = off, the base): in race mode the dump's board counts the blocking buildings of both seats'
#   race orders (barriers, spikes, turrets, harvesters) as walls before it has seen them. 왜: on gotland with TF's order
#   the seal's barrier stood on the planned walk (r900 plan d=38, stuck at (7,0) from r918, no harvester; collected
#   and harvesters tied with TF, stock 973 v 985 lost; docs/build-v77-new-tf-2026-11-30.md). 상태: switch.
_p("end.sched_blk", False, SWITCH)


# =====================================================================================================================
# side (v130, docs/build-v130-side-spike-2026-12-02.md): the side spike on a posted enemy builder and its spike.
# sidespike.py (Builder.turn branch "sidespike", after land.intercept, before guard.zone and unspike)
# =====================================================================================================================
_g("sidespike")

# side.spike — v130 (False = off, the base): (r2, keep, wait, clock[, my core tile: that seat only]). An enemy builder B
#   I see on the same tile as in my last turn (or a lingering one on the track.share board), Chebyshev 1 from a known enemy
#   spike S within r2 of my core corner and on my side, with no spike of mine beside both: the nearest builder of mine I
#   see walks to a stand out of every known enemy spike's reach and builds a spike on a tile Chebyshev 1 from B and from S
#   (a tile diagonal to B first: B builds only on its orthogonal tiles), keeping `keep` after it; then heals it from that
#   stand while S stands. Gives up after `wait` rounds without a build or `clock` rounds after it (S not taken again for
#   `clock` rounds). Marks: DL side.spike take / build / hit / end.
#   왜: a spike hits every enemy on its 8 neighbours 12 per 4 rounds and a bot on a tile takes the hit there (R-SPK-01,
#   R-SPK-03); a builder heals only an orthogonal neighbour, never itself (R-HEAL-01): the posted builder dies in 4 strikes
#   while it mends its spike, which then goes unmended; the enemy spike strikes my spike, not my healer at Chebyshev 2.
#   My base answered beside the spike only and held a heal duel (server a602e411 g6 sognefjord A: 328 rounds, 125 enemy
#   heals v 99 mine; experiments/2026-12-02-v130-side-spike/pattern.py). 출처: 사용자 2026-12-02 00:2x UTC 기보 리뷰
#   (docs/RULINGS.md), 가설. 상태: switch (False; per-map overrides only).
_p("side.spike", False, SWITCH)

# =====================================================================================================================
# reconnect (v135, docs/build-v135-relink-2026-12-02.md): the abandoned harvester's line first, and home spikes that never
# shut a builder's walk. reconnect.py (Builder.turn branch "reconnect", after defend / emergency, before rmine and the
# other home guards; spike spots of unspike, the duel and side.spike)
# =====================================================================================================================
_g("reconnect")

# reconnect.on — v135 (False = off, the base): (D, left, free). My task of the round (the ore the core gave me on the
#   board) goes before rmine / icpt / sidespike / zguard / land / ring / antilau / deny / choke / snatch / unspike / ld /
#   raid when a titanium harvester of mine stands on its ore, was not built by this task, does not deliver, is within
#   Chebyshev D of my core block, and at least `left` rounds remain; free = 1: its builds keep no R*. Marks: DL
#   line.reconnect take / done.
#   왜: server games v90+ against Clankers, TF, Fable, O(1), Pantheon (181 games, experiments/2026-12-02-v135-relink
#   measure.py / ores.py): in our 134 losses a cut titanium ore comes back in 36% by r500, median 237 rounds (the opponent
#   in the same games 96%, 58 rounds); 76% of our cut harvesters die before any relink (opponent 28%). Local diagnosis
#   (clk79 samso B, clk71 dovre B): the reopened task was assigned, its builder's turns went to unspike / defend for 100+
#   rounds and its conveyors waited for R* (bank_hold). 출처: 사용자 2026-12-02 02:4x UTC ③ (docs/RULINGS.md). 상태: switch.
#   v145: (D, left, free, dead): dead = 1 also promotes my task on a titanium ore whose harvester of mine died (my map
#   showed it standing; now the tile is empty) once no enemy spike I know reaches it (the spike first). Mark: DL
#   line.reconnect take "... dead". 왜: server dovre B v107 vs Clankers, harvesters (25,29) dead r90 rebuilt r712,
#   (29,25) dead r101 rebuilt r860 (docs/build-v145-front-defense-2026-12-02.md).
_p("reconnect.on", False, SWITCH)
# reconnect.seal — v135 (0 = off): R. A spike spot of unspike, the duel or side.spike within Chebyshev R of my core block
#   is refused when a building there cuts the walk between its passable orthogonal neighbours (no way round within
#   Chebyshev 5 of the tile; unknown tiles pass). Mark: DL line.reconnect seal (once per tile).
#   왜: 24 of 134 server losses had my core's area shut to every builder of mine by my own building (dovre B 9 of 14,
#   mostly unspike spikes; seal.py); dovre B clk71 local: four unspike spikes sealed the core r300-r1000 and three
#   harvesters stayed cut 860 rounds. 상태: switch.
_p("reconnect.seal", 0, SWITCH)
# reconnect.retake — v135 (0 = off): L. A builder takes an ore the core gave it again (board: claimed by me) although it
#   ended that ore with R_DONE, once more than L rounds passed since that R_DONE (the core closes a done ore within a few
#   rounds; a claim by me after that is the core's re-give of a cut line). Mark: DL line.reconnect retake.
#   왜: builder.finished makes such a re-give a ghost claim for econ.assign_timeout (150) rounds, then the core holds that
#   builder out 100 rounds (claim.ghost's finding: 53 in 16 of 35 games). In the samso B clk79 diagnosis game the cut
#   (18,16) went back to its first builder at r64 and was first worked at r258, and with every worker holding a claim the
#   three cut north ores (rewatch r96) went to nobody until r305. claim.ghost "core" (off in V75) skips that builder
#   instead; here the nearest builder keeps it. 상태: switch.
_p("reconnect.retake", 0, SWITCH)
# reconnect.preempt — v135 (False = off): core side (dec_claim.rc_preempt). A cut titanium line (an ore lam.on_cut marked:
#   rewatch or a builder's R_REOPEN) still open after the assignment, cut at most 40 rounds ago and not yet preempted for
#   this cut, takes the claim of a builder whose claim is no cut line, held >= 10 rounds (the nearest by its last ore;
#   not the raider, squad, pulsers, culled; one preemption per builder per 30 rounds); that claim reopens. Mark: DL
#   line.reconnect preempt.
#   왜: the core gives only to free builders; with every builder holding an expansion claim while it guards home, the
#   three cut north ores of samso B clk79 (rewatch r96) went to nobody until r305. The first form (any cut, again and
#   again) took a builder off its expansion every 150 rounds for a dead harvester's ore (clm70b sognefjord B).
#   상태: switch.
_p("reconnect.preempt", False, SWITCH)
