"""Race schedules (v61, race.sched; docs/build-v61-race-2026-11-29.md): on a race map with an observed build order for
our seat (race_sched_data.SCHEDS[map][our core position]), the core spawns and each builder moves, builds, destroys and
self-destructs as the best team did, round by round. An action that cannot be made waits (the order may run late, never
early); after STUCK rounds it is skipped. A race unit that sees an enemy unit (builder ENEMY_R2, core r^2 36) tells the
team (S_CTRL = DROP) and every race unit then plays on as a normal unit (fallback); with race.sched_fallback "end" so does the whole
team once the last order is done (the core sets DROP; a builder whose order is done waits for it or its death round). Marks (debug.mark): "race <map> core|b<k> r<round>" on the first turn, "race-drop ..." on a fallback.
v62 (docs/build-v62-race-opt-2026-11-29.md): ("q", r0, r1, x, y, keep) is a budgeted pulse: rebuild the harvester on
(x, y) every round r0..r1 while the stock stays at or above `keep` after paying.
With race.adopt (v63, docs/build-v63-adopt-2026-11-29.md) the fallback adopts what the order made: the core takes the race
builders as its workers (number = spawn index k, the ids it spawned), the builders take that number and report the ores of
the harvesters they built (CoreUnit.adopt, Builder.adopt), and the chain plan ends a new line on the open tip of my own
conveyor chain beside the ore (dec_claim.plan). Mark: "race-adopt ..."."""
from fcode import Direction, EntityType, Environment, Position

import comms
import mines
from mapid_data import NAMES
from race_sched_data import SCHEDS as _SCHEDS
from race_sched_v66 import SCHEDS_V66
from race_sched_v70 import SCHEDS_V70
from race_open_data import OPENS
from race_sched_v74 import SCHEDS_V74
from race_sched_v78 import SCHEDS_V78
from race_sched_v80 import SCHEDS_V80
from race_sched_v82 import SCHEDS_V82
from race_sched_v83 import SCHEDS_V83
from race_sched_v84 import SCHEDS_V84
from race_sched_v90 import SCHEDS_V90
from race_sched_v92 import SCHEDS_V92
from race_sched_v93 import SCHEDS_V93
from race_sched_v100t import SCHEDS_V100T
from race_sched_v100u import SCHEDS_V100U
from race_sched_v113 import SCHEDS_V113
from race_sched_v115 import SCHEDS_V115

# v66 (docs/build-v66-gotland-dovre-2026-11-30.md): Merch Trader's dovre order to r140 (both seats) joins the race maps'
# orders; a map in both SCHEDS and OPENS plays the SCHEDS order (dovre's v62 opening is no longer reached).
# v70 (docs/build-v70-tf-seatb-2026-11-30.md): the hand order for tjorn seat B (seat A has no entry: normal play).
# v78 (docs/build-v78-cells-2026-11-30.md): TF's senja orders (seat orders of a contested map, played with hold + adopt).
SCHEDS = dict(_SCHEDS, **SCHEDS_V66, **SCHEDS_V70, **SCHEDS_V78)
# v80 (docs/build-v80-tjorn-2026-11-30.md): tjorn seat A plays Clankers' seat-A opening (seat B: the v70 order).
SCHEDS.update(SCHEDS_V80)
# v82 (docs/build-v82-sognefjord-2026-12-01.md): sognefjord, both seats, Fable Maximus' economy builders.
SCHEDS.update(SCHEDS_V82)
# v83 (docs/build-v83-tf-races-2026-12-01.md): TF's 11-30 race orders on varanger / inari / oresund (+10 Ti).
SCHEDS.update(SCHEDS_V83)
# v84 (docs/build-v84-joseki-tree-2026-12-01.md): tjorn seat A, the v80 order with a joseki tree (race_tree.py).
SCHEDS.update(SCHEDS_V84)
SCHEDS.update(SCHEDS_V90)
# v92 (docs/build-v92-oresund-2026-12-01.md): oresund, the same TF order with race-done marks (mark_done).
SCHEDS.update(SCHEDS_V92)
# v93 (docs/build-v92-oresund-2026-12-01.md, v93 section): TF's server v70-v71 orders on inari / varanger (+4 / +5 stored).
SCHEDS.update(SCHEDS_V93)
# v100t (docs/build-v100t-tf-seatb-orders-2026-12-01.md): TF's seat-B orders of match b2425190 and their point mirrors
# (inari 73,253 / varanger 248 stored, +13 / +12 over v93's seat-A orders; collected Ti and harvesters the same).
SCHEDS.update(SCHEDS_V100T)
# v100u (docs/build-v100-senja-a-tf-2026-12-01.md, v100u section): TF's newest varanger seat-B order (server v78 matches
# 1b4483b5 / 5c790319, collected 64,470 v our 64,440) and its point mirror; the whole varanger entry (both seats).
SCHEDS.update(SCHEDS_V100U)
# v111 (docs/build-v111-centre-opening-2026-12-01.md): contact-map economy openings (hallands ...) copied from the
# fastest top-team opening by r60 / r100 connected harvesters, both seats of a map in one entry.
from race_sched_v111 import SCHEDS_V111  # noqa: E402
SCHEDS.update(SCHEDS_V111)

