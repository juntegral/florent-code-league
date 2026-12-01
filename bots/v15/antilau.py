"""antilau (v79, docs/build-v79-senja-tf-2026-11-30.md; params.py "antilau"): a sentinel of mine whose line reaches
the enemy launcher that throws builders onto my side over a wall, built only once that launcher is known.

Why: on senja TF seals its side of the y12-13 wall gaps by r12-17 and keeps one launcher by the wall ((21,14) when TF is
seat B, (21,11) when seat A) that throws builder after builder onto my side (puppet scripts: 34 / 15 throws). The thrown
builders build the sentinels by my core that tie my builders to the rush answer (V75 seat A: 10 sentinels, harvesters
r25-r274 none) and the harvesters on my side's ores (seat B: (24,15), (23,15), (23,18), (22,17)). A sentinel's line is
not stopped by walls (R-SEN-03) and reaches 5 straight (R-TUR-02); 18 a shot against a launcher's 30 HP (doc constants:
SENTINEL_DAMAGE, LAUNCHER_MAX_HP) is two shots. A sentinel within rush_r2 + 16 of my core fires without the salvo
(defend.home_fire).

What: per seat a sentinel tile and its facing (MAPCFG only). When a builder's memory holds an enemy launcher on that
sentinel's line (get_attackable_tiles_from), and no building stands on the tile, the builder walks to an orthogonal
neighbour and builds the sentinel while the stock keeps antilau.keep above its price. Nothing happens in a game without
such a launcher (the trigger is the opponent's own launcher on that line). A tile not done within TRY rounds rests REST.
Marks: dl antilau.sentinel seen / build / rest."""
from fcode import Direction, EntityType, Position

from mapmem import K_TUR
from run_dlog import dl

TRY = 40
REST = 30
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _init(b, ct):
    """[(sentinel tile index, Direction, line tile set or None), ...] for my seat (the first is the launcher's line, the
    option "more" adds sentinels built only once the team is switched, antilau.mode), False when my seat is not listed,
    None while my core is not known."""
    c = b.core_xy()
    if c is None:
        return None
    W = b.W
    for e in b.al_cfg:
        if tuple(e[0]) == tuple(c):
            opt = e[2] if len(e) > 2 and isinstance(e[2], dict) else {}
            b.al_until = int(opt.get("until", 1000))
            b.al_more = (int(opt.get("more_from", 0)), int(opt.get("more_keep", 0)))
            out = []
            for k, (sx, sy, d) in enumerate((e[1],) + tuple(opt.get("more", ()))):
                dr = Direction(d)
                line = None
                if k == 0:
                    try:
                        line = set(t.y * W + t.x for t in ct.get_attackable_tiles_from(Position(sx, sy), dr,
                                                                                         EntityType.SENTINEL))
                    except Exception:
                        return False
                out.append((sy * W + sx, dr, line))
            return out
    return False


