"""world_econ: titanium facts and the query functions several decisions ask (docs/architecture-v15.md 3.3, 12 F2).
It holds need_ti, the rule count the salvo's questions use; spend_ok (step 3) is a question of the salvo's titanium and
moved to dec_strike (step 3c). The rest of the table's world_econ (loads, delivered, econ_ahead) moves with the modules
that own it."""
import math
import sys

from fcode import EntityType

import comms
from mapmem import ENV_TI, ENV_VOLT, K_HARV
from run_dlog import dl



def need_ti(ct, guns):
    """Titanium for the first min(guns, 4) sentinels at the current scale (+20% each, doc "Cost scaling"),
    with 10% to spare. get_scale_percent() is a percentage (R-SCALE-02). Also read by builders (spike.forward)."""
    try:
        s = float(ct.get_scale_percent())
        if s > 10:
            s = s / 100.0
    except Exception:
        s = 2.0
    n = min(guns, 4)
    return 1.1 * sum(int(30 * (s + 0.2 * k)) for k in range(n))


# =====================================================================================================================
# econ.lambda (v48, docs/build-v48-2026-11-29.md; theory experiments/2026-11-29-econ-theory/README.md 1, 2, 4, 5):
# one shadow price of titanium for the optional uses, one reserve R* for the rush answer (econ.tier), relink first,
# Voltium just in time. The core computes (LamState.step) and publishes in S_CTRL bits 12-15 (comms.pack_lam); the
# builders read the word (Builder.read_comms) and ask b_reserve / b_gated.
# =====================================================================================================================

# rho = value / price of each optional use (the theory's r200 table, 모형): a cut line laid again, a siege spike, a heal
# my core needs (HP below half), a heal that only buys time (HP above half: 추론, below a harvester's rho), a K1 cover
# mine (p_kill 0.025), a late pulse (7.5 delivered for 55).
RHO_RELINK = 54.0
RHO_SIEGE = 12.0
RHO_HEAL = 40.0
RHO_HEAL_TIME = 2.0
RHO_MINE = 1.3
RHO_PULSE = 0.14
# the published levels of lambda (3 bits): a builder knows lambda as the largest level <= it
LEVELS = (0.0, 0.14, 1.3, 4.0, 6.6, 12.0, 40.0, 54.0)
G_TI = 2.5          # Ti a connected harvester delivers a round (doc:1219, R-HAR-02)


def level(lam):
    i = 0
    for k, v in enumerate(LEVELS):
        if lam >= v - 1e-9:
            i = k
    return i


def reserve(cfg, r, threat, spike_cost):
    """R* (econ.tier): the rush answer's price kept in the stock. Two spikes' price once a threat is seen (the full
    answer), else from lam.r_from two spikes less the income of the answer's lead time (lam.r_less), 0 before and
    from r990 (a reserve unspent at r1000 is worth 0)."""
    lc = cfg["lam"]
    if r >= 990:
        return 0
    if threat:
        return 2 * spike_cost
    if r < lc["r_from"]:
        return 0
    return max(0, 2 * spike_cost - lc["r_less"])


def harv_A(h, q, D, T):
    """Expected connected rounds of a harvester over T rounds, cut hazard h, a cut laid again with probability q after D
    rounds (the theory's closed form 2, within 3-8% of its DP)."""
    if T <= 0:
        return 0.0
    hq = h * (1.0 - q)
    base = float(T) if hq < 1e-9 else (1.0 - math.exp(-hq * T)) / hq
    return base / (1.0 + h * q * D)


