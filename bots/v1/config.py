"""Settings of the v1 baseline bot. A candidate is one entry file that calls merged({...})."""

DEFAULT = {
    "bots": {"n": 5, "by_area": None,  # by_area example: [[200, 4], [450, 5], [901, 6]] (area <= first value -> second value)
             "spawn_gap": 2, "reserve_ti": 20},
    "econ": {"build_order": "out",  # "out" | "claim_first" | "claim_if_contested"
             "claim_enemy_side": True,
             "max_chain": 40,
             "far_ore": "claim_only",  # "skip" | "claim_only"
             "assign_timeout": 150,
             "voltium": "ignore"},  # only "ignore" is implemented in v1
    "explore": {"grid": 4},
    "defense": {"threat_r2": 18, "respond_dist": 8, "heal_core": True,
                "spike_on_threat": False, "mines_ring": False},  # last two: placeholders
    "late": {"mode": "guard"},  # only "guard" is implemented in v1
    "strike": {"mode": "none"},  # only "none" is implemented in v1
    "cpu": {"soft_us": 5000},
    "rng": {"ties": True},
    "debug": {"report": False, "indicators": False, "log": False},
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