def step(b, ct, r):
    """The anti-launcher turn: True when the turn is used (a sentinel built, a step taken or a wait beside the tile)."""
    if b.al is None:
        b.al = _init(b, ct)
        if b.al is None:
            return False
    if not b.al or r > b.al_until:
        return False
    mem = b.mem
    W = b.W
    s0, dr0, line0 = b.al[0]
    lau = [t for t, v in mem.eturrets.items() if v[0] == EntityType.LAUNCHER and t in line0]
    todo = []
    if lau and mem.bkind[s0] == 0:
        todo.append((s0, dr0, "lau=%d,%d" % (lau[0] % W, lau[0] // W)))
        if not b.al_seen:
            b.al_seen = True
            dl(b.cfg, ct, "antilau.sentinel", "seen", "lau=%d,%d" % (lau[0] % W, lau[0] // W), (s0 % W, s0 // W), b)
    if b.al_on and mem.bkind[s0] != 0 and r >= b.al_more[0] and \
            ct.get_global_resources() >= ct.get_sentinel_cost() + b.al_more[1]:
        for s, dr, line in b.al[1:]:
            if mem.bkind[s] == 0 and s not in b.al_done:
                todo.append((s, dr, "more"))
    todo = [t for t in todo if b.al_restd.get(t[0], -1) <= r]
    if not todo:
        return False
    s, dr, why = todo[0]
    P = Position(s % W, s // W)
    if ct.get_global_resources() < ct.get_sentinel_cost() + int(b.cfg["antilau"]["keep"]):
        return False
    r0 = b.al_firstd.setdefault(s, r)
    if r - r0 > TRY:
        b.al_restd[s] = r + REST
        b.al_firstd.pop(s, None)
        dl(b.cfg, ct, "antilau.sentinel", "rest", "rest", (P.x, P.y), b)
        return False
    pos = ct.get_position()
    if abs(P.x - pos.x) + abs(P.y - pos.y) == 1:
        if not ct.can_act():
            return True
        if not ct.can_build_sentinel(P, dr):
            return False            # a bot on it, or the cap: other work this turn (TRY rests it)
        ct.build_sentinel(P, dr)
        mem.set_building(s, -1, K_TUR, 1, 0)
        mem.myturrets[s] = EntityType.SENTINEL
        mem.mysdir[s] = dr
        b.did = True
        b.al_firstd.pop(s, None)
        if why == "more":
            b.al_done.add(s)        # a "more" sentinel is built once by me
        b.stats["antilau"] = b.stats.get("antilau", 0) + 1
        dl(b.cfg, ct, "antilau.sentinel", "build", "%s ti=%d" % (why, ct.get_global_resources()), (P.x, P.y), b)
        return True
    stands = set()
    for dx, dy in N4:
        x, y = P.x + dx, P.y + dy
        if 0 <= x < W and 0 <= y < mem.H and mem.env[y * W + x] not in (2, 5):
            stands.add(y * W + x)
    if not stands:
        b.al_restd[s] = 10 ** 6
        return False
    res = b.go(ct, stands, ("antilau", s))
    return res in ("moved", "wait")


# ---- v79 antilau.mode: settings the whole team switches to once the enemy launcher on my sentinel's line is known.
# The builder that sees it reports it (R_ETURRET at the launcher, builder.report_turrets) and switches; the core switches
# on that report and from then on sets AL_BIT in every S_NEWNUM word it writes; every builder switches when it reads the
# bit (Builder.read_comms). Units share no module state, so each unit changes its own settings (apply_mode).
AL_BIT = 1 << 12        # S_NEWNUM bit 12 (free: comms.py, bits 12-20 of that slot)
AL_STAMP = 509          # the stamp of that R_ETURRET report: a launcher (an enemy sentinel / gunner report on the line,
                        # e.g. CUTT's gunner (21,14), must not switch the team)


def line_of(cfg, ct, core):
    """My seat's sentinel line tile set (antilau.tiles) for the core at `core`, or None."""
    al = cfg["antilau"]["tiles"]
    if not al or core is None:
        return None
    W = ct.get_map_width()
    for e in al:
        if tuple(e[0]) == tuple(core):
            sx, sy, d = e[1]
            try:
                return set(t.y * W + t.x for t in ct.get_attackable_tiles_from(Position(sx, sy), Direction(d),
                                                                                 EntityType.SENTINEL))
            except Exception:
                return None
    return None


def apply_mode(cfg, ct, who, xy, unit=None):
    """Switch this unit's settings to antilau.mode ((("<section>.<key>", value), ...)). Mark: dl antilau.mode on."""
    for k, v in cfg["antilau"]["mode"] or ():
        sec, key = k.split(".", 1)
        cfg[sec][key] = v
    if unit is not None:                # the builder's cached copies of the branch settings (Builder.__init__)
        if unit.lm_cfg is not cfg["land"]["mines"]:
            unit.lm_list = None         # v97: a mode that swaps land.mines for another list re-reads it (landmine._init)
        unit.lm_cfg = cfg["land"]["mines"]
        unit.ch_cfg = cfg["choke"]["mines"]
    dl(cfg, ct, "antilau.mode", "on", who, xy, unit)