# v113 (docs/build-v113-sealed-intake-2026-12-01.md): alternative seat orders, chosen per seat by race.alt (a set name)
ALT_SETS = {"v113": SCHEDS_V113}
# v122 (docs/build-v122-sognefjord-tf-2026-12-01.md): sognefjord, both seats - the v82 order with a mine on TF's r8
# landing tile laid by builder 0 in its idle steps (race_sched_v122)
from race_sched_v122 import SCHEDS_V122  # noqa: E402
ALT_SETS["v122"] = SCHEDS_V122
# v123 (docs/build-v123-tjorn-b-landing-mine-2026-12-01.md): tjorn seat B - the v70 hand order with a mine on Fable
# Maximus' r4 landing tile (13,15) laid by builder 0 at r4 (race_sched_v123)
from race_sched_v123 import SCHEDS_V123  # noqa: E402
ALT_SETS["v123"] = SCHEDS_V123
# v140 (docs/build-v140-landing-zone-2026-12-02.md): sognefjord seat A - the v122 order with a second mine on (8,11), the
# other r8 landing tile of TF's r7 launcher (race_sched_v140)
from race_sched_v140 import SCHEDS_V140, SCHEDS_V140E  # noqa: E402
ALT_SETS["v140"] = SCHEDS_V140
ALT_SETS["v140e"] = SCHEDS_V140E   # v140 + an r0 runner builder for (8,13) / (9,12) (race_sched_v140; not on)
# v143 (docs/build-v143-sognefjord-a-fable-2026-12-02.md): sognefjord seat A - the v140 order with builder 0's walls
# (7,11) / (7,12) at r8 / r10 instead of r32 / r20 (race_sched_v143)
from race_sched_v143 import SCHEDS_V143W  # noqa: E402
ALT_SETS["v143w"] = SCHEDS_V143W
# v125 (docs/build-v125-hallands-b-opening-2026-12-01.md): hallands seat B - a top team's own seat-B economy opening
# (same seat, no mirror) to its cap, then race-drop -> race-adopt (race_sched_v125)
from race_sched_v125 import SCHEDS_V125  # noqa: E402
ALT_SETS["v125"] = SCHEDS_V125
# v142 (docs/build-v142-varanger-tf-2026-12-02.md): varanger both seats - TF's 12-01 23:26Z order (64,480 / 27 / 169)
# searched for a strict tiebreak edge (race_sched_v142; on only via the held mapcfg lines)
from race_sched_v142 import SCHEDS_V142  # noqa: E402
ALT_SETS["v142"] = SCHEDS_V142
# own (docs/build-own-econ-plan-2026-12-02.md): orders made by our own economy planner from the map alone
# (tools/econ_plan/, no copied replay); played only with race.alt "own" (no mapcfg line switches it on)
from race_sched_own import SCHEDS_OWN  # noqa: E402
ALT_SETS["own"] = SCHEDS_OWN
# v115 (docs/build-v115-tf-early-eco-2026-12-01.md): TF's own-seat economy openings, merged per seat (a seat not listed
# keeps the map's SCHEDS entry; a map without one gets only the listed seats, never its race_open_data.OPENS opening).
for _m, _seats in SCHEDS_V115.items():
    SCHEDS[_m] = dict(SCHEDS.get(_m, {}))
    SCHEDS[_m].update(_seats)

RACE_MODE = 7      # mapid.RACE_MODE: the head word tells the builders the map on a key two maps share
DROP = 0x7ACE0D20  # S_CTRL value: a race unit met the enemy; every race unit of the team plays on as a normal unit
FORCE = 0x7ACE0D21  # v78 S_CTRL value: the seat's ident builder saw no sign of the team the order was copied from

STUCK = 25
ENEMY_R2 = 20
END_R = 990        # from this round a builder whose order is done builds harvesters on free adjacent ore


def seat_for(name, cx, cy):
    m = SCHEDS.get(name) or OPENS.get(name)
    if not m:
        return None
    return m.get((cx, cy))


def seat_for_cfg(cfg, name, cx, cy):
    """seat_for, with end.dump (v74, docs/build-v74-endgame-harvesters-2026-11-30.md) TF's newer varanger order
    (race_sched_v74.SCHEDS_V74: builder 4 lives after its last pulse r975 for the dump) in place of the v63 one.
    race.alt (v113, a per-seat set name): that set's order of this seat first (ALT_SETS[set][name][(cx, cy)])."""
    alt = cfg["race"]["alt"]
    if alt:
        m = ALT_SETS.get(alt, {}).get(name)
        if m and (cx, cy) in m:
            return m[(cx, cy)]
    if name in SCHEDS_V83 or name in SCHEDS_V90:  # v83/v90: the newer TF order of the map wins over the v74 one
        return seat_for(name, cx, cy)
    if cfg["end"]["dump"]:
        m = SCHEDS_V74.get(name)
        if m and (cx, cy) in m:
            return m[(cx, cy)]
    return seat_for(name, cx, cy)


def rp(seat, cfg, key):
    """v78 (docs/build-v78-cells-2026-11-30.md): a seat's own race setting (seat["race"][key]: sched_cap, sched_hold,
    sched_fallback) over the map's (cfg race.<key>); one seat of a map can play an order to the end while the other's
    opening stops at its cap."""
    o = seat.get("race") if seat else None
    if o and key in o:
        return o[key]
    return cfg["race"][key]


def ident_of(seat):
    """v78 (docs/build-v78-cells-2026-11-30.md): seat["race"]["ident"] = (R, k, kind): the order is copied from a team
    that builds a `kind` building (EntityType value, e.g. "barrier") where race builder k sees it by round R (TF seals its
    senja gaps with barriers r14-17). When builder k has not seen one by R - 1 it writes FORCE: every race unit plays on as
    a normal unit (the core one round later, so that every builder reads FORCE before the normal core writes S_CTRL), and
    the core keeps its order (no drop) before R. Mark: "race-ident <map> b<k> r<round> seen|force"."""
    o = seat.get("race") if seat else None
    return o.get("ident") if o else None


