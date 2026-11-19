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


def pack_head(cx, cy, valid, sym, n, threat, phase):
    return (cx | (cy << 5) | (valid << 10) | (sym << 11) | (min(n, 63) << 13) | (threat << 19) | (phase << 20)) & M32


def unpack_head(v):
    return (v & 31, (v >> 5) & 31, (v >> 10) & 1, (v >> 11) & 3, (v >> 13) & 63, (v >> 19) & 1, (v >> 20) & 7)


def pack_enemy(ex, ey, known, tx, ty, tvalid):
    return (ex | (ey << 5) | (known << 10) | (tx << 11) | (ty << 16) | (tvalid << 21)) & M32


def unpack_enemy(v):
    return (v & 31, (v >> 5) & 31, (v >> 10) & 1, (v >> 11) & 31, (v >> 16) & 31, (v >> 21) & 1)


def pack_entry(x, y, kind, state, asg):
    return x | (y << 5) | (kind << 10) | (state << 11) | (asg << 13)


def unpack_entry(e):
    return (e & 31, (e >> 5) & 31, (e >> 10) & 1, (e >> 11) & 3, (e >> 13) & 7)


def pack_report(x, y, typ, sender, stamp):
    return (x | (y << 5) | (typ << 10) | ((sender & 63) << 13) | ((stamp & 1023) << 19) | (1 << 31)) & M32


def unpack_report(v):
    return (v & 31, (v >> 5) & 31, (v >> 10) & 7, (v >> 13) & 63, (v >> 19) & 1023, (v >> 31) & 1)
