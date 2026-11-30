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
    if b_starved(b, ct, r):
        return 0
    tl = b.cfg["tl"]["plan"]
    if tl and getattr(b, "tl_bit", 0) and not getattr(b, "rd", None) and \
            ct.get_global_ammo() + 2 * ct.get_global_voltium() >= tl[1]:
        # tl.plan (v69): the plan is on and the finishing sentinel's ammo is there: a task build leaves its price
        return max(reserve(b.cfg, r, threat, ct.get_spike_cost()), ct.get_sentinel_cost() + tl[3])
    if relink and not threat and b.cfg["lam"]["relink"]:
        return 0
    return reserve(b.cfg, r, threat, ct.get_spike_cost())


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