def _seen_kind(ct, kind):
    me = ct.get_team()
    et = EntityType(kind)
    for i in ct.get_nearby_buildings():
        if ct.get_team(i) != me and ct.get_entity_type(i) == et:
            return True
    return False


def _expand(ops):
    out = []
    for a in ops:
        if a[0] == "p":
            for r in range(a[1], a[2] + 1):
                out.append(("d", r, a[3], a[4]))
                out.append(("b", r, "harvester", a[3], a[4], None))
        else:
            out.append(a)
    return out


def _enemy_near(ct, r2):
    me = ct.get_team()
    pos = ct.get_position()
    for i in ct.get_nearby_units():
        if ct.get_team(i) != me:
            p = ct.get_position(i)
            if (p.x - pos.x) ** 2 + (p.y - pos.y) ** 2 <= r2:
                return True
    return False


REROUTE_LOOK = 6    # race.reroute (v81): the next order steps (move / build tiles) checked for the enemy
REROUTE_UNIT = 3    # race.reroute: rounds a move may wait on an enemy unit standing on its tile
REROUTE_WAIT = 12   # race.reroute: rounds the walk to the rejoin tile may go without getting closer before the drop


def _threat(ct):
    """race.reroute (v81): (enemy building tiles, enemy spike tiles) in sight."""
    me = ct.get_team()
    spikes = []
    occ = set()
    for b in ct.get_nearby_buildings():
        if ct.get_team(b) == me:
            continue
        p = ct.get_position(b)
        occ.add((p.x, p.y))
        if ct.get_entity_type(b) == EntityType.SPIKE:
            spikes.append((p.x, p.y))
    return occ, spikes


def _fg():
    import fguard       # v143: imported on use (fguard imports this module)
    return fguard


def _threat_own(ct):
    """v143 front.guard: (tiles of my spikes in sight, no reach) - a spike stands for good (the guard's, unspike's);
    my launchers come and go (throw.raid hops: waiting one round is the base's play)."""
    me = ct.get_team()
    occ = set()
    for b in ct.get_nearby_buildings():
        if ct.get_team(b) == me and ct.get_entity_type(b) == EntityType.SPIKE:
            p = ct.get_position(b)
            occ.add((p.x, p.y))
    return occ, []


def _blocked(thr, x, y):
    occ, spikes = thr
    if (x, y) in occ:
        return True
    for sx, sy in spikes:
        if (sx - x) ** 2 + (sy - y) ** 2 <= 2:
            return True
    return False


def _reroute_why(ct, ops, i, stuck, thr, half, own=False):
    """race.reroute (v81): (why, x, y, op index) when the order's way ahead on my half (half = (W, my side is x < W/2))
    is blocked by the enemy, else None: my tile or one of the next REROUTE_LOOK move / build tiles holds an enemy
    building ("bld") or lies within an enemy spike's reach (r^2 2, "spike"), or the current move has waited REROUTE_UNIT
    rounds on an enemy unit on its tile ("unit")."""
    W, west = half
    pos = ct.get_position()
    tiles = [(pos.x, pos.y, i - 1)]
    for k in range(i, len(ops)):
        a = ops[k]
        if a[0] == "m":
            tiles.append((a[2], a[3], k))
        elif a[0] == "b" and not own:
            tiles.append((a[3], a[4], k))
        if len(tiles) > REROUTE_LOOK:
            break
    if thr[0] or thr[1]:
        last = None
        for x, y, k in tiles:
            if (x < W / 2) != west:
                continue
            if _blocked(thr, x, y):
                last = (x, y, k)
        if last is not None:
            return ("spike" if last[:2] not in thr[0] else "bld", last[0], last[1], last[2])
    a = ops[i]
    if own:
        return None
    if a[0] == "m" and stuck >= REROUTE_UNIT and ((a[2] < W / 2) == west):
        u = ct.get_tile_builder_bot_id(Position(a[2], a[3]))
        if u is not None and ct.get_team(u) != me_team(ct):
            return ("unit", a[2], a[3], i)
    return None


def me_team(ct):
    return ct.get_team()


_TURRETS = (EntityType.SPIKE, EntityType.SENTINEL, EntityType.GUNNER)
_PIECES = (EntityType.HARVESTER, EntityType.CONVEYOR, EntityType.SPLITTER)


def _contact(ct, det):
    """v145 race.detach (d_bot, d_turret): ("turret"|"bot", tile) of the first threat, else None: an enemy spike /
    sentinel / gunner within Chebyshev d_turret of me; an enemy builder within Chebyshev d_bot of me or of a piece of my
    line (harvester / conveyor / splitter) within Chebyshev 6 of my core block that I see."""
    db, dt = det[0], det[1]
    me = ct.get_team()
    pos = ct.get_position()
    hx, hy = pos.x, pos.y
    core = None
    pieces = []
    for i in ct.get_nearby_buildings():
        et = ct.get_entity_type(i)
        q = ct.get_position(i)
        if ct.get_team(i) == me:
            if et == EntityType.CORE:
                core = (q.x, q.y)
            elif et in _PIECES:
                pieces.append((q.x, q.y))
        elif et in _TURRETS and max(abs(q.x - hx), abs(q.y - hy)) <= dt:
            return ("turret", (q.x, q.y))
    if core is not None:
        cx, cy = core
        pieces = [p for p in pieces if max(max(cx - p[0], p[0] - cx - 1, 0), max(cy - p[1], p[1] - cy - 1, 0)) <= 6]
    else:
        pieces = []
    for u in ct.get_nearby_units():
        if ct.get_team(u) == me or ct.get_entity_type(u) != EntityType.BUILDER_BOT:
            continue
        q = ct.get_position(u)
        if max(abs(q.x - hx), abs(q.y - hy)) <= db or \
                any(max(abs(q.x - p[0]), abs(q.y - p[1])) <= db for p in pieces):
            return ("bot", (q.x, q.y))
    return None


