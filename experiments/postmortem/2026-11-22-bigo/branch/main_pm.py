"""Postmortem branch entry (never submitted). Runs as the main.py of a scratch copy of bots/v13 (pm_branch.py makes the
copy; bots/ is not edited). Up to round PM_FROM it is exactly the v13 upload entry SHIP3 (bots/v13/main.py); from
PM_FROM + 1 the alternative PM_ALT is on; at PM_STOP + 1 the core resigns (window over; unset = play to the end).

Alternatives (docs/postmortem-method.md step 5; each from a card method or a scouted move, see the game notes):
  none       SHIP3 unchanged (the baseline; must reproduce the server game up to PM_FROM + H)
  ctl        same as none, run in the worker pool beside the alternatives: the noise of a branch (our bot reads its
             CPU time, config cpu.soft_us, so a run under load can differ from the baseline without any alternative)
  nmax       n_open = n_max on a combat map: the builder target there is n_open (core_unit.target_builders, cached at
             core_unit.py:30-31, so the core's attribute is set too);
             here it is our own cap n_max (config.py: n_max <= 7 by the 3-bit worker numbers), not the opponent's count.
             Card: I6 received material on H1 (the tie is measured in unit turns), I8 H1/H6, ECONOMY-MAP G8.
  replace    home.replace = True: the builders an attacker pins add to the builder target (an existing v11 method,
             docs/selection-argument-2.md 5.3). Same cards as nmax, but tied to the pins.
  noheal     line.heal = False: a line tile under a builder's attack is not healed (one builder turn and 1 Ti a round,
             R-HEAL-01); it dies and line.rebuild remakes it (3 Ti, R-BLD rules). Card: I6 H6 (answer up to the cheapest
             means that restores the flow), G8.
  spikebot   a builder of ours that stands orthogonally next to one of our chain tiles while an enemy builder is on a
             tile Chebyshev-adjacent to that chain tile builds one spike on an empty tile orthogonally adjacent to itself
             and Chebyshev-adjacent to the enemy builder, when it can (once per enemy builder). A spike hits the enemy
             bot on each of its 8 neighbours for 12 every 4 rounds, no ammo (R-SPK-01, R-SPK-03, doc:1119); a builder has
             40 HP (doc:1700). Scouted move: experiments/scout/2026-11-22-S2/summary.md candidate B; card I6 (strike
             the cutting unit), S1p M2.
  tifirst    volt.first = False: open ores are taken titanium first (core_unit.key), so the nearest titanium ore is
             not left open while the first builder goes to Voltium. Card: I8 H1 (the first to place holds the tile),
             ECONOMY-MAP G3 (when to open the second resource).
  claimfirst econ.build_order = "claim_first": the harvester is built before its conveyors (builder.plan), so the ore
             is held from the start. A harvester with no receiver loses nothing and gives its first stack the round a
             receiver appears (R-HAR-03); an enemy cannot build on a tile holding a building (R-BLD-04). Card: I8 H1, H4
             (a preemption that is a building we need anyway costs only the advance).
  pulseall   late.pulse_keep_ti = -10**6: from late.pulse_from the pulse runs on all idle stock instead of only when the
             stock carries a run to the end (core_unit.control). Stored titanium counts 0 in the first tiebreak
             (R-TIE-01). Card: ECONOMY-MAP G7, E3 corollary 1e (end capital worth w = 0).
  nopulse    eco_mode.pulse = False (the won pair, oresund): no pulse on an economy map, to measure what the pulse of the
             idle stock gave (G7).
  log        (combined with another, e.g. pulseall+log) the bot's event log from round 0, read from the replay.
  nmax+spikebot, nmax+noheal  both."""
import os

from fcode import EntityType, Position

from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

ALT = os.environ.get("PM_ALT", "none")
FROM = int(os.environ.get("PM_FROM", "-1"))
STOP = int(os.environ.get("PM_STOP", "100000"))
CFG = merged(plus(SHIP3))
SETS = {
    "none": [],
    "ctl": [],
    "nmax": [("bots", "n_open", CFG["bots"]["n_max"])],
    "replace": [("home", "replace", True)],
    "noheal": [("line", "heal", False)],
    "spikebot": [],
    "tifirst": [("volt", "first", False)],
    "claimfirst": [("econ", "build_order", "claim_first")],
    "log": [],
    "nopulse": [("eco_mode", "pulse", False)],
    "pulseall": [("late", "pulse_keep_ti", -10 ** 6)],
}
PARTS = ALT.split("+")
if "log" in PARTS:
    # the event log of bots/v13 (entries.LOG) from round 0, to read why a branch did what it did; it only prints (to the
    # replay's bot output), but printing costs CPU time, which the bot reads (cpu.soft_us)
    CFG["debug"]["report"] = True
    CFG["debug"]["log"] = True
_Base = make_player(CFG)
_done = [False]
_spiked = set()
N8 = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
N4 = [(0, -1), (1, 0), (0, 1), (-1, 0)]
CHAIN = (EntityType.CONVEYOR, EntityType.SPLITTER, EntityType.HARVESTER)


def spikebot(ct):
    """The spikebot move for one builder this round; True when it built (the turn is used)."""
    me = ct.get_team()
    p = ct.get_position()
    if ct.get_global_resources() < ct.get_spike_cost() + 20:
        return False
    foes = []
    for u in ct.get_nearby_units():
        if ct.get_team(u) != me and ct.get_entity_type(u) == EntityType.BUILDER_BOT and u not in _spiked:
            foes.append((u, ct.get_position(u)))
    if not foes:
        return False
    # my chain tiles orthogonally next to me
    mine = []
    for dx, dy in N4:
        q = Position(p.x + dx, p.y + dy)
        b = ct.get_tile_building_id(q)
        if b is not None and ct.get_team(b) == me and ct.get_entity_type(b) in CHAIN:
            mine.append(q)
    for u, e in foes:
        if not any(max(abs(e.x - q.x), abs(e.y - q.y)) <= 1 for q in mine):
            continue
        for dx, dy in N4:
            t = Position(p.x + dx, p.y + dy)
            if max(abs(t.x - e.x), abs(t.y - e.y)) != 1:
                continue
            try:
                if ct.can_build_spike(t):
                    ct.build_spike(t)
                    _spiked.add(u)
                    print("PM_SPIKEBOT r%d at (%d,%d) for enemy builder %d at (%d,%d)" % (
                        ct.get_current_round(), t.x, t.y, u, e.x, e.y))
                    return True
            except Exception:
                return False
    return False


class Player(_Base):
    """SHIP3 with one alternative turned on after round FROM."""

    def run(self, ct):
        r = ct.get_current_round()
        if r > FROM and not _done[0]:
            for part in PARTS:
                for sec, key, val in SETS[part]:
                    CFG[sec][key] = val
            _done[0] = True
        if r > STOP:
            try:
                if ct.get_entity_type() == EntityType.CORE:
                    ct.resign("postmortem window over")
            except Exception:
                pass
            return
        if r > FROM and "nmax" in PARTS and self.kind == "core" and getattr(self.unit, "eco", True) is False:
            u = self.unit                       # CoreUnit caches n_open at init (core_unit.py:30)
            if u.n_open < u.n_max:
                u.n_open = u.n_max
        if r > FROM and "spikebot" in PARTS:
            try:
                if ct.get_entity_type() == EntityType.BUILDER_BOT and spikebot(ct):
                    return
            except Exception:
                pass
        return _Base.run(self, ct)
