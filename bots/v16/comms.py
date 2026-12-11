"""The 16-slot team store (docs/build-v16-2026-12-02.md 2.3). Writes show from the next round (R-STORE-03)."""
from const import (J_SIEGE, K_MINE, N_CLAIM, N_THREAT, S_CLAIM0, S_ECORE, S_SPAWN, S_STANCE, S_THREAT0, T_OWN)


def age(r, stamp):
    return (r - stamp) & 1023


class Board:
    """One unit's view of the store this round."""

    def __init__(self):
        self.words = [0] * 16
        self.writes = {}

    def read(self, ct):
        w = self.words
        for k in range(16):
            try:
                w[k] = ct.read_store(k)
            except Exception:
                w[k] = 0
        self.writes = {}

    def put(self, ct, k, v):
        v = int(v) & 0xFFFFFFFF
        try:
            ct.write_store(k, v)
            self.writes[k] = v
        except Exception:
            pass

    # stance
    def stance(self):
        v = self.words[S_STANCE]
        return v & 7, (v >> 3) & 1023, (v >> 13) & 1, (v >> 14) & 7, (v >> 17) & 7, (v >> 20) & 1

    def put_stance(self, ct, st, since, home, heal=0, pulse=0, contact=0, seal=None):
        """seal: (x, y) of the enemy building to clear first while our core is sealed (bits 21-31; maps are at most
        30 wide, docs/florent-docs.md 1384)."""
        sv = 0 if seal is None else (1 | ((seal[0] & 31) << 1) | ((seal[1] & 31) << 6))
        self.put(ct, S_STANCE, (st & 7) | ((since & 1023) << 3) | ((home & 1) << 13) | ((min(heal, 7) & 7) << 14)
                 | ((min(pulse, 7) & 7) << 17) | ((contact & 1) << 20) | (sv << 21))

    def seal(self):
        """(x, y) the core asks cleared while no inlet of ours can be reached, else None."""
        v = self.words[S_STANCE] >> 21
        return ((v >> 1) & 31, (v >> 6) & 31) if v & 1 else None

    # spawn counter
    def spawn(self):
        v = self.words[S_SPAWN]
        return v & 255, (v >> 8) & 1023

    def spawn_sentry(self):
        """(x, y) of the post when the last spawn was a sentry (bit 18, post in bits 19-28; core.spawn), else None."""
        v = self.words[S_SPAWN]
        return ((v >> 19) & 31, (v >> 24) & 31) if (v >> 18) & 1 else None

    def spawn_reinf(self):
        """((x, y) of the raid target, reason code 1-3) when the last spawn was a reinforcement raider (bits 29-30, the
        target in the post bits 19-28 with bit 18 clear; raid.py want_reinf / core_reinf), else None."""
        v = self.words[S_SPAWN]
        rc = (v >> 29) & 3
        if not rc or (v >> 18) & 1:
            return None
        return ((v >> 19) & 31, (v >> 24) & 31), rc

    def put_spawn(self, ct, n, r, post=None, reinf=None):
        """post: a sentry's post (bit 18). reinf: ((x, y), reason 1-3) of a reinforcement raider (bits 29-30)."""
        sv = 0 if post is None else (1 | ((post[0] & 31) << 1) | ((post[1] & 31) << 6))
        if post is None and reinf is not None:
            (x, y), rc = reinf
            sv = ((x & 31) << 1) | ((y & 31) << 6) | ((rc & 3) << 11)
        self.put(ct, S_SPAWN, (n & 255) | ((r & 1023) << 8) | (sv << 18))

    # enemy core
    def ecore(self):
        v = self.words[S_ECORE]
        if v & 1:
            return ((v >> 1) & 63, (v >> 7) & 63)
        return None

    def put_ecore(self, ct, c):
        """Bits 13-31 hold the hop request (hop.py); keep them."""
        keep = self.writes.get(S_ECORE, self.words[S_ECORE]) & 0xFFFFE000
        self.put(ct, S_ECORE, keep | 1 | ((c[0] & 63) << 1) | ((c[1] & 63) << 7))

    # threats
    def threats(self, r, max_age):
        out = []
        for k in range(N_THREAT):
            v = self.words[S_THREAT0 + k]
            kind = v & 7
            if not kind:
                continue
            a = age(r, (v >> 15) & 1023)
            if a > max_age:
                continue
            out.append((kind, (v >> 3) & 63, (v >> 9) & 63, a, (v >> 25) & 3))
        return out

    def put_threat(self, ct, r, kind, x, y, d=0):
        """Refresh the slot holding the same tile, else take the oldest slot."""
        best, best_age = None, -1
        for k in range(N_THREAT):
            v = self.writes.get(S_THREAT0 + k, self.words[S_THREAT0 + k])
            if (v & 7) and ((v >> 3) & 63) == x and ((v >> 9) & 63) == y:
                best = k
                break
            a = 9999 if not (v & 7) else age(r, (v >> 15) & 1023)
            if S_THREAT0 + k in self.writes:
                a = -1
            if a > best_age:
                best, best_age = k, a
        if best is None:
            return
        hi = self.writes.get(S_THREAT0 + best, self.words[S_THREAT0 + best]) & HI_MASK
        self.put(ct, S_THREAT0 + best, (kind & 7) | ((x & 63) << 3) | ((y & 63) << 9) | ((r & 1023) << 15)
                 | ((d & 3) << 25) | hi)

    def clear_threat(self, ct, x, y):
        for k in range(N_THREAT):
            v = self.words[S_THREAT0 + k]
            if (v & 7) and ((v >> 3) & 63) == x and ((v >> 9) & 63) == y:
                self.put(ct, S_THREAT0 + k, v & HI_MASK)

    # our mines: found by the enemy / went off (bits 27-29 / 30-31 of the first threat word; mine_watch)
    def mine_marks(self):
        v = self.writes.get(S_THREAT0, self.words[S_THREAT0])
        return (v >> 27) & 7, (v >> 30) & 3

    def add_mine_mark(self, ct, kill):
        v = self.writes.get(S_THREAT0, self.words[S_THREAT0])
        f, k = (v >> 27) & 7, (v >> 30) & 3
        if kill:
            k = min(3, k + 1)
        else:
            f = min(7, f + 1)
        self.put(ct, S_THREAT0, (v & ~HI_MASK & 0xFFFFFFFF) | (f << 27) | (k << 30))

    def mines_off(self):
        """No more mines: the enemy has found MINES_FOUND of ours and none went off (mine_watch)."""
        f, k = self.mine_marks()
        return k == 0 and f >= MINES_FOUND

    # claims
    def claims(self, r, max_age, skip=-1):
        out = []
        for k in range(N_CLAIM):
            if k == skip:
                continue
            v = self.words[S_CLAIM0 + k]
            if not (v & 1):
                continue
            if age(r, (v >> 13) & 1023) > max_age:
                continue
            out.append(((v >> 1) & 63, (v >> 7) & 63, (v >> 23) & 7))
        return out

    def claim_slots(self, r, max_age=2):
        """[(slot, job)] of the fresh claim words (the sector rank of the home builders)."""
        out = []
        for k in range(N_CLAIM):
            v = self.words[S_CLAIM0 + k]
            if (v & 1) and age(r, (v >> 13) & 1023) <= max_age:
                out.append((k, (v >> 23) & 7))
        return out

    def alive_claims(self, r):
        n = 0
        for k in range(N_CLAIM):
            v = self.words[S_CLAIM0 + k]
            if (v & 1) and age(r, (v >> 13) & 1023) <= 2:
                n += 1
        return n

    def idle_claims(self, r):
        n = 0
        for k in range(N_CLAIM):
            v = self.words[S_CLAIM0 + k]
            if (v & 1) and age(r, (v >> 13) & 1023) <= 2 and ((v >> 23) & 7) == 0:
                n += 1
        return n

    def put_claim(self, ct, slot, r, x, y, job, hint=0, siege=False):
        """Bit 26: siege work in SIEGE, a buildable siege tile held outside it (raid.py s_siege; core.py stance).
        Bits 27-31: ore hint cell (hint_grid), or in a siege word (siege_word) the enemy core's healers (siege_heal)."""
        self.put(ct, S_CLAIM0 + slot, 1 | ((x & 63) << 1) | ((y & 63) << 7) | ((r & 1023) << 13) | ((job & 7) << 23)
                 | ((1 if siege else 0) << 26) | ((hint & 31) << 27))

    def hints(self, r, max_age, skip=-1):
        """Ore-hint cell codes (hint_grid) carried by the fresh claim words of the other builders (not siege words:
        their bits 27-31 carry the enemy core's heal, siege_heal)."""
        out = []
        for k in range(N_CLAIM):
            if k == skip:
                continue
            v = self.words[S_CLAIM0 + k]
            if (v & 1) and (v >> 27) & 31 and age(r, (v >> 13) & 1023) <= max_age and not siege_word(v):
                out.append((v >> 27) & 31)
        return out

    def siege_heal(self, r, max_age=2):
        """The most enemy-core healers (builders' worth of HEAL_AMOUNT a round, econ.note_heal) any fresh siege claim
        word reports (bits 27-31 of a word with job J_SIEGE or the siege bit 26)."""
        n = 0
        for k in range(N_CLAIM):
            v = self.words[S_CLAIM0 + k]
            if (v & 1) and siege_word(v) and age(r, (v >> 13) & 1023) <= max_age:
                n = max(n, (v >> 27) & 31)
        return n

    def siege_flags(self, r, max_age=2):
        n = 0
        for k in range(N_CLAIM):
            v = self.words[S_CLAIM0 + k]
            if (v & 1) and (v >> 26) & 1 and age(r, (v >> 13) & 1023) <= max_age:
                n += 1
        return n


