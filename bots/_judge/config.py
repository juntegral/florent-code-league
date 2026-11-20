"""bots/_judge (tools/replay/judge.py only, never submitted): v4d + v7 switches (audit, repair, rush) + v8 strike.lean +
v9 chain (cut_aware, local_guard), each off by default (= v4d). Earlier text: settings of the v7 bot = v4d (v5b with the spike axis off: v3 combat + the oresund/inari plan path) + three switches
from the v7 diagnosis (experiments/2026-11-20-v7-diag): econ.audit, c4.chain_repair (repair), core.rush_defense (rush).
main.py all three; main_audit.py, main_repair.py, main_rush.py one each; main_off.py none (= v4d).
Earlier text: settings of the v5b bot = v5 with v4a's economy-map changes kept to the maps with a plan (oresund, inari; eco section,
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
              "forward": False,        # spikes beside enemy chains (the top teams' move)
              "forward_min": 2,        # enemy chain tiles a forward spike must touch
              "forward_per_builder": 3, "forward_gap": 10, "forward_nums": 2},  # builders numbered >= forward_nums go
    # v5b: v4a's economy-map changes, each by name; with v4_script_only they act only on a map whose plan matched
    # (oresund, inari: eco_script.py), elsewhere v3's economy path runs (experiments/2026-11-20-v5-diag)
    "eco": {"v4_script_only": True, "stale": True, "yield": True, "conv_first": True, "stand": True, "end_tb": True,
            "step_off": True, "generic_keep_ti": 20, "generic_start_slack": 0},
    # econ.audit (v7 diagnosis, Lorem lofoten): an enemy building on one of my core's entrance tiles, or an enemy
    # builder wearing down my entrance conveyor, is answered: the conveyor is healed (+4 HP per Ti, R-HEAL-01, against
    # 2 per enemy hit, R-ATK-02) and the building attacked until it is gone; my harvesters that no longer reach the core
    # are reported for rebuilding; with titanium sitting idle, more builders are kept
    "audit": {"on": False, "entrance_r": 2, "idle_ti": 300, "idle_left": 2},
    # c4.chain_repair (plan.md change 2): my harvesters that no longer reach the core are reopened, Voltium first; at most
    # once per gap rounds and three times an ore; the new chain keeps out of known enemy spike reach
    "repair": {"on": False, "gap": 60, "every": 10},
    # core.rush_defense (v7 diagnosis, Flotte dovre): an enemy sentinel or gunner within reach rounds of my core is
    # attacked by every home builder within pull tiles (2 damage per hit, R-ATK-02) and gets a spike of mine beside it
    # (12 every 4 rounds, R-SPK-01); builders next to the hurt core heal it on the way
    "rush": {"on": False, "reach": 6, "pull": 20, "spike": True},
    "lean": {"on": False, "arrive_min": 1, "place_guns_min": 2, "sym_fill": True, "fill_every": 10},
    "chain": {"cut_aware": False, "local_guard": False, "expo_cost": 3, "join_cost": 2, "min_w": 2, "pre_dist": 3,
              "guard_reach": 10, "guard_rounds": 30},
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
