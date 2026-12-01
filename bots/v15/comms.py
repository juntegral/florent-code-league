"""Layout of the 16 shared store slots (docs/strategy-v2.md, da-2). Coordinates are 6 bits (0..63).
Every value is cut to u32. One slot has one writer (the core, or builders in turn)."""

M32 = 0xFFFFFFFF
S_HEAD = 0
S_ENEMY = 1
S_NEWID = 2
S_NEWNUM = 3
S_BOARD = 4          # slots 4..10
N_BOARD_SLOTS = 7
S_SQUAD = 11         # stage B: squad mask, fire permission, sentinel counts (core); was "ammo plan" in da-2
S_REP = (12, 13)     # builder reports (even number -> 12, odd number -> 13)
S_LOADS = 14         # entrance loads (8 x 4 bits); the squad state lives in S_SQUAD (slot 11), not here
S_CTRL = 15          # pulse / cull control (core)

# modes
MODE_WAR = 0
MODE_ECO = 1

# board entry state
ST_NONE = 0
ST_OPEN = 1
ST_CLAIMED = 2
ST_CLOSED = 3
ASG_NONE = 7

# report types (4 bits)
R_HB = 0          # heartbeat, busy
R_TI = 1
R_VOLT = 2
R_DONE = 3
R_BLOCKED = 4
R_ENEMY_CORE = 5
R_THREAT = 6      # enemy builder next to my core
R_SYM = 7
R_ETURRET = 8     # enemy sentinel or gunner seen
R_ESPIKE = 9      # enemy spike seen
R_JOIN = 10       # the chain planned for ore (x, y) feeds an entrance; the stamp's low 3 bits carry the entrance number
R_JOINF = 11      # the same, on a new entrance line
R_MINE = 12       # enemy mine found
R_IDLE = 13       # heartbeat, idle
R_REOPEN = 14     # an enemy building on ore (x, y) was removed: the ore is free again
R_SQUAD = 15      # squad event: x = 1 arrived at the rally, 2 built a sentinel (y = sentinels it built so far)

# strike phases (head field "phase")
PH_PREP = 0
PH_GO = 1
PH_PLACE = 2
PH_FIRE = 3

XB = 6
XM = 63
IDX_BITS = 11


def board_per_slot(W, H):
    return 2 if W * H <= (1 << IDX_BITS) else 1


def board_capacity(W, H):
    return N_BOARD_SLOTS * board_per_slot(W, H)


def pack_head(cx, cy, sym, mode, alarm, phase, nslots, hurt=0, valid=1, script=0):
    return (cx | (cy << 6) | (sym << 12) | (mode << 14) | (alarm << 17) | (phase << 18) | (min(nslots, 7) << 21)
            | (valid << 24) | (hurt << 25) | (script << 26)) & M32


def unpack_head(v):
    """(cx, cy, valid, sym, nslots, alarm, phase, mode, hurt, script)"""
    return (v & 63, (v >> 6) & 63, (v >> 24) & 1, (v >> 12) & 3, (v >> 21) & 7, (v >> 17) & 1, (v >> 18) & 7,
            (v >> 14) & 7, (v >> 25) & 1, (v >> 26) & 1)


def pack_enemy(ex, ey, known, tx, ty, tvalid, kind=0):
    return (ex | (ey << 6) | (known << 12) | (tx << 13) | (ty << 19) | (kind << 25) | (tvalid << 28)) & M32


def unpack_enemy(v):
    return (v & 63, (v >> 6) & 63, (v >> 12) & 1, (v >> 13) & 63, (v >> 19) & 63, (v >> 28) & 1, (v >> 25) & 7)


def pack_entry(x, y, kind, state, asg, W, H):
    if board_per_slot(W, H) == 2:
        return (y * W + x) | (state << 11) | (asg << 13)
    return x | (y << 6) | (kind << 12) | (state << 13) | (asg << 15)