class LamState:
    """The core's lambda and R* (CoreUnit.lam_step each turn)."""

    def __init__(self, cfg):
        self.cfg = cfg
        lc = cfg["lam"]
        self.on = bool(lc["on"])
        self.gate = set(lc["gate"] or ())
        self.lam = 0.0
        self.lvl = 0
        self.rstar = 0
        self.threat = 0
        self.threat_r = -10 ** 6
        self.top = "-"
        self.cuts = 0.0         # decayed cut count (gamma-Poisson hazard, alpha0 1, beta0 250, forget 0.99 a round)
        self.hr = 0.0           # decayed connected harvester-rounds
        self.cut_n = 0          # cuts reported (R_REOPEN of my ore) and drops of the inflow
        self.fix_n = 0          # cut lines laid again (R_DONE of a cut ore)
        self.fix_rounds = 0
        self.prev_have = 0.0
        self.vrush = False      # lam.rush_volt (v53): Voltium first on the board this round
        self.vopen = False      # lam.volt: Voltium may be opened (latched once 2 harvesters deliver or a threat is seen)
        self.vheld = set()
        self.stats = {}
        self.last_lvl = -1
        self.done = set()       # ores closed by R_DONE (a later R_REOPEN of one is a cut line)
        self.spk_r = -10 ** 6   # lam.size (v85): the last round the core saw an enemy spike near it (class 1)
        self.spk_rstar = 0      # lam.size: the class-1 R* (lam.size[0] spikes) while that holds, else 0

    def h(self):
        return (1.0 + self.cuts) / (250.0 + self.hr)

    def q(self):
        return (0.21 * 4 + self.fix_n) / (4.0 + self.cut_n)

    def count(self, k):
        self.stats[k] = self.stats.get(k, 0) + 1

    def gated(self, kind, rho):
        """True: use `kind` (one of lam.gate) of value/price rho waits (rho < lambda)."""
        if not self.on or kind not in self.gate or rho >= self.lam:
            return False
        self.count("gate_" + kind)
        return True

    def on_cut(self, cu, e, r):
        e["cut"] = r
        self.cuts += 1.0
        self.cut_n += 1
        self.count("cut")

    def on_end(self, cu, typ, x, y, r):
        if typ == comms.R_DONE:
            self.done.add((x, y))
        else:
            self.done.discard((x, y))
        e = cu.ores.get((x, y))
        if e is None or "cut" not in e:
            return
        if typ == comms.R_DONE:
            self.fix_n += 1
            self.fix_rounds += r - e["cut"]
            self.count("fix")
            if cu.cfg["debug"]["log"]:
                print("V3CLOG r=%d lam fix ore=(%d,%d) after=%d" % (r, x, y, r - e["cut"]), file=sys.stderr)
        del e["cut"]

    def step(self, cu, ct, r):
        cfg = self.cfg
        have = cu.rate / G_TI
        self.cuts *= 0.99
        self.hr = 0.99 * self.hr + have
        if r % 10 == 0:
            if have < self.prev_have - 0.8:
                self.cuts += 1.0        # an inflow drop the line reports did not name (a harvester destroyed)
            self.prev_have = have
        if cu.alarm or cu.tvalid:
            self.threat_r = r
        self.threat = 1 if r - self.threat_r <= 100 else 0
        S = ct.get_global_resources()
        sc = ct.get_spike_cost()
        cc = ct.get_conveyor_cost()
        hc = ct.get_harvester_cost()
        self.rstar = reserve(cfg, r, self.threat, sc)
        sz = cfg["lam"]["size"]
        if sz and r % 2 == 0:
            # lam.size (v85): an enemy spike in my core's sight (r2 36 <= r2_on) is a class-1 threat (spawn keep, hold)
            me = ct.get_team()
            on = r - self.spk_r <= sz[3]
            for e in ct.get_nearby_buildings():
                if ct.get_team(e) != me and ct.get_entity_type(e) == EntityType.SPIKE:
                    q = ct.get_position(e)
                    d2 = (q.x - cu.cx) ** 2 + (q.y - cu.cy) ** 2
                    if d2 <= sz[1] or (on and d2 <= sz[2]):
                        self.spk_r = r
                        break
        self.spk_rstar = sz[0] * sc if sz and r < 990 and r - self.spk_r <= sz[3] else 0
        B = S - self.rstar
        cands = []
        for e in cu.ores.values():
            if e.get("cut") is not None and e["state"] != comms.ST_CLOSED:
                cands.append((RHO_RELINK, 2 * cc, "relink"))
        if cu.raid_num is not None:
            cands.append((RHO_SIEGE, sc, "siege"))
        h = self.h()
        q = self.q()
        ores = sorted((cu.dist_to_core(e["x"], e["y"]), e["x"], e["y"]) for e in cu.ores.values()
                      if e["kind"] == 0 and e["state"] != comms.ST_CLOSED and e.get("cut") is None)
        for d, x, y in ores[:8]:
            n = max(1, d - 1)
            c = hc + n * cc
            v = G_TI * harv_A(h, q, 30, 1000 - r - 4 - n)
            cands.append((v / c, c, "harv"))
        if cfg["ring"]["cover"]:
            cands.append((RHO_MINE, ct.get_mine_cost(), "mine"))
        if not cu.eco and (r >= cfg["late"]["pulse_from"] or cu.push_on(r)):
            cands.append((RHO_PULSE, hc, "pulse"))
        cands.sort(key=lambda a: -a[0])
        lam = 0.0
        top = "-"
        for rho, c, k in cands:
            if c > B:
                lam = rho
                top = k
                break
            B -= c
        self.lam = lam
        self.top = top
        self.lvl = level(lam)
        if self.lvl != self.last_lvl:
            self.last_lvl = self.lvl
            dl(cfg, ct, "econ.lambda", "lam", "lam=%.2f lvl=%d R=%d ti=%d top=%s" % (lam, self.lvl, self.rstar, S, top),
               (cu.cx, cu.cy))
        if cfg["debug"]["log"] and r % 10 == 0:
            print("V3CLOG r=%d lam lam=%.2f lvl=%d R=%d ti=%d top=%s thr=%d have=%.1f h=%.4f q=%.2f cut=%d fix=%d gate=%s" % (
                r, lam, self.lvl, self.rstar, S, top, self.threat, have, h, q, self.cut_n, self.fix_n,
                ",".join("%s:%d" % kv for kv in sorted(self.stats.items()))), file=sys.stderr)

    def volt_step(self, cu, ct, r):
        """lam.volt: a Voltium ore is open only once 2 titanium harvesters deliver (or a threat is seen) and while
        ammo + 2 V < lam.volt_k; otherwise the open Voltium ores are held closed on the board (builders take none)."""
        if not self.on or not self.cfg["lam"]["volt"]:
            return
        if cu.rate / G_TI >= 2.0 or self.threat:
            if not self.vopen:
                self.vopen = True
                dl(self.cfg, ct, "econ.lambda", "volt", "open have=%.1f thr=%d" % (cu.rate / G_TI, self.threat),
                   (cu.cx, cu.cy))
        stock = ct.get_global_ammo() + 2 * ct.get_global_voltium()
        ok = self.vopen and stock < self.cfg["lam"]["volt_k"]
        # lam.rush_volt (v53): under a threat with the answer's ammo short, Voltium goes first on the board (dec_claim.key0)
        # (one line: none of my Voltium ores claimed yet; a Voltium harvester feeds one sentinel, fluid-strategy 2.4)
        vr = bool(self.cfg["lam"]["rush_volt"] and self.threat and ok and
                  not any(e["kind"] == 1 and e["state"] == comms.ST_CLAIMED for e in cu.ores.values()))
        if vr and not self.vrush:
            dl(self.cfg, ct, "econ.lambda", "rvolt", "first stock=%d" % stock, (cu.cx, cu.cy))
            if self.cfg["debug"]["log"]:
                print("V3CLOG r=%d rush_volt on stock=%d" % (r, stock), file=sys.stderr)
        self.vrush = vr
        if vr and r % 10 == 0 and self.cfg["debug"]["log"]:
            print("V3CLOG r=%d rush_volt ores=%s" % (r, sorted((xy, e["state"], e["asg"]) for xy, e in cu.ores.items()
                                                                if e["kind"] == 1)), file=sys.stderr)
        for (x, y), e in cu.ores.items():
            if e["kind"] != 1:
                continue
            if not ok and e["state"] == comms.ST_OPEN:
                e["state"] = comms.ST_CLOSED
                self.vheld.add((x, y))
                self.count("volt_hold")
            elif ok and (x, y) in self.vheld and e["state"] == comms.ST_CLOSED:
                e["state"] = comms.ST_OPEN
                e["asg"] = comms.ASG_NONE
                self.vheld.discard((x, y))
                self.count("volt_open")

    def bits(self):
        return comms.pack_lam(self.lvl, self.threat) if self.on else 0