def _rejoin(ops, i, thr, after):
    """race.reroute (v81): the first move after op index `after` (and from i) whose tile is not blocked, or None."""
    for k in range(max(i, after + 1), len(ops)):
        a = ops[k]
        if a[0] == "m" and not _blocked(thr, a[2], a[3]):
            return k
    return None


class RaceCore:
    def __init__(self, ct, cfg, seat, name, make_fallback):
        self.seat = seat
        self.name = name
        self.cfg = cfg
        self.make_fallback = make_fallback
        self.fb = None
        self.next = 0
        self.ids = []      # race.adopt: the ids of the builders spawned, in spawn order (index = k = worker number)
        self.born = []
        self.end = max([a[2] if a[0] in ("p", "q") else a[1] for ops in seat["ops"].values() for a in ops[-1:]], default=0)
        self.mark = cfg["debug"]["mark"]
        self.ident = ident_of(seat)
        self.pend = False
        pos = ct.get_position()
        ns = NAMES.get((ct.get_map_width(), ct.get_map_height(), pos.x, pos.y), ())
        self.head = comms.pack_head(pos.x, pos.y, 0, RACE_MODE, 0, ns.index(name) if name in ns else 0, 0)
        if self.mark:
            print("race %s core r%d src=%s" % (name, ct.get_current_round(), seat["src"]))
            if seat.get("alt"):
                print("race-alt %s %s core r%d" % (seat["alt"], name, ct.get_current_round()))

    def turn(self, ct):
        if self.fb is not None:
            self.fb.turn(ct)
            return
        r = ct.get_current_round()
        ct.write_store(comms.S_HEAD, self.head)
        sp = self.seat["spawns"]
        if self.next < len(sp) and sp[self.next][0] <= r:
            _, x, y = sp[self.next]
            p = Position(x, y)
            if ct.can_spawn(p):
                self.ids.append(ct.spawn_builder(p))
                self.born.append(r)
                self.next += 1
        cap = rp(self.seat, self.cfg, "sched_cap")
        if cap and r > cap:
            ct.write_store(comms.S_CTRL, DROP)
            if self.mark:
                print("race-drop %s core r%d cap" % (self.name, r))
            self.fb = self.make_fallback(ct, self.adopt_info())
            return
        fbm = rp(self.seat, self.cfg, "sched_fallback")
        ctrl = ct.read_store(comms.S_CTRL)
        if self.ident:
            if self.pend:
                if self.mark:
                    print("race-drop %s core r%d ident" % (self.name, r))
                self.fb = self.make_fallback(ct, self.adopt_info())
                return
            if ctrl == FORCE:
                self.pend = True        # drop next round: this round every builder still reads FORCE
                return
            if r < self.ident[0]:
                return
        if fbm and (ctrl == DROP or _enemy_near(ct, 36)
                    or (fbm == "end" and r > self.end and self.next >= len(sp))):
            if self.mark:
                print("race-drop %s core r%d %s" % (self.name, r, "end" if r > self.end else "enemy"))
            if ctrl != FORCE:
                ct.write_store(comms.S_CTRL, DROP)
            self.fb = self.make_fallback(ct, self.adopt_info())

    def adopt_info(self):
        if not self.cfg["race"]["adopt"]:
            return None
        return {"ids": list(self.ids), "born": list(self.born), "name": self.name}