def unpack_entry(e, W, H):
    if board_per_slot(W, H) == 2:
        i = e & 2047
        return (i % W, i // W, 0, (e >> 11) & 3, (e >> 13) & 7)
    return (e & 63, (e >> 6) & 63, (e >> 12) & 1, (e >> 13) & 3, (e >> 15) & 7)


def pack_report(x, y, typ, sender, stamp):
    return (x | (y << 6) | ((typ & 15) << 12) | ((sender & 63) << 16) | ((stamp & 511) << 22) | (1 << 31)) & M32


def unpack_report(v):
    return (v & 63, (v >> 6) & 63, (v >> 12) & 15, (v >> 16) & 63, (v >> 22) & 511, (v >> 31) & 1)


def pack_ctrl(pulse_on, pulsers, cull, late, tiebreak):
    """pulsers: list of up to 3 worker numbers that pulse; cull: set of numbers told to self-destruct."""
    v = (pulse_on & 1) | (min(len(pulsers), 3) << 1)
    for k, n in enumerate(pulsers[:3]):
        v |= (n & 7) << (3 + 3 * k)
    for n in cull:
        v |= 1 << (18 + (n & 7))
    v |= (late & 1) << 16
    v |= (tiebreak & 1) << 17
    return v & M32


def unpack_ctrl(v):
    k = (v >> 1) & 3
    pulsers = [(v >> (3 + 3 * i)) & 7 for i in range(k)]
    cull = set(n for n in range(8) if (v >> (18 + n)) & 1)
    return {"pulse_on": v & 1, "pulsers": pulsers, "cull": cull, "late": (v >> 16) & 1, "tiebreak": (v >> 17) & 1}


LOAD_RESERVED = 15


def entrance_tiles(cx, cy):
    """The 8 tiles beside the 2x2 core at (cx, cy), in a fixed order (index = entrance number)."""
    return [(cx, cy - 1), (cx + 1, cy - 1), (cx + 2, cy), (cx + 2, cy + 1),
            (cx, cy + 2), (cx + 1, cy + 2), (cx - 1, cy), (cx - 1, cy + 1)]


def pack_loads(vals):
    v = 0
    for k, x in enumerate(vals[:8]):
        v |= (min(15, max(0, int(x))) & 15) << (4 * k)
    return v & M32


def unpack_loads(v):
    return [(v >> (4 * k)) & 15 for k in range(8)]


def pack_squad(mask, fire, guns, built, arrived):
    return ((mask & 127) | ((fire & 1) << 7) | ((guns & 15) << 8) | ((min(built, 15) & 15) << 12)
            | ((min(arrived, 7) & 7) << 16)) & M32


def unpack_squad(v):
    return {"mask": v & 127, "fire": (v >> 7) & 1, "guns": (v >> 8) & 15, "built": (v >> 12) & 15,
            "arrived": (v >> 16) & 7}


# ---- v10 home-cut answer (homestate.py, linedef.py). Free bits only: the head word uses bits 0-26 (pack_head), the
# squad word bits 0-18 (pack_squad). With home.sense off nothing is written there (= v4d).
HC_INTACT = 0
HC_PRESSED = 1
HC_CUT = 2
R_THREAT_HIT = 1      # R_THREAT stamp low bits: 1 = a line tile of mine is being hit and I answer it, 0 = released
R_THREAT_REFUSE = 2   # ... 2 = I cannot answer the alert the core named me for (the core names another builder)


def pack_home_head(cls, responder):
    return (((cls & 3) << 27) | ((responder & 7) << 29)) & M32


def unpack_home_head(v):
    """(cls, responder number) from the head word; responder 7 (ASG_NONE) = no alert this round."""
    return (v >> 27) & 3, (v >> 29) & 7


def pack_home_alert(x, y):
    return ((x & 63) << 19 | (y & 63) << 25 | (1 << 31)) & M32


def unpack_home_alert(v):
    """(x, y, valid) of the alert tile carried in the squad word."""
    return (v >> 19) & 63, (v >> 25) & 63, (v >> 31) & 1


# ---- v13 (docs/selection-argument-5.md 5.1-5.2 as amended in 13.2 O2). Status bits are the low 3 bits of a report's
# stamp (builder.send_report). The chain.avoid statuses (AV_EXPO_MAX, AV_LINK, AV_GONE) and its exemption bits 8-20 of the
# S_NEWNUM slot were removed with the switch (docs/cleanup-r1-2026-11-26.md); those bits are free.
R_THREAT_DUEL3 = 4    # R_THREAT status 4 (line.duel3, O2): an enemy spike at (x, y) out of the core's vision touches a
                      # line of mine that was delivering; the core names a duel on it once per game (HomeState)
                      # (4, not 3: the core reads status & 1 as "hit")
R_THREAT_HOLD = 6     # R_THREAT status 6 (line.hold, hypotheses 2026-11-25 C1): I heal and hold my harvester at (x, y)
R_THREAT_UNHOLD = 7   # ... 7: I let it go. Both are taken by HomeState.remote_report before its status & 1 read


# ---- v13 raid.dry (docs/selection-argument-6.md 5.4 as amended in 13.2 O1: not the head word, whose bits 27-31 carry
# the home state). The raid state is a new word in the free bits 21-25 of the S_NEWNUM slot (bits 0-5 the new worker
# number): bit 21 raid on, bits 22-24 the raider's number, bit 25 a duel target is
# known at home (the raid's titanium order, 13.2 O3). Replay readers (losstag.detect_layout, rr.phases) read slot 0 only.
def pack_raid(on, num, duel):
    return (((on & 1) << 21) | ((num & 7) << 22) | ((duel & 1) << 25)) & M32


def unpack_raid(v):
    return (v >> 21) & 1, (v >> 22) & 7, (v >> 25) & 1


# ---- v14 (docs/selection-argument-7.md 5.3, 13.2 O3, O11). Free bits only; with every v14 switch off nothing is written
# there (= v13 SHIP3).
# claim.contest: the board position (0..13, the order write_all packs and read_comms unpacks) of the one contested ore,
# in bits 27-30 of the S_CTRL word (bits 0-25 pack_ctrl, 26 the schedule flag), bit 31 valid. The builder that takes that
# entry makes it a harvester-only task.
def pack_contest(k, valid):
    return (((k & 15) << 27) | ((valid & 1) << 31)) & M32


def unpack_contest(v):
    return (v >> 27) & 15, (v >> 31) & 1


# posture.split: the map class the core fixed at round 0, in bits 29-30 of the S_ENEMY word (bits 0-28 pack_enemy):
# bit 29 decided, bit 30 near.
def pack_posture(decided, near):
    return (((decided & 1) << 29) | ((near & 1) << 30)) & M32


def unpack_posture(v):
    return (v >> 29) & 1, (v >> 30) & 1


# gate.ahead: a heartbeat (R_HB, R_IDLE) stamp carries the round's low 6 bits (so consecutive heartbeats still differ:
# the core skips a report equal to the last one in its slot) and, in bits 6-8, the enemy harvesters the sender knows
# (capped at 7). Without gate.ahead the stamp is the round, as in v13.
def pack_hb_stamp(r, eharv):
    return (r & 63) | ((min(eharv, 7) & 7) << 6)


def unpack_hb_eharv(stamp):
    return (stamp >> 6) & 7


# strike.depart = fold alone (build fix 2026-11-25 b1e3fix, docs/build-b1e3fix-2026-11-25.md 2): the heartbeat carries its
# extras in the free high bits of the report's sender field (worker numbers are 0..6, 3 bits; pack_report keeps 6): bit 5
# HB_EXT "the stamp's bits 6-8 hold the enemy titanium harvesters this builder knows (>= 1)", bit 4 HB_PEND "a harvester
# of mine on titanium stands in my task and its R_DONE is not out yet". With no enemy titanium harvester known the
# heartbeat is the base one (stamp = the round), so the store is the base store until a builder knows one.
HB_EXT = 32
HB_PEND = 16
# raid.off (argument 12 14.1): sender bit 3 of a busy heartbeat (R_HB) = "my last turn was explore, guard or sweep" (a raider
# candidate). Only a builder with raid.off on sets it (worker numbers are 0..6, so bits 0-2 are the number); the core with
# raid.off on reads and clears it (core_unit.process_reports). Off: never written, the store is the base store.
HB_ROAM = 8


# chain.ring (build fix 2026-11-25 b1e3fix): the team's first titanium plan of the game, named once by the core in the free
# bits 26-29 of the S_NEWNUM slot (bits 0-5 the new worker number, 21-25 the raid state):
# bit 26 valid, bits 27-29 the worker number the core gave the first titanium ore to. Only that builder may ring, and
# only on that first task (dec_claim.ring_task_init).
def pack_ring_owner(num, valid):
    return (((valid & 1) << 26) | ((num & 7) << 27)) & M32


def unpack_ring_owner(v):
    return (v >> 27) & 7, (v >> 26) & 1


# package 4 (docs/selection-argument-13.md 12.10 3): the kind of the home alert carried this round, in the free bits 8-11 of
# the S_NEWNUM slot (bits 0-5 the new worker number, 6-7 written 0 at a spawn, 21-25 the raid word, 26-29 chain.ring's
# owner): bit 8 = the carried alert is a K1 cover tile (ring.cover), bit 9 = a K2 relink tile (line.relink), bits 10-11 the
# relink direction (0 N, 1 E, 2 S, 3 W). The alert tile and its named worker stay where they were (S_SQUAD bits 19-31, S_HEAD
# bits 27-31); these bits only say what the tile is for. The core writes them from its first K alert on
# (HomeState.k_ever); before that the slot is the base's.
KA_NONE = 0
KA_COVER = 1
KA_RELINK = 2


def pack_kalert(kind, d):
    """kind KA_NONE / KA_COVER / KA_RELINK, d the relink direction 0..3 (N, E, S, W)."""
    if kind == KA_COVER:
        return 1 << 8
    if kind == KA_RELINK:
        return ((1 << 9) | ((d & 3) << 10)) & M32
    return 0


def unpack_kalert(v):
    """(kind, direction) from the S_NEWNUM word."""
    if (v >> 8) & 1:
        return KA_COVER, 0
    if (v >> 9) & 1:
        return KA_RELINK, (v >> 10) & 3
    return KA_NONE, 0


# econ.lambda (v48, world_econ.LamState): bits 12-14 of the S_CTRL word (free: pack_ctrl uses 0-11 and 16-25, 26 the
# schedule flag, 27-31 claim.contest) carry the published level of lambda (world_econ.LEVELS), bit 15 the threat that
# keeps the full reserve R*. Off: 0, the base's word.
def pack_lam(lvl, threat):
    return ((lvl & 7) << 12) | ((threat & 1) << 15)


def unpack_lam(v):
    return (v >> 12) & 7, (v >> 15) & 1


# tl.plan (v69): the anti-turretless plan is on (core_unit.tl_step), bit 31 of the S_ENEMY word (bits 0-28 pack_enemy,
# 29-30 posture.split). Off: 0, the base's word.
TL_STAMP = 511     # the stamp of the raider's R_ENEMY_CORE report "the enemy core seen, no enemy sentinel / gunner known"


def pack_tl(on):
    return (1 << 31) if on else 0


def unpack_tl(v):
    return (v >> 31) & 1
