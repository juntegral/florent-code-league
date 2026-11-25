"""world_econ: titanium facts and the query functions several decisions ask (docs/architecture-v15.md 3.3, 12 F2).
It holds need_ti, the rule count the salvo's questions use; spend_ok (step 3) is a question of the salvo's titanium and
moved to dec_strike (step 3c). The rest of the table's world_econ (loads, delivered, econ_ahead) moves with the modules
that own it."""


def need_ti(ct, guns):
    """Titanium for the first min(guns, 4) sentinels at the current scale (+20% each, doc "Cost scaling"),
    with 10% to spare. get_scale_percent() is a percentage (R-SCALE-02). Also read by builders (spike.forward)."""
    try:
        s = float(ct.get_scale_percent())
        if s > 10:
            s = s / 100.0
    except Exception:
        s = 2.0
    n = min(guns, 4)
    return 1.1 * sum(int(30 * (s + 0.2 * k)) for k in range(n))