class RaceBuilder:
    def __init__(self, ct, cfg, seat, name, make_fallback):
        r = ct.get_current_round()
        pos = ct.get_position()
        best = None
        for k, (sr, x, y) in enumerate(seat["spawns"]):
            if (x, y) == (pos.x, pos.y) and sr <= r and (best is None or sr > seat["spawns"][best][0]):
                best = k
        self.k = best
        self.cfg = cfg
        self.seat = seat   # end.dump (v74): the whole seat's order (its last round = the team end)
        self.name = name
        self.make_fallback = make_fallback
        self.fb = None
        self.ops = _expand(seat["ops"].get(best, [])) if best is not None else []
        skip = cfg["race"].get("skip_mines")
        if skip:
            # v102 (docs/build-v102-mine-cuts-2026-12-01.md): the order's mines on these tiles are not laid (0 kills in
            # 48-58 server games each; a mine is 6 Ti x scale and +1 % cost scale while it stands)
            sk = set((t[0], t[1]) for t in skip)
            self.ops = [a for a in self.ops if not (a[0] == "b" and a[2] == "mine" and (a[3], a[4]) in sk)]
        self.death = seat["deaths"][best] if best is not None else None
        self.i = 0
        self.stuck = 0
        self.built_h = []  # race.adopt: (x, y, kind 0 Ti / 1 Voltium) of the harvesters this builder built
        self.layout = {}   # race.keep: (x, y) -> (kind, dir) of the harvesters / conveyors / splitters this builder built
        self.trail = [(pos.x, pos.y)]   # race.keep: the tiles this builder stood on, in order
        self.mark = cfg["debug"]["mark"]
        self.ident = ident_of(seat)
        self.sig = False
        self.rr = None     # race.reroute (v81): [rejoin op index, start round, last round it got closer]
        self.half = (ct.get_map_width(), seat["spawns"][0][1] < ct.get_map_width() / 2) if seat["spawns"] else (0, True)
        self.tree = None   # race.tree (v84): the seat order's branches (race_tree.Tree)
        if best is not None and seat.get("tree") and rp(seat, cfg, "tree"):
            import race_tree
            self.tree = race_tree.Tree(self, seat["tree"])
        if self.mark:
            print("race %s b%s r%d" % (name, best, r))
        if best is None:
            self.drop(ct, "unmatched")
        elif best in seat.get("free", ()):
            # v111: a seat's "free" builders are spawned by the order but play as normal units from birth (the copied
            # team's raider left out: the opening keeps its home builder for the rush answer)
            self.drop(ct, "free")
        elif cfg["land"]["mines"] and land_opt(ct, cfg) == (best, True):
            # land.first (v71, docs/build-v71-midmaps-2026-11-30.md): this race builder leaves its order at birth and
            # works the land.mines list (the gotland seal) as a normal builder; the others keep the order
            self.drop(ct, "land")
            if hasattr(self.fb, "lm_force"):
                self.fb.lm_force = True

    def reroute_turn(self, ct, r, ops, n, own=False):
        """race.reroute (v81): True when this turn went to the re-route (a walk round the enemy, or a drop). When a
        step ahead on my half is blocked (_reroute_why), the steps up to the first later move whose tile is clear are
        skipped and the builder walks there round the blocked tiles (greedy, 8 directions), then goes on with the
        order; no such move, or a walk stuck REROUTE_WAIT rounds: the order is left (race-drop ... reroute)."""
        thr = _threat_own(ct) if own else _threat(ct)
        g = self.rr
        if g is None:
            why = _reroute_why(ct, ops, self.i, self.stuck, thr, self.half, own)
            if why is None:
                return False
            j = _rejoin(ops, self.i, thr, why[3])
            if self.mark:
                print("race-reroute %s b%s r%d %s %d,%d i=%d/%d -> %s" % (self.name, self.k, r, why[0], why[1], why[2],
                                                                       self.i, n, j))
            if j is None:
                self.drop(ct, "reroute")
                self.fb.turn(ct)
                return True
            g = self.rr = [j, r, r]
        j = g[0]
        gx, gy = ops[j][2], ops[j][3]
        if _blocked(thr, gx, gy):
            j2 = _rejoin(ops, j, thr, j)
            if j2 is None:
                self.rr = None
                self.drop(ct, "reroute")
                self.fb.turn(ct)
                return True
            g[0] = j = j2
            gx, gy = ops[j][2], ops[j][3]
        pos = ct.get_position()
        if (pos.x, pos.y) == (gx, gy):
            self.i = j + 1
            self.stuck = 0
            self.rr = None
            if self.mark:
                print("race-reroute %s b%s r%d rejoin i=%d" % (self.name, self.k, r, self.i))
            return False
        d0 = max(abs(gx - pos.x), abs(gy - pos.y))
        best = None
        for d in Direction:
            if d.name == "CENTER" or not ct.can_move(d):
                continue
            q = pos.add(d)
            if _blocked(thr, q.x, q.y):
                continue
            k = (max(abs(gx - q.x), abs(gy - q.y)), (gx - q.x) ** 2 + (gy - q.y) ** 2)
            if best is None or k < best[0]:
                best = (k, d)
        if best is not None and not mines.step_guard(ct, best[1]):
            best = None                          # mines.raid (v95): an enemy mine on that tile was attacked instead
        if best is not None and best[0][0] < d0:
            ct.move(best[1])
            g[2] = r
        elif best is not None and r - g[2] < 3:
            ct.move(best[1])     # a side step round the blocked tiles (no closer this round)
        if r - g[2] > REROUTE_WAIT:
            self.rr = None
            self.drop(ct, "reroute")
        return True

    def drop(self, ct, why):
        if self.mark:
            print("race-drop %s b%s r%d %s i=%d/%d" % (self.name, self.k, ct.get_current_round(), why, self.i, len(self.ops)))
        adopt = None
        if self.cfg["race"]["adopt"]:
            adopt = {"k": self.k, "harv": list(self.built_h), "name": self.name}
        if self.cfg["race"]["keep"] and why not in ("unmatched", "contact") and self.layout:
            self.fb = Keeper(ct, self, adopt)
            return
        self.fb = self.make_fallback(ct, adopt)

    def turn(self, ct):
        if self.fb is not None:
            self.fb.turn(ct)
            return
        r = ct.get_current_round()
        pos = ct.get_position()
        if self.trail[-1] != (pos.x, pos.y):
            self.trail.append((pos.x, pos.y))
        ops = self.ops
        n = len(ops)
        cap = rp(self.seat, self.cfg, "sched_cap")
        fbm = rp(self.seat, self.cfg, "sched_fallback")
        hold = rp(self.seat, self.cfg, "sched_hold")
        if self.ident:
            R, k, kind = self.ident
            if ct.read_store(comms.S_CTRL) == FORCE:
                self.drop(ct, "ident")
                self.fb.turn(ct)
                return
            if self.k == k and r < R:
                if not self.sig and _seen_kind(ct, kind):
                    self.sig = True
                    if self.mark:
                        print("race-ident %s b%d r%d seen" % (self.name, k, r))
                if r >= R - 1 and not self.sig:
                    ct.write_store(comms.S_CTRL, FORCE)
                    if self.mark:
                        print("race-ident %s b%d r%d force" % (self.name, k, r))
                    self.drop(ct, "ident")
                    self.fb.turn(ct)
                    return
        det = self.cfg["race"]["detach"]
        if det and self.i < n:
            # v145 race.detach: an enemy builder by me or by my core-side pieces, or an enemy turret by me: this builder
            # leaves its order and plays on as a normal builder (the other race units keep theirs)
            c = _contact(ct, det)
            if c is not None:
                from run_dlog import dl
                dl(self.cfg, ct, "race.detach", "drop", "%s foe=%d,%d b%s i=%d/%d" % (
                    c[0], c[1][0], c[1][1], self.k, self.i, n), c[1])
                self.drop(ct, "contact")
                self.fb.turn(ct)
                return
        if self.tree is not None and (self.i < n or self.tree.duel is not None or self.tree.back is not None):
            # race.tree (v84, race_tree.py): a branch that fired plays its reply (a duel, then the walk back to the
            # order); a duel goes on past the cap and the cap drop waits for its end
            if self.tree.turn(ct, r, cap):
                return
            if self.fb is not None:
                return
            n = len(self.ops)   # a branch "ops" reply replaces the order
            ops = self.ops
        done_end = hold and fbm == "end" and self.i >= n and self.death is None
        if hold and fbm and r <= hold and not (cap and r > cap) and not done_end:
            # v63 (race.sched_hold, docs/build-v62-race-opt-2026-11-29.md, gotland): up to round `hold` an enemy seen
            # ends the core's order only (DROP); the builder keeps its own order
            if _enemy_near(ct, ENEMY_R2) and ct.read_store(comms.S_CTRL) != FORCE:
                ct.write_store(comms.S_CTRL, DROP)
        elif (cap and r > cap) or (fbm and (ct.read_store(comms.S_CTRL) == DROP or _enemy_near(ct, ENEMY_R2)
                                            or done_end)):
            ct.write_store(comms.S_CTRL, DROP)
            self.drop(ct, "enemy" if self.i < n else "end")
            self.fb.turn(ct)
            return
        if self.i < n and rp(self.seat, self.cfg, "reroute"):
            if self.reroute_turn(ct, r, ops, n):
                return
        elif self.i < n and _fg().seat(self.cfg) is not None:
            # v143 front.guard: a step of the order onto a tile a building of mine now blocks (the guard's spike) is
            # walked round as race.reroute does, with my blocking buildings only (no enemy threat read)
            if self.reroute_turn(ct, r, ops, n, own=True):
                return
        if self.i >= n:
            if self.death is not None and r >= self.death:
                ct.self_destruct()
                return
            if r >= END_R:
                # the order is done in the last rounds: a harvester on a free adjacent ore is one more harvester for the
                # second tiebreak (doc:21) when the titanium ties (the same order on both sides)
                pos = ct.get_position()
                W, H = ct.get_map_width(), ct.get_map_height()
                for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                    x, y = pos.x + dx, pos.y + dy
                    if not (0 <= x < W and 0 <= y < H):
                        continue
                    p = Position(x, y)
                    if ct.can_build_harvester(p):
                        ct.build_harvester(p)
                        if self.mark:
                            print("race-end %s b%s r%d harvester %d,%d" % (self.name, self.k, r, p.x, p.y))
                        break
            return
        acted = False
        # v111 seat["both"]: one step and one build in the same round, as the copied team did (the move and action
        # cooldowns are separate, fcode _types get_move_cooldown / get_action_cooldown); otherwise one of them per round
        both = self.seat.get("both", False)
        moved = built = False
        while self.i < n and ops[self.i][1] <= r:
            a = ops[self.i]
            op = a[0]
            ok = False
            if both and acted and ((op == "m" and moved) or (op not in ("m", "d") and built) or op in ("q", "p")):
                break
            if op == "d":
                p = Position(a[2], a[3])
                if ct.can_destroy(p):
                    ct.destroy(p)
                    ok = True
                elif ct.get_tile_building_id(p) is None:
                    ok = True
                if ok:
                    self.layout.pop((a[2], a[3]), None)
            elif acted and not both:
                break
            elif op == "q":
                # budgeted pulse (v62): every round r0..r1, destroy and rebuild the harvester on (x, y) only when the
                # stock keeps `keep` after paying (no destroyed harvester left waiting for titanium); a free tile is
                # rebuilt the same way
                if r > a[2]:
                    ok = True
                else:
                    p = Position(a[3], a[4])
                    if ct.get_global_resources() >= ct.get_harvester_cost() + a[5]:
                        bid = ct.get_tile_building_id(p)
                        if bid is not None and ct.can_destroy(p) and ct.get_entity_type(bid) == EntityType.HARVESTER:
                            ct.destroy(p)
                            bid = None
                        if bid is None and ct.can_build_harvester(p):
                            ct.build_harvester(p)
                    break
            elif op == "m":
                pos = ct.get_position()
                if (pos.x, pos.y) == (a[2], a[3]):
                    ok = True
                elif abs(pos.x - a[2]) + abs(pos.y - a[3]) == 1:
                    d = pos.direction_to(Position(a[2], a[3]))
                    if ct.can_move(d) and mines.step_guard(ct, d):
                        ct.move(d)
                        ok = acted = moved = True
            else:
                p = Position(a[3], a[4])
                et = EntityType(a[2])
                ex = Direction(a[5]) if a[5] else None
                if ct.can_build(et, p, ex):
                    kind = None
                    if et == EntityType.HARVESTER:
                        try:
                            kind = 1 if ct.get_tile_env(p) == Environment.ORE_VOLTIUM else 0
                        except Exception:
                            kind = 0
                    ct.build(et, p, ex)
                    if kind is not None:
                        self.built_h.append((p.x, p.y, kind))
                    if et in KEEP_KINDS:
                        self.layout[(p.x, p.y)] = (a[2], a[5])
                    ok = acted = built = True
                elif self.cfg["race"]["sched"] and _fg().built_already(self.cfg, ct, et, p):
                    ok = True       # v143 front.guard: the guard's wall / spike already holds the tile
            if ok:
                self.i += 1
                self.stuck = 0
                continue
            self.stuck += 1
            if self.stuck > STUCK:
                self.i += 1
                self.stuck = 0
            break
        if self.i >= n and self.mark and self.seat.get("mark_done") and not getattr(self, "done_mk", False):
            # v92 (docs/build-v92-oresund-2026-12-01.md): the order ran to its end (builder 1: its last pulse)
            self.done_mk = True
            print("race-done %s b%s r%d" % (self.name, self.k, r))
        if self.i >= n and self.death is not None and r >= self.death and self.cfg["race"]["die_now"]:
            # race.die_now (v77): the order ended this turn and its death round has come: go now, as TF does (one
            # builder less alive one round earlier: every later build is cheaper)
            ct.self_destruct()


