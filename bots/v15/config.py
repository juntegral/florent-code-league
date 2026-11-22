"""v14 = v13 SHIP3 (v12 SHIP2 + line.duel3) + the switches of docs/selection-argument-7.md (5, 11) as amended in its 13.2-13.3
(claim.first, claim.contest in the O3 form, the posture bundle tidef2 of O11 with posture.split and gate.ahead: posture.py);
every new switch off = v13 SHIP3 (entries.SHIP).
v13 = v12 SHIP2 + the switches of docs/selection-argument-5.md as amended in its 13.2-13.3 (chain.avoid with chain.duel_pay,
line.duel3, gate.clock, ring.corners); every new switch off = v12 SHIP2 (entries.SHIP).
v12 = v11 SHIP + the switches of docs/selection-argument-3.md (turret.verify, turret.hold, gate.recall, ring.hold2,
line.duel2); every new switch off = v11 SHIP (entries.SHIP).
v11 = v10 + the salvo clock and its add-ons (docs/selection-argument-2.md; every new switch off = the v11 base).
v10 = v4d + the home-cut answer (sections home, line, ring, gate; every switch off = v4d): docs/selection-argument-homecut.md
sections 5 and 7, homestate.py (core) and linedef.py (builders). Numbers of the new code come from engine-confirmed rules
(linedef.py and homestate.py docstrings), not from game results.

Settings of the v5b bot = v5 with v4a's economy-map changes kept to the maps with a plan (oresund, inari; eco section,
experiments/2026-11-20-v5-diag). v5 = v3 (combat path) + v4b's economy-map path + the spike axis (loop/queue.md items 11-13), each
item behind its own switch: c3.narrow, spike.home_clear, spike.forward (main_narrow.py, main_homeclear.py,
main_forward.py run one each; main.py runs all three). Every knob is a value; a candidate is one entry file that calls
merged({...}). Stage B: voltium first, the sentinel salvo (da-6), anti-turret gunners (da-4)."""

