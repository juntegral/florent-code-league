"""Map symmetry from immovable pieces only (user ruling 2026-12-02 21:0x: "코어, 광석, 벽. 이 셋만 유일하게 대칭구조
판정근거야").

Candidates: rot (point), mx (mirror x), my (mirror y). Each is an involution, so a pair (t, S(t)) is checked once, when
the later of the two tiles is first seen. A candidate S is dropped when
  1 a seen tile t and its seen image S(t) differ and at least one of them is a wall or an ore (an empty tile against an
    empty one, or a pit on either side with no wall/ore, is no evidence: pits are left out by the ruling);
  2 S maps our core onto itself (the enemy core cannot stand on ours);
  3 the enemy core is known and S does not map our core onto it;
  4 the enemy core is not known but every tile of S's image of our core has been seen (a core in vision is always seen).
Nothing is assumed before one candidate is left: agreed_core() gives the enemy core only when every candidate left
puts it on the same tiles. Checked on 222 replays by experiments/2026-12-02-v16/symcheck.py (same functions)."""
# env codes as in const.py (kept here so offline tools import this file without fcode; mem.py asserts they match)
E_UNK, E_WALL, E_TI, E_VOLT = 0, 2, 3, 4

SYMS = ("rot", "mx", "my")
EVID = (E_WALL, E_TI, E_VOLT)


def image(W, H, i, s):
    x, y = i % W, i // W
    if s == "rot":
        return (H - 1 - y) * W + (W - 1 - x)
    if s == "mx":
        return y * W + (W - 1 - x)
    return (H - 1 - y) * W + x


def core_image(W, H, core, s):
    """Top-left of the 2x2 image of the core block whose top-left is core."""
    x, y = core
    if s == "rot":
        return (W - 2 - x, H - 2 - y)
    if s == "mx":
        return (W - 2 - x, y)
    return (x, H - 2 - y)


def check_tile(syms, env, W, H, i):
    """Candidates left after tile i (just seen) is compared with its images."""
    e = env[i]
    if e == E_UNK:
        return syms
    keep = []
    for s in syms:
        ej = env[image(W, H, i, s)]
        if ej != E_UNK and ej != e and (e in EVID or ej in EVID):
            continue
        keep.append(s)
    return keep


def check_core(syms, env, W, H, core, ecore):
    """Candidates left after the core rules 2-4. core: our core top-left (None before it is seen)."""
    if core is None:
        return syms
    keep = []
    for s in syms:
        c = core_image(W, H, core, s)
        if c == core:
            continue
        if ecore is not None:
            if c != ecore:
                continue
        else:
            cx, cy = c
            if all(env[(cy + b) * W + cx + a] != E_UNK for a in (0, 1) for b in (0, 1)):
                continue
        keep.append(s)
    return keep if keep else syms      # never empty: a contradiction keeps the old set (should not happen)


def agreed_core(syms, W, H, core, ecore):
    """The enemy core when it is known or every candidate left puts it on the same tiles; else None."""
    if ecore is not None:
        return ecore
    if core is None:
        return None
    imgs = {core_image(W, H, core, s) for s in syms}
    return next(iter(imgs)) if len(imgs) == 1 else None


def probe_tiles(syms, env, W, H, evid_tiles, core):
    """Unseen tiles whose sight would drop a candidate: images of seen wall/ore tiles under a candidate (when the
    candidates disagree on that image), and the unseen tiles of each candidate's image of our core."""
    out = set()
    if len(syms) < 2:
        return out
    for i in evid_tiles:
        imgs = {image(W, H, i, s) for s in syms}
        if len(imgs) < 2:
            continue
        for j in imgs:
            if env[j] == E_UNK:
                out.add(j)
    if core is not None:
        for s in syms:
            cx, cy = core_image(W, H, core, s)
            for a in (0, 1):
                for b in (0, 1):
                    j = (cy + b) * W + cx + a
                    if env[j] == E_UNK:
                        out.add(j)
    return out
