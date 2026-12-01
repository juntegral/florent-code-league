"""Enemy mines (docs/strategy-v2.md section 3, da-3): a hidden enemy mine leaves its tile `is_tile_empty`, but a builder's
`can_fire` on it is True and `can_build_barrier` is False (local engine, bots/_probe/rules_probe.py). Three builder attacks
(2 damage each, mine HP 5) remove it."""


def probe(ct, mem, P, i):
    """True: enemy mine on the adjacent tile P (index i). False: none. None: cannot tell this turn."""
    e = mem.env[i]
    if e == 2 or e == 5:
        return False
    if not ct.is_tile_empty(P):
        return False
    if not ct.can_act():
        return None
    ti = ct.get_global_resources()
    if ti >= 2:
        return bool(ct.can_fire(P))
    if ti >= ct.get_barrier_cost():
        return not ct.can_build_barrier(P)
    return None


def hit(ct, P):
    """Attack the mine on P once. True when the attack was made."""
    if ct.can_fire(P):
        ct.fire(P)
        return True
    return False


# mines.raid (v95, docs/build-v95-clankers-mines-2026-12-01.md): the walks without map memory (race_sched RaceBuilder /
# Keeper, race_tree, throwraid Raider) check the next tile before a step. Set per unit (botcore, at the unit's creation).
_RAID = {"on": False, "cfg": None}


def configure(cfg):
    _RAID["on"] = bool(cfg["mines"]["raid"])
    _RAID["cfg"] = cfg


def step_guard(ct, d):
    """True when the step in direction d may be taken. With mines.raid on, an empty next tile the builder can fire at
    holds a hidden enemy mine (as probe): it is attacked instead (hit) and the step is not taken. When the check cannot be
    made this turn (no action, Ti < 2) the step is taken as before the switch. Never raises."""
    if not _RAID["on"]:
        return True
    try:
        P = ct.get_position().add(d)
        if not ct.is_tile_empty(P) or not ct.can_act() or ct.get_global_resources() < 2 or not ct.can_fire(P):
            return True
        did = hit(ct, P)
        from run_dlog import dl
        dl(_RAID["cfg"], ct, "mines.raid", "hit", "at=%d,%d fired=%d" % (P.x, P.y, int(did)), (P.x, P.y))
        return False
    except Exception:
        return True