KEEP_KINDS = (EntityType.HARVESTER, EntityType.CONVEYOR, EntityType.SPLITTER)
KEEP_STUCK = 6      # rounds a keeper waits on a blocked step before it turns round
KEEP_GIVEUP = 80    # blocked rounds in a row before the keeper gives up and plays on as a normal unit


def _simple_path(trail):
    """The trail without its loops (a tile seen again cuts the walk between): a walk of orthogonal steps from the
    first tile to the last one."""
    out, at = [], {}
    for t in trail:
        if t in at:
            for u in out[at[t] + 1:]:
                del at[u]
            del out[at[t] + 1:]
            continue
        at[t] = len(out)
        out.append(t)
    return out


class Keeper:
    """race.keep (v66, docs/build-v66-gotland-dovre-2026-11-30.md): a race builder whose order ends (done, contact or
    the hold round) stays on the lines it built. It walks back and forth along the tiles it stood on (its trail without
    loops, between the first and the last tile beside a piece) and builds again any harvester, conveyor or splitter of
    its own that is gone (the same tile, kind and direction), one per round, when the stock pays for it. Copied from
    Clankers' gotland wins (experiments/2026-11-30-v66-gotland-dovre/): a harvester killed by a siege spike is built
    again on the same tile 7-15 rounds later and the count stays 16-20 to r1000. Exit: a walk blocked KEEP_GIVEUP rounds
    in a row (no detour, both ways) hands the builder to normal play (the fallback, with race.adopt its adopt info).
    Marks: "race-keep <map> b<k> r<round> pieces=<n> path=<n>" once, "race-keep ... rebuild <kind> x,y" per piece."""

    def __init__(self, ct, rb, adopt):
        self.rb = rb
        self.adopt = adopt
        self.fb = None
        self.path = _simple_path(rb.trail)
        self.pieces = dict(rb.layout)
        self.near = []
        for (x, y) in self.path:
            self.near.append([t for t in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if t in self.pieces])
        idx = [i for i, v in enumerate(self.near) if v]
        self.lo = idx[0] if idx else 0
        self.hi = idx[-1] if idx else 0
        pos = ct.get_position()
        self.c = self.path.index((pos.x, pos.y)) if (pos.x, pos.y) in self.path else len(self.path) - 1
        self.step = -1
        self.stuck = 0
        self.blocked = 0
        self.n = 0
        if rb.mark:
            print("race-keep %s b%s r%d pieces=%d path=%d span=%d-%d" % (rb.name, rb.k, ct.get_current_round(),
                                                                       len(self.pieces), len(self.path), self.lo, self.hi))

    def give_up(self, ct):
        if self.rb.mark:
            print("race-keep %s b%s r%d stop rebuilt=%d" % (self.rb.name, self.rb.k, ct.get_current_round(), self.n))
        self.fb = self.rb.make_fallback(ct, self.adopt)
        self.fb.turn(ct)

    def _blocked(self, ct, pos):
        """A blocked step (a builder, or a building on a walk tile): after KEEP_STUCK rounds a detour to a later walk
        tile (a short search over the passable tiles in sight), else the other way; KEEP_GIVEUP blocked rounds in a row
        hand the builder to normal play."""
        self.stuck += 1
        self.blocked += 1
        if self.blocked >= KEEP_GIVEUP:
            self.give_up(ct)
            return
        if self.stuck < KEEP_STUCK:
            return
        if self._detour(ct, pos):
            return
        self.stuck = 0
        if self.lo < self.c < self.hi or (self.c <= self.lo and self.step < 0) or (self.c >= self.hi and self.step > 0):
            self.step = -self.step

    def _detour(self, ct, pos):
        goal = {}
        for j in range(2, 12):
            k = self.c + self.step * j
            if 0 <= k < len(self.path):
                goal.setdefault(self.path[k], k)
        if not goal:
            return False
        start = (pos.x, pos.y)
        prev = {start: None}
        q = [start]
        hit = None
        while q and hit is None:
            nq = []
            for t in q:
                for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                    u = (t[0] + dx, t[1] + dy)
                    if u in prev or max(abs(u[0] - start[0]), abs(u[1] - start[1])) > 4:
                        continue
                    try:
                        ok = ct.is_tile_passable(Position(u[0], u[1]))
                    except Exception:
                        ok = False
                    if not ok:
                        continue
                    prev[u] = t
                    if u in goal:
                        hit = u
                        break
                    nq.append(u)
                if hit is not None:
                    break
            q = nq
        if hit is None:
            return False
        u = hit
        while prev[u] != start:
            u = prev[u]
        d = pos.direction_to(Position(u[0], u[1]))
        if not ct.can_move(d) or not mines.step_guard(ct, d):
            return False
        ct.move(d)
        self.stuck = 0
        self.blocked = 0
        return True

    def _moved(self, c):
        self.c = c
        self.stuck = 0
        self.blocked = 0

    def turn(self, ct):
        if self.fb is not None:
            self.fb.turn(ct)
            return
        pos = ct.get_position()
        here = (pos.x, pos.y)
        on = here in self.path
        if on:
            self.c = self.path.index(here)
        for (x, y) in ((pos.x + 1, pos.y), (pos.x - 1, pos.y), (pos.x, pos.y + 1), (pos.x, pos.y - 1)):
            if (x, y) not in self.pieces:
                continue
            p = Position(x, y)
            if ct.get_tile_building_id(p) is not None:
                continue
            kind, d = self.pieces[(x, y)]
            et = EntityType(kind)
            ex = Direction(d) if d else None
            cost = ct.get_harvester_cost() if et == EntityType.HARVESTER else (
                ct.get_splitter_cost() if et == EntityType.SPLITTER else ct.get_conveyor_cost())
            if ct.get_global_resources() >= cost and ct.can_build(et, p, ex):
                ct.build(et, p, ex)
                self.n += 1
                if self.rb.mark:
                    print("race-keep %s b%s r%d rebuild %s %d,%d" % (self.rb.name, self.rb.k, ct.get_current_round(),
                                                                   kind, x, y))
                return
        if not on:
            # off the walk (a step around a blocked tile, or thrown): one step back toward the last walk tile
            t = self.path[self.c]
            here_d = abs(t[0] - pos.x) + abs(t[1] - pos.y)
            for d in (Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST):
                q = pos.add(d)
                if abs(t[0] - q.x) + abs(t[1] - q.y) < here_d and ct.can_move(d) and mines.step_guard(ct, d):
                    ct.move(d)
                    self.stuck = 0
                    self.blocked = 0
                    return
            self._blocked(ct, pos)
            return
        if self.hi <= self.lo and self.c == self.lo:
            return                      # one stand tile: stay
        if self.c >= self.hi and self.step > 0:
            self.step = -1
        elif self.c <= self.lo and self.step < 0:
            self.step = 1
        # the next walk tile, or a later one (up to 8 on) that is next to me: a step past a tile now blocked
        for j in range(1, 9):
            k = self.c + self.step * j
            if not (0 <= k < len(self.path)) or (j > 1 and not (self.lo <= k <= self.hi)):
                break
            t = self.path[k]
            if abs(t[0] - pos.x) + abs(t[1] - pos.y) != 1:
                continue
            d = pos.direction_to(Position(t[0], t[1]))
            if ct.can_move(d) and mines.step_guard(ct, d):
                ct.move(d)
                self._moved(k)
                return
        self._blocked(ct, pos)


