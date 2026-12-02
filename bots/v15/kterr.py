"""nav.known_terrain (v139, docs/build-v139-nav-fixes-2026-12-02.md): the static walls and pit of the rotation map, known
before a unit has seen them.

Before v139 a tile my unit had not seen was open ground to every search (nav._walk "unknown tiles count as passable",
spikes.spot_ok, Builder.standable, foetrack._dist, chain_bfs, throwraid.passable). The 15 rotation maps are fixed and
their boards are in enddump_data.BOARD (generated from maps/*.map26 with the pit put in, so the board is the engine's).
mapid identifies the map from (width, height, our core's top-left). With the switch on, a builder's MapMem starts with
every wall and void tile of that board already in env (2 / 5); empty and ore tiles stay unknown (0), so ore discovery,
the symmetry vote and everything that counts unknown tiles work as before.

  board(ct)              (map name, board string) of this unit's map, or None (unknown map, size mismatch)
  preload(mem, ct)       writes the walls / voids into mem.env and marks them in mem.kt (1 = preset, not yet seen);
                         MapMem.sense clears the mark when the tile is first seen and, on a tile that is not what the
                         board says, takes every unseen preset back out (mem.kt_bad, `DL nav.known_terrain bad`)
  wall_xy(kb, W, x, y)   True when the board kb (the string) has a wall or void on (x, y) (throwraid: no MapMem)

Nothing here runs with the switch off."""
_B = [None, None]       # (key, (name, board)) of board()'s last answer


def board(ct):
    try:
        from mapid import core_key, name_of
        key, _ = core_key(ct)
        if key is None:
            return None
        if _B[0] == key:
            return _B[1]
        nm = name_of(ct, key)
        out = None
        if nm is not None:
            from enddump_data import BOARD
            b = BOARD.get(nm)
            if b is not None and b[0] == ct.get_map_width() and b[1] == ct.get_map_height() and len(b[2]) == b[0] * b[1]:
                out = (nm, b[2])
        _B[0], _B[1] = key, out
        return out
    except Exception:
        return None


def preload(mem, ct):
    """The board's walls (env 2) and voids (env 5) into mem.env on tiles still unknown. Returns (name, count) or None."""
    got = board(ct)
    if got is None:
        return None
    nm, s = got
    env = mem.env
    kt = bytearray(mem.N)
    n = 0
    for i in range(mem.N):
        c = s[i]
        if (c == "1" or c == "5") and env[i] == 0:
            env[i] = 2 if c == "1" else 5
            kt[i] = 1
            n += 1
    mem.kt = kt
    return nm, n


def wall_xy(kb, W, x, y):
    c = kb[y * W + x]
    return c == "1" or c == "5"
