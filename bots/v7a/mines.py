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