DEFAULT = {
    "bots": {"n_open": 4, "n_max": 6,            # n_max <= 7 (3-bit worker numbers on the board)
             "respawn": True, "spawn_gap": 1, "reserve_ti": 10,
             "cull_idle": True, "idle_rounds": 6,  # an idle builder reports idle after this many rounds
             "eco_n_max": 5, "eco_more_from": 12, "eco_n_open": 4},                     # builders on an economy map while >= eco_more_from ores are open
    "open": {"launcher": False, "home_spikes": 0},   # stage B
    "econ": {"ti_harvesters_early": 3, "ti_harvesters_max": 8, "max_chain": 40, "max_chain_far": 12, "build_order": "out",
             "expand_after_strike": True,
             "claim_enemy_side": True, "far_ore": "claim_only", "claim_only_min_ti": 300, "assign_timeout": 150,
             # max_chain_far: chain limit for ore nearer the enemy core than mine (long chains there get cut)
             "line_cap": 4.0,                     # harvesters one entrance line may carry (10 Ti/round / 2.5)
             "voltium": "harvest"},               # voltium ore is posted (only the volt.harvesters nearest are worked)
    "volt": {"harvesters": 2, "max_chain": 60, "first": True},
    "mines": {"detect": True, "clear": True, "lay_home": 0, "lay_lane": 0},  # laying: not in stage A
    "strike": {"mode": "burst", "squad": 3, "guns": 6, "depart_volt": 60, "fire_volt": 140, "fire_ti": 420,
               "ring_min": 3, "ring_max": 5, "avoid_spike": True, "hold_fire": True, "reinforce": True,
               "rally_dist": 7,                   # squad gathers at this Chebyshev distance from the enemy core
               "arrive_wait": 60,                 # rounds after departure before placing with whoever arrived
               "hold_max": 8,                     # rounds of placing before the salvo is released anyway
               "retry_gap": 40,                   # rounds before a new squad leaves after a squad is lost
               "home_keep": 2,                    # builders kept home while the squad is away
               "reburst_shots": 15},              # after the ammo runs dry, hold fire until this many shots are stocked
    "defense": {"heal": True, "heal_radius": 8, "threat_r2": 18, "alarm_r2": 50, "alarm_hold": 20,
                "anti_turret": "gunner",          # "gunner" | "spike" | "none"
                "turret_r2": 50,                  # enemy turrets within this of my core (or touching my buildings) are hunted
                "ammo_reserve": 24, "max_gunners": 2, "retire_gunner": True,
                "spike_cost": 8, "turret_line_cost": 4},   # path cost added near enemy spikes / on turret lines
    "sweep": {"on": True, "min_ti": 60},          # idle builders remove enemy buildings that take our harvesters' output
                                                  # or sit on ore of our half (docs/rules-audit.md fact 4)
    "eco_mode": {"script": True, "pulse": True, "pulsers": 1, "keep_ti": 0,
                 "start_slack": -100},             # start the pulse run when it falls short of the end by at most this much
    "late": {"pulse_from": 700, "pulse_keep_ti": 150, "pulsers": 2, "tiebreak_harvesters_at": 990},
    # item 11 (c3.narrow): builders do not walk or stand in reach of a known enemy spike (8 neighbours, R-SPK-01) when
    # another way exists; no ore is ever closed and no chain tile is refused for it. Reach not seen for age rounds lapses.
    "c3": {"narrow": False, "age": 60},
    # items 12-13: our own spikes (no ammo, doc:1119; a strike hits every enemy bot, and every enemy building with no
    # enemy bot on its tile, on the 8 tiles around it, R-SPK-01, R-SPK-03, and removes the mines there, R-MIN-03)
    "spike": {"home_clear": False,      # a spike beside an enemy spike or found mine near my core or touching my chains
              "home_r": 4,             # "near my core": Chebyshev distance from the core block
              "reach": 12,             # builders this far (Manhattan) from a target go for it
              "reserve": 20,           # titanium kept after paying for a spike
              "guard_rounds": 40,      # the builder stays beside its spike, healing it (R-HEAL-01), this long at most
              "forward": False,         # spikes beside enemy chains (the top teams' move)
              "forward_min": 2,        # enemy chain tiles a forward spike must touch
              "forward_per_builder": 3, "forward_gap": 10, "forward_nums": 2},  # builders numbered >= forward_nums go
    # v5b: v4a's economy-map changes, each by name; with v4_script_only they act only on a map whose plan matched
    # (oresund, inari: eco_script.py), elsewhere v3's economy path runs (experiments/2026-11-20-v5-diag)
    "eco": {"v4_script_only": True, "stale": True, "yield": True, "conv_first": True, "stand": True, "end_tb": True,
            "step_off": True, "generic_keep_ti": 20, "generic_start_slack": 0},
    "explore": {"grid": 4},
    "cpu": {"soft_us": 5000},
    "rng": {"ties": True},
    "debug": {"report": False, "log": False, "defx": False, "mark": False},   # mark: switch fire markers (mark.py)   # defx: v12 diagnosis 1 events (with log only)
    # v10 home-cut answer, one switch per method, named as in docs/selection-argument-homecut.md section 7. All off = v4d.
    # home.sense: HomeState and the alerts (no action); line.heal / line.rebuild / line.duel / ring.hold: builder answers
    # (linedef.py); gate.reserve: who and how many stay home on departure; gate.flow: the inflow forecast in the
    # departure gate. Every switch but home.sense reads HomeState; without home.sense it does nothing.
    "home": {"sense": False, "replace": False},
    "line": {"heal": False, "rebuild": False, "duel": False, "duel2": False, "duel3": False},
    "ring": {"hold": False, "hold2": False, "corners": False},
    # v14 gate.ahead (docs/selection-argument-7.md 13.2 O11, I7 H6): the salvo leaves PREP only while my measured titanium
    # inflow (CoreUnit.rate) is above 2.5 per enemy harvester any of my units knows (R-HAR-02 output; builders carry
    # their count in their heartbeats, core_unit.econ_ahead)
    "gate": {"reserve": False, "flow": False, "reserve2": False, "recall": False, "clock": False, "ahead": False},
    # v11 (docs/selection-argument-2.md sections 5, 11 and the amendments of 13), one switch per method; all off = the v11
    # base (v10's first candidate less gate.reserve, entries.BASE). salvo.reserve: from stock 140 until FIRE, new titanium
    # ore claims and builder spawns pass the value rule (5.2 / 13); salvo.first4: PLACE as soon as one squad builder
    # arrived, FIRE held until min(guns, 4) sentinels (13); spawn.safe: no spawn in reach of a live enemy spike (5.4);
    # home.replace: the spawn target adds the responders pinned by an attacker (5.3); gate.reserve2: every builder
    # holding a live alert stays home (5.4). walk.mirror is not built: diagnosis 1 (experiments/2026-11-21-v11-local/
    # diag1.txt) found the walls on the senja route not knowable from their mirror tiles.
    "salvo": {"first4": False, "reserve": False},
    "spawn": {"safe": False},
    # v12 (docs/selection-argument-3.md sections 5, 10, 11), one switch per method; all off = v11 SHIP.
    # turret.verify: an answer to an enemy turret at home counts as covering it only inside the rule clock of that
    # answer (answer.py); turret.hold: a gunner stops on a target whose HP did not drop over two shots (5.2);
    # gate.recall: a GO squad starved of Voltium for 2 x travel rounds is called home, and PREP does not leave starved
    # (5.3); ring.hold2: ring.hold triggered by an enemy barrier only, lost tiles not refilled (5.4); line.duel2:
    # line.duel on n_e = 1 tiles with the 14-round stop (5.4).
    "turret": {"verify": False, "hold": False},
    # v13 (docs/selection-argument-5.md sections 5, 7, 11 as amended in 13.2-13.3), one switch per method; all off = v12
    # SHIP2. chain.avoid: the chain plan leaves out the 8 tiles around every enemy spike the builder knows; an ore with no
    # way round is closed and the core holds that closure until a builder reports the blocking spike gone (5.1, O5, O6);
    # chain.duel_pay: before stock depart_volt a duel spike is paid only when a harvester stays paid too (O7; the
    # amended chain.avoid of 13.3 carries it, own key so it can be read apart); line.duel3: an enemy spike out of the
    # core's vision that touches a line of mine that was delivering is reported to the core, which names a duel on it
    # (line.duel2's rules, once per spike and game: 5.2, O1, O2); gate.clock: PREP does not leave while the measured net
    # core HP loss would end the core before the quickest salvo ends theirs (5.3, O8); ring.corners: a duel on an enemy
    # spike at d2 takes a free corner tile of my ring as its spot (docs/selection-argument-4.md 5.3 with the trigger of
    # docs/selection-argument-5.md 5.4)
    "chain": {"avoid": False, "duel_pay": False},
    # v13 add-on (docs/selection-argument-6.md sections 5, 7, 11 as amended in 13.2-13.3): raid.dry: when the core knows
    # an enemy spike touched my line, its inflow has been 0 for 12 rounds in a row, the salvo is in PREP, the stock is
    # below depart_volt and the core HP did not fall over alarm_hold rounds, one idle home builder goes to put spikes
    # beside the enemy's lines (2+ enemy line tiles in reach, out of known enemy spike reach); it returns to any home
    # task, and is not sent again after it dies until a closed ore reopens. raid.keep: it stays healing its spike.
    "raid": {"dry": False, "keep": False},
    # v14 (docs/selection-argument-7.md 5.2-5.3, 11 as amended in 13.2 O3, O11), one switch per method; all off = v13 SHIP3.
    # claim.first: off the scripted economy path and off economy maps, a new chain's harvester goes first, then its
    # conveyors from the ore back to the receiver (builder.plan mode "claim_first"); an ore with an enemy conveyor on
    # one of its four neighbours keeps "out" (a harvester feeds every receiving neighbour, R-HAR-04).
    # claim.contest (O3): the core names at most one contested ore a game: an own-half titanium ore (Manhattan to my core
    # block < to theirs) the enemy reaches before my harvester stands on it in the claim.first timing model
    # (core_unit.contest_pick), the nearest to me of those; it sorts before Voltium, skips the adjacent-ore wait, is a
    # harvester-only task (claim_only), and is reopened for its chain once my harvester stands (R_DONE -> OPEN once).
    "claim": {"first": False, "contest": False},
    # posture.split (O11): the core fixes the map class at round 0 from what it knows then (posture.py, core_unit.
    # posture_class): near when the Manhattan gap between the two 4x4 core rings is <= near_d for every enemy core
    # position still possible; claim.first and claim.contest act on near maps only. near_d 20 = the near/far cut of the
    # counts the tidef2 posture rests on (experiments/2026-11-22-selection-7/count7.py header, "near: D <= 20").
    "posture": {"split": False, "near_d": 20},
}


def _merge(base, over):
    out = {}
    for k in base:
        out[k] = dict(base[k]) if isinstance(base[k], dict) else base[k]
    for k in over:
        if isinstance(over[k], dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], over[k])
        else:
            out[k] = over[k]
    return out


def merged(overrides):
    return _merge(DEFAULT, overrides)