def b_reserve(b, ct, r, bank, relink):
    """Builder.do_task with lam.tier: the stock a task build leaves (R*). A threat (the core's bit, or my memory's
    rush turret: bank > 0) keeps the full answer; else a relink build (my harvester stands on the ore) keeps nothing."""
    lvl, thr = getattr(b, "lamw", (0, 0))
    threat = thr or bank > 0 or getattr(b, "gs_early", False)
    rt = None
    if b.cfg["lam"]["size"]:
        # lam.size (v85): the threat's R* by what it can destroy (b_threat_r), not two spikes for any threat
        rt = b_threat_r(b, ct, r)
        threat = rt > 0
    if b_starved(b, ct, r):
        return 0
    tl = b.cfg["tl"]["plan"]
    if tl and getattr(b, "tl_bit", 0) and not getattr(b, "rd", None) and \
            ct.get_global_ammo() + 2 * ct.get_global_voltium() >= tl[1]:
        # tl.plan (v69): the plan is on and the finishing sentinel's ammo is there: a task build leaves its price
        base = rt if threat and rt is not None else reserve(b.cfg, r, threat, ct.get_spike_cost())
        return max(base, ct.get_sentinel_cost() + tl[3])
    if relink and not threat and b.cfg["lam"]["relink"]:
        return 0
    if threat and rt is not None:
        return rt
    return reserve(b.cfg, r, threat, ct.get_spike_cost())