def land_seat(ct, cfg):
    """land.first (v71): True when land.mines lists tiles for my core (a seat the map's set leaves out plays the base)."""
    lm = cfg["land"]["mines"]
    if not lm:
        return False
    me = ct.get_team()
    c = None
    if ct.get_entity_type() == EntityType.CORE:
        p = ct.get_position()
        c = (p.x, p.y)
    else:
        for i in ct.get_nearby_buildings():
            if ct.get_entity_type(i) == EntityType.CORE and ct.get_team(i) == me:
                p = ct.get_position(i)
                c = (p.x, p.y)
                break
    return c is not None and any(tuple(e[0]) == c for e in lm[1:])


def land_opt(ct, cfg):
    """v72: (n, first) of land.mines for my seat (the seat entry's own options, else land.n / land.first), or (None,
    False) when the set lists no tiles for my core (landmine.seat_opts)."""
    lm = cfg["land"]["mines"]
    if not lm or not land_seat(ct, cfg):
        return None, False
    import landmine
    me = ct.get_team()
    if ct.get_entity_type() == EntityType.CORE:
        p = ct.get_position()
    else:
        p = next(ct.get_position(i) for i in ct.get_nearby_buildings()
                 if ct.get_entity_type(i) == EntityType.CORE and ct.get_team(i) == me)
    e = next(e for e in lm[1:] if tuple(e[0]) == (p.x, p.y))
    return landmine.seat_opts(cfg, e)


