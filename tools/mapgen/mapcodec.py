"""Encode / decode .map26 files (protobuf `battlecode.Map`, same wire layout the official map editor writes).

Fields: 1 width, 2 height, 3 rows (TileRow: repeated tile, one varint per tile), 4 cores (id, team, position),
5 symmetry (0 rot180, 1 mirror-x, 2 mirror-y), 7 game mode (1 = economy), 8 pit (axis 0 x / 1 y, at, width).
Tiles: 0 empty, 1 wall, 2 titanium ore, 4 voltium ore, 5 void.
Round trip checked by loop/tests/test_mapcodec.py against the hand-made maps in maps/dev/.
Python standard library only."""

EMPTY, WALL, TI, VOLT, VOID = 0, 1, 2, 4, 5
CHAR = {EMPTY: ".", WALL: "#", TI: "T", VOLT: "V", VOID: " "}
SYMS = ("rot", "mx", "my")     # symmetry codes 0, 1, 2


def _varint(n):
    out = bytearray()
    n &= (1 << 64) - 1
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def _read_varint(buf, i):
    n = shift = 0
    while True:
        b = buf[i]
        i += 1
        n |= (b & 0x7F) << shift
        if not b & 0x80:
            return n, i
        shift += 7


def _fields(buf):
    """Yield (field number, wire type, value) of a message; value is an int or bytes."""
    i = 0
    while i < len(buf):
        key, i = _read_varint(buf, i)
        f, wt = key >> 3, key & 7
        if wt == 0:
            v, i = _read_varint(buf, i)
        elif wt == 2:
            ln, i = _read_varint(buf, i)
            v, i = buf[i:i + ln], i + ln
        else:
            raise ValueError("unsupported wire type %d" % wt)
        yield f, wt, v


def _msg(*parts):
    return b"".join(parts)


def _vf(field, value):
    return _varint(field << 3) + _varint(value)


def _lf(field, payload):
    return _varint(field << 3 | 2) + _varint(len(payload)) + payload


def encode(m):
    """m: dict(width, height, rows (list of lists of tile codes), cores [(team, x, y)], symmetry (0..2),
    game_mode (0/1), pit None or dict(axis 'x'|'y', at, width)). Returns bytes."""
    out = [_vf(1, m["width"]), _vf(2, m["height"])]
    for row in m["rows"]:
        out.append(_lf(3, b"".join(_vf(1, t) for t in row)))
    for cid, (team, x, y) in enumerate(m["cores"], 1):
        pos = (_vf(1, x) if x else b"") + (_vf(2, y) if y else b"")
        out.append(_lf(4, _vf(1, cid) + _vf(2, team) + _lf(3, pos)))
    out.append(_vf(5, m.get("symmetry", 0)))
    if m.get("game_mode"):
        out.append(_vf(7, m["game_mode"]))
    if m.get("pit"):
        p = m["pit"]
        out.append(_lf(8, (_vf(1, 1) if p["axis"] == "y" else b"") + _vf(2, p["at"]) + _vf(3, p["width"])))
    return b"".join(out)


def decode(buf):
    m = {"width": 0, "height": 0, "rows": [], "cores": [], "symmetry": 0, "game_mode": 0, "pit": None}
    for f, wt, v in _fields(buf):
        if f == 1:
            m["width"] = v
        elif f == 2:
            m["height"] = v
        elif f == 3:
            row = []
            for ff, wt2, t in _fields(v):
                if ff == 1 and wt2 == 0:
                    row.append(t)
                elif ff == 1:                      # packed form (competition maps): a run of varints
                    j = 0
                    while j < len(t):
                        x, j = _read_varint(t, j)
                        row.append(x)
            m["rows"].append(row)
        elif f == 4:
            c = {1: 0, 2: 0, 3: b""}
            for ff, _, vv in _fields(v):
                c[ff] = vv
            pos = {1: 0, 2: 0}
            for ff, _, vv in _fields(c[3]):
                pos[ff] = vv
            m["cores"].append((c[2], pos[1], pos[2]))
        elif f == 5:
            m["symmetry"] = v
        elif f == 7:
            m["game_mode"] = v
        elif f == 8:
            p = {1: 0, 2: 0, 3: 0}
            for ff, _, vv in _fields(v):
                p[ff] = vv
            m["pit"] = {"axis": "y" if p[1] == 1 else "x", "at": p[2], "width": p[3]}
    return m


def read(path):
    with open(path, "rb") as f:
        return decode(f.read())


def write(path, m):
    with open(path, "wb") as f:
        f.write(encode(m))


def profile(m):
    """Size, symmetry, counts: the properties used to describe a map (the replay-free summary)."""
    flat = [t for r in m["rows"] for t in r]
    area = m["width"] * m["height"]
    return {"w": m["width"], "h": m["height"], "sym": SYMS[m["symmetry"]], "area": area,
            "walls": flat.count(WALL), "wall_frac": round(flat.count(WALL) / area, 3),
            "ti": flat.count(TI), "volt": flat.count(VOLT), "ore_frac": round((flat.count(TI) + flat.count(VOLT)) / area, 3),
            "pit": m["pit"], "economy": bool(m["game_mode"])}