# =====================================================================================================================
# v85 (docs/build-v85-rstar-2026-12-01.md): R* kept by every spend that is not the threat's answer (lam.hold_all), and
# R* sized by what the seen threat can destroy with separate on / off thresholds (lam.size).
# =====================================================================================================================

def b_threat_cls(b, ct, r):
    """The threat class a builder sees this round: 2 = a threat that can hit my core (the core's threat bit: an enemy
    sentinel / gunner it saw or was told of, or HP lost; the lam.rush_seen latch; an enemy sentinel / gunner in my memory
    within defense.rush_r2 of my core in the last lam.size[4] rounds), 1 = only enemy spikes near my core (a spike cannot
    strike the core, R-SPK-02: it threatens builders and lines), 0 = none. Hysteresis (lam.size = (spk_n, r2_on, r2_off,
    off_spike, off_core)): a spike within r2_on turns class 1 on; while on, any spike within r2_off keeps it on; it goes
    off off_spike rounds after the last such spike. Without lam.size: 2 for any threat (thr, defense.bank, latch).
    Marks a class change "rstar-cls b<k> r<R> c=<old>-><new> R*=<kept>" (debug.mark)."""
    if getattr(b, "tc_r", -1) == r:
        return b.tc_c
    lc = b.cfg["lam"]
    sz = lc["size"]
    thr = getattr(b, "lamw", (0, 0))[1] or getattr(b, "gs_early", False)
    if not sz:
        from defend import rush_bank
        c = 2 if (thr or rush_bank(b, ct, r) > 0) else 0
    else:
        spk_n, r2_on, r2_off, off_spike, off_core = sz
        core = b.core_xy()
        if core is not None:
            W = b.W
            on = r - getattr(b, "tc_spk", -10 ** 6) <= off_spike
            rr = b.cfg["defense"]["rush_r2"]
            for t, (et, dr) in b.mem.eturrets.items():
                d2 = (t % W - core[0]) ** 2 + (t // W - core[1]) ** 2
                if et == EntityType.SPIKE:
                    if d2 <= r2_on or (on and d2 <= r2_off):
                        b.tc_spk = r
                elif (et == EntityType.SENTINEL or et == EntityType.GUNNER) and d2 <= rr:
                    b.tc_core = r
        if thr or r - getattr(b, "tc_core", -10 ** 6) <= off_core:
            c = 2
        elif r - getattr(b, "tc_spk", -10 ** 6) <= off_spike:
            c = 1
        else:
            c = 0
    old = getattr(b, "tc_c", 0)
    b.tc_r = r
    b.tc_c = c
    if c != old and b.cfg["debug"]["mark"]:
        print("rstar-cls b%s r%d c=%d->%d R*=%d ti=%d" % (getattr(b, "num", None), r, old, c,
                                                          _cls_r(b.cfg, c, ct.get_spike_cost()),
                                                          ct.get_global_resources()))
    return c


def _cls_r(cfg, c, sc):
    if c >= 2:
        return 2 * sc
    if c == 1:
        sz = cfg["lam"]["size"]
        return (sz[0] if sz else 2) * sc
    return 0


def b_threat_r(b, ct, r):
    """The threat R* a builder keeps (0 with no threat, from r990: a reserve unspent at r1000 is worth 0)."""
    if r >= 990:
        return 0
    return _cls_r(b.cfg, b_threat_cls(b, ct, r), ct.get_spike_cost())


def hold(u, ct, kind, cost):
    """lam.hold_all (v85): True when a spend of `cost` titanium that is not the threat's answer (a raid / siege / finish
    spike, sentinel or heal, a launcher, a cover mine or ring barrier, an attack on an enemy line, a raid spawn, an unspike
    away from my core) must wait: a threat is seen and the stock less this cost is below the threat R*. Answers (the
    counter-sentinel and rush spikes of defend, the duel / unspike spikes on the threatening spike, relinks and the core
    heals) do not ask. `u` is a builder (b_threat_r), the core (its LamState R*) or another unit (the core's threat bit
    in S_CTRL: two spikes). Marks "rstar-hold <kind> b<k> r<R> ti=<stock> R*=<kept> c=<class>" once per 10 rounds per
    kind per unit (debug.mark)."""
    cfg = u.cfg
    lc = cfg["lam"]
    ha = lc["hold_all"]
    if not ha or not lc["tier"] or (ha is not True and kind not in ha):
        return False
    r = ct.get_current_round()
    if r >= 990:
        return False
    sc = ct.get_spike_cost()
    if hasattr(u, "mem") and hasattr(u, "core_xy"):
        c = b_threat_cls(u, ct, r)
        R = _cls_r(cfg, c, sc)
    else:
        ls = getattr(u, "lam", None)
        if ls is not None and getattr(ls, "on", False):
            R = ls.rstar if ls.threat else getattr(ls, "spk_rstar", 0)
            c = 2 if ls.threat else (1 if R else 0)
        else:
            c = 2 if comms.unpack_lam(ct.read_store(comms.S_CTRL))[1] else 0
            R = _cls_r(cfg, c, sc)
    if R <= 0:
        return False
    ti = ct.get_global_resources()
    if ti - cost >= R:
        return False
    st = getattr(u, "stats", None)
    if isinstance(st, dict):
        st["rstar_hold_" + kind] = st.get("rstar_hold_" + kind, 0) + 1
    hm = getattr(u, "hold_mark", None)
    if hm is None:
        hm = {}
        try:
            u.hold_mark = hm
        except Exception:
            pass
    if cfg["debug"]["mark"] and r - hm.get(kind, -999) >= 10:
        hm[kind] = r
        print("rstar-hold %s b%s r%d ti=%d R*=%d c=%d" % (kind, getattr(u, "num", "c"), r, ti, R, c))
    return True


def b_starved(b, ct, r):
    """lam.starve (v81): True when this builder's seat is listed and its map memory holds fewer than N of my titanium
    harvesters: a task build then keeps no R* (with no titanium income the reserve only fills from the passive income
    while other spending empties it first). Mark "starve-build ..." once per 50 rounds per builder."""
    st = b.cfg["lam"]["starve"]
    if not st:
        return False
    n, cores = st
    if cores and b.core_xy() not in cores:
        return False
    if getattr(b, "starve_r", -1) != r:
        mem = b.mem
        b.starve_r = r
        b.starve_n = sum(1 for i in range(len(mem.bkind))
                         if mem.bkind[i] == K_HARV and mem.bteam[i] == 1 and mem.env[i] == ENV_TI)
    if b.starve_n >= n:
        return False
    if b.cfg["debug"]["mark"] and r - getattr(b, "starve_mark", -999) >= 50:
        b.starve_mark = r
        # v87: also the decision-log line + indicator dot (the dot is the server channel; stdout is local only)
        dl(b.cfg, ct, "econ.lambda", "starve", "hv=%d ti=%d" % (b.starve_n, ct.get_global_resources()), None, b)
        print("starve-build b%s r%d hv=%d ti=%d" % (getattr(b, "num", None), r, b.starve_n, ct.get_global_resources()))
    return True


def b_gated(b, kind, rho):
    """A builder's gate: True when use `kind` of value/price rho is below the published lambda level."""
    lc = b.cfg["lam"]
    if not lc["on"] or kind not in (lc["gate"] or ()):
        return False
    return rho < LEVELS[getattr(b, "lamw", (0, 0))[0]]


def watch_early(b, ct):
    """lam.rush_seen (v53): an enemy sentinel or gunner in this builder's memory up to round lam.rush_seen latches the
    threat (b.gs_early) for the rest of the game (b_reserve keeps the full R*)."""
    lim = b.cfg["lam"]["rush_seen"]
    if not lim or getattr(b, "gs_early", False):
        return
    r = ct.get_current_round()
    if r > lim:
        return
    W = b.W
    for t, (et, dr) in b.mem.eturrets.items():
        if et == EntityType.SENTINEL or et == EntityType.GUNNER:
            b.gs_early = True
            dl(b.cfg, ct, "econ.lambda", "rseen", "latch r=%d" % r, (t % W, t // W), b)
            if b.logon:
                b.ev("rush_seen latch at (%d,%d)" % (t % W, t // W))
            return


def b_rush_volt(b, ct, O):
    """lam.rush_volt (v53): True when this task build on ore tile O (a Voltium ore) keeps no R*: a threat is seen (the
    core's bit, or the lam.rush_seen latch) and ammo + 2 V < lam.volt_k (the counter-sentinel cannot be armed)."""
    lc = b.cfg["lam"]
    if not lc["rush_volt"] or b.mem.env[O] != ENV_VOLT:
        return False
    if not (getattr(b, "lamw", (0, 0))[1] or getattr(b, "gs_early", False)):
        return False
    return ct.get_global_ammo() + 2 * ct.get_global_voltium() < lc["volt_k"]
