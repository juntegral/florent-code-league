"""Known economy maps (docs/strategy-v2.md da-7 step 1): when the board matches a stored plan exactly (size, pit, my core),
the plan's chains are used instead of searching for them. The plans are for seat A; seat B gets them through the map's
symmetry (0 rotation, 1 mirror left-right, 2 mirror up-down)."""
from eco_script_data import PLANS

ROT_DIR = {0: (2, 3, 0, 1), 1: (0, 3, 2, 1), 2: (2, 1, 0, 3)}   # direction index after the symmetry (N E S W)


def _tf(sym, W, H, x, y):
    if sym == 0:
        return W - 1 - x, H - 1 - y
    if sym == 1:
        return W - 1 - x, y
    return x, H - 1 - y


def _core_tf(sym, W, H, cx, cy):
    if sym == 0:
        return W - 2 - cx, H - 2 - cy
    if sym == 1:
        return W - 2 - cx, cy
    return cx, H - 2 - cy


def _ent_tf(sym, k):
    """Entrance numbers (comms.entrance_tiles order: N0 N1 E0 E1 S0 S1 W0 W1) after the symmetry."""
    tiles = [(0, -1), (1, -1), (2, 0), (2, 1), (0, 2), (1, 2), (-1, 0), (-1, 1)]
    x, y = tiles[k]
    if sym == 0:
        x, y = 1 - x, 1 - y
    elif sym == 1:
        x = 1 - x
    else:
        y = 1 - y
    return tiles.index((x, y))


def match(W, H, core, pit):
    """The plan for this board in my coordinates, or None. pit: ct.get_pit() value."""
    for p in PLANS:
        if p["W"] != W or p["H"] != H:
            continue
        if pit is None or p["pit"] is None or (pit[1], pit[2]) != tuple(p["pit"]):
            continue
        cx, cy = p["core"]
        if tuple(core) == (cx, cy):
            return _build(p, None, W, H)
        sym = p["sym"]
        if tuple(core) == _core_tf(sym, W, H, cx, cy):
            return _build(p, sym, W, H)
    return None


def _build(p, sym, W, H):
    chains = {}
    order = []
    for (ox, oy), cv, k, fresh in p["plan"]:
        if sym is None:
            o = (ox, oy)
            c = [(x, y, d) for x, y, d in cv]
            kk = k
        else:
            o = _tf(sym, W, H, ox, oy)
            c = [_tf(sym, W, H, x, y) + (ROT_DIR[sym][d],) for x, y, d in cv]
            kk = _ent_tf(sym, k)
        chains[o] = {"conv": c, "entr": kk, "fresh": fresh}
        order.append(o)
    extras = []
    for ox, oy in p["extras"]:
        extras.append((ox, oy) if sym is None else _tf(sym, W, H, ox, oy))
    return {"name": p["name"], "chains": chains, "order": order, "extras": extras, "owners": p.get("owners")}