def make_unit(ct, cfg, make_fallback):
    """A race unit for this map and seat, or None (race.sched off, or no order for this seat). Called on the unit's
    first turn."""
    name = cfg["race"]["sched"]
    if not name:
        return None
    et = ct.get_entity_type()
    if et == EntityType.CORE:
        pos = ct.get_position()
        seat = seat_for_cfg(cfg, name, pos.x, pos.y)
        return RaceCore(ct, cfg, seat, name, make_fallback) if seat else None
    if et != EntityType.BUILDER_BOT:
        return None
    if cfg["race"]["adopt"] or cfg["race"]["keep"]:
        # race.adopt / race.keep (v66: on gotland a normal core's builder born on a race spawn tile took that race
        # index and played its order again from the start, r70-r101): a builder the normal core spawned (it names the new id in S_NEWID; a race core never does) or one
        # born after the cap is a normal builder, even on a race spawn tile (else it took a race index as its number)
        if ct.read_store(comms.S_NEWID) == (ct.get_id() & comms.M32):
            return None
    me = ct.get_team()
    for i in ct.get_nearby_buildings():
        if ct.get_entity_type(i) == EntityType.CORE and ct.get_team(i) == me:
            p = ct.get_position(i)
            seat = seat_for_cfg(cfg, name, p.x, p.y)
            if seat and (cfg["race"]["adopt"] or cfg["race"]["keep"]):
                cap = rp(seat, cfg, "sched_cap")    # v78: the seat's own cap
                if cap and ct.get_current_round() > cap:
                    return None
            return RaceBuilder(ct, cfg, seat, name, make_fallback) if seat else None
    return None


def adopt_cap(ct, cfg):
    """race.adopt: how many race builders the fallback core takes as workers (CoreUnit.n_max, the same formula)."""
    bc = cfg["bots"]
    eco = ct.get_pit() is not None and not ct.pit_crossable()
    n_open = bc["eco_n_open"] if eco else bc["n_open"]
    return min(7, max(n_open, bc["eco_n_max"] if eco else bc["n_max"]))
