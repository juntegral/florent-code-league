"""world_econ: titanium facts and the query functions several decisions ask (docs/architecture-v15.md 3.3, 12 F2).
Step 3 holds only what the line answer and the turret answer share; the rest of the table's world_econ (loads,
delivered, econ_ahead, funded, gate_ti, pay_ok) moves with the modules that own it."""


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


def spend_ok(b, ct, cost):
    """A spike or a pre-emption conveyor is paid only if the salvo's titanium stays covered once the stock has reached
    the departure gate (the rule of spikes.forward: need_ti). v14 linedef._pay_ok; asked by dec_line (duel spike, ring
    conveyor) and defend.defend_v (turret.verify)."""
    ti = ct.get_global_resources()
    if ti < cost:
        return False
    stock = ct.get_global_ammo() // 2 + ct.get_global_voltium()
    if stock >= b.cfg["strike"]["depart_volt"]:
        return ti - cost >= need_ti(ct, b.cfg["strike"]["guns"])
    return True