def siege_word(v):
    """A claim word of siege work: job J_SIEGE or the siege bit 26. Its bits 27-31 hold the heal count, not a hint."""
    return ((v >> 23) & 7) == J_SIEGE or (v >> 26) & 1


# ---------------------------------------------------------------- ore hints (claim word bits 27-31; bit 26 is the siege flag)
# A builder learns ore only from its own sight (get_tile_env raises outside vision), so a new builder starts with none.
# Each builder puts one cell holding an ore it knows and does not take into 5 free bits of its claim word; the
# others walk to such a cell when they know no ore to take (econ.chase_hint). 5 bits = 31 cells: square cells of side
# 6-7 cover 30x30 in 5x5 and aland's 32x32 in 5x5 (side 7), the side grows on a larger map; a builder at the centre of a
# side-7 cell sees all of it (vision r^2 20, the corner is at r^2 18). get_tile_env raises outside vision
# (probe 2026-12-04), so the store is the only way to share the map.
def hint_grid(W, H):
    cs = 5
    while ((W + cs - 1) // cs) * ((H + cs - 1) // cs) > 31:
        cs += 1
    return cs, (W + cs - 1) // cs


def hint_code(W, H, i):
    cs, nx = hint_grid(W, H)
    return 1 + ((i // W) // cs) * nx + (i % W) // cs


def hint_tiles(W, H, code):
    """Tiles of the cell with this code."""
    cs, nx = hint_grid(W, H)
    c = code - 1
    x0, y0 = (c % nx) * cs, (c // nx) * cs
    return [y * W + x for y in range(y0, min(H, y0 + cs)) for x in range(x0, min(W, x0 + cs))]


HI_MASK = 0xF8000000      # bits 27-31 of the threat words (kept by put_threat / clear_threat)
# A mine is hidden and kills the first enemy builder on it (MINE_DAMAGE 40 = its HP), but an enemy builder beside it
# finds it (can_fire on an empty-looking tile, bots/_probe/rules_probe.py; bots/v15/mines.py does so) and hits it out
# (MINE_MAX_HP 5): an opponent that probes never steps on one, and each mine still costs MINE_BASE_COST 6 Ti x scale
# and adds 1% to every price. Local v16 vs v75 (v1 maps, 120 games): our 1,546 mines killed 2 enemy builders; b238 A:
# 12 of 15 hit out within 2-3 rounds of being laid; server v130/v133 vs the top five: 531 home mines, 3 kills
# (defense.s_holes). Three finds with no kill: the enemy probes.
MINES_FOUND = 3


def mine_watch(st, ct, m, board):
    """One unit's look at our mines in its sight (core and builders alike). A mine of ours gone since last round: the
    enemy builder that was beside it is nowhere in sight now -> it went off (a kill); that builder still in sight ->
    hit out (found; an action and a move exclude each other in a round, so the hitter has not walked off).
    st: the unit's own dict (last round's mines in sight and enemy builders by tile)."""
    own = {i for i in m.vis if m.bk[i] == K_MINE and m.bt[i] == T_OWN}
    prev = st.get("mines", set())
    gone = prev - own
    if gone:
        vis = set(m.vis)
        ids = set(m.ebot.values())
        eprev = st.get("ebot", {})
        for t in gone:
            if t not in vis:
                continue
            near = [j for j in [t] + list(m.nb8(t)) if j in eprev]
            if not near:
                continue
            board.add_mine_mark(ct, any(eprev[j] not in ids for j in near))
    st["mines"], st["ebot"] = own, dict(m.ebot)
