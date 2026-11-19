"""Layout of the 16 shared store slots (see docs/design-v0.md, da-3). Every value is cut to u32."""

M32 = 0xFFFFFFFF
S_HEAD = 0
S_ENEMY = 1
S_BOARD = 2          # slots 2..11, two 16-bit entries each
N_BOARD = 20
S_REP = (12, 13)     # builder reports (even number -> 12, odd number -> 13)
S_NEWID = 14
S_NEWNUM = 15

# board entry state
ST_NONE = 0
ST_OPEN = 1
ST_CLAIMED = 2
ST_CLOSED = 3

# report types
R_TI = 1
R_VOLT = 2
R_DONE = 3
R_BLOCKED = 4
R_ENEMY_CORE = 5
R_THREAT = 6
R_SYM = 7


# Coordinates use 6 bits (0..63): maps are not limited to 32 tiles per side (the pool has 44 x 24).
# Every packed value is below 2**32.
XB = 6
XM = 63

# A board entry is 16 bits (two per slot) when a tile index fits 11 bits, else a full 32-bit slot (x, y, kind, state, asg).
IDX_BITS = 11


def board_per_slot(W, H):
    return 2 if W * H <= (1 << IDX_BITS) else 1


def board_capacity(W, H):
    return (N_BOARD // 2) * board_per_slot(W, H)


def pack_head(cx, cy, valid, sym, n, threat, phase):
    return (cx | (cy << 6) | (valid << 12) | (sym << 13) | (min(n, 63) << 15) | (threat << 21) | (phase << 22)) & M32


def unpack_head(v):
    return (v & 63, (v >> 6) & 63, (v >> 12) & 1, (v >> 13) & 3, (v >> 15) & 63, (v >> 21) & 1, (v >> 22) & 7)


def pack_enemy(ex, ey, known, tx, ty, tvalid):
    return (ex | (ey << 6) | (known << 12) | (tx << 13) | (ty << 19) | (tvalid << 25)) & M32


def unpack_enemy(v):
    return (v & 63, (v >> 6) & 63, (v >> 12) & 1, (v >> 13) & 63, (v >> 19) & 63, (v >> 25) & 1)


def pack_entry(x, y, kind, state, asg, W, H):
    if board_per_slot(W, H) == 2:
        # compact: the kind bit is dropped (v1 only posts titanium: econ.voltium == "ignore")
        return (y * W + x) | (state << 11) | (asg << 13)
    return x | (y << 6) | (kind << 12) | (state << 13) | (asg << 15)


def unpack_entry(e, W, H):
    if board_per_slot(W, H) == 2:
        i = e & 2047
        return (i % W, i // W, 0, (e >> 11) & 3, (e >> 13) & 7)
    return (e & 63, (e >> 6) & 63, (e >> 12) & 1, (e >> 13) & 3, (e >> 15) & 7)


def pack_report(x, y, typ, sender, stamp):
    return (x | (y << 6) | (typ << 12) | ((sender & 63) << 15) | ((stamp & 1023) << 21) | (1 << 31)) & M32


def unpack_report(v):
    return (v & 63, (v >> 6) & 63, (v >> 12) & 7, (v >> 15) & 63, (v >> 21) & 1023, (v >> 31) & 1)
