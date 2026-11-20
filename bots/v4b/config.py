"""Settings of the v3 bot = v2 stage A + stage B (docs/strategy-v2.md, da-1). Every knob is a value; a candidate is one
entry file that calls merged({...}). Stage B: voltium first, the sentinel salvo (da-6), anti-turret gunners (da-4)."""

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
    "explore": {"grid": 4},
    "cpu": {"soft_us": 5000},
    "rng": {"ties": True},
    "debug": {"report": False, "log": False},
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
