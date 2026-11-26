"""Entry settings of v15: small named params sets (docs/architecture-v15.md 5). Each set is a flat dict
{"<section>.<key>": value} over the params defaults, which are v13 SHIP3's values; an entry file builds its player with
make_player(params.as_cfg(<set>, <set>, ...)), later sets winning. bots/v14/entries.py layered DEFAULT (all off) -> V4D
-> BASE -> SHIP -> SHIP2 -> SHIP3; that history is in the 출처 lines of params.py. Every set below gives, through as_cfg,
the same nested dict as the bots/v14 set of the same name through config.merged(plus(...))
(experiments/2026-11-22-v15-step12/params_eq.py).

  SHIP3 / SHIP   v13's upload entry (v12 SHIP2 + line.duel3) = the defaults: main_base.py, c_report_base.py, c_log_base.py
  SHIP3D         SHIP3 with deterministic seeding (rng.seed spawn, rng.yield tile; architecture 6): the base of the
                 switches judged from now on (experiments/2026-11-25-v15-step45): main_ship3d.py, c_report_ship3d.py
  ARMA           arm A = SHIP3 + claim.first + claim.contest (docs/selection-argument-7.md 4.5, 13.3): main.py, main_armA.py
  ARMC           arm C = SHIP3 + tidef2 (posture.py; argument 7 13.2 O11, 13.3): main_armC.py
  FIRSTONLY      claim.first alone (local behaviour scenes only)
  REPORT, LOG, MARK, DEFX   the debug sets: MARK (the decision log, run_dlog.py) is on in the upload-facing entries and
                 off in the base references (main_base, c_report_base, c_log_base, ref_A, ref_C)
The add-ons of earlier arguments (all off in SHIP3) are kept as sets so that an entry can still turn one on."""
from posture import CLAIM, TIDEF2, SHIP3  # noqa: F401

SHIP = SHIP3
SHIP3D = {"rng.seed": "spawn", "rng.yield": "tile"}
# the hypotheses of 2026-11-25 (docs/hypotheses-2026-11-25.md top 6), each a switch off in SHIP3D, on in its own entry
# (main_ship3d_<name>.py = SHIP3D + the set + MARK; experiments/2026-11-25-hyp-build)
HOLD = {"line.hold": True}                       # C1: heal and hold a spiked harvester (dec_line)
HOLDN = {"line.hold": "chain"}                   # C1n: C1, only while the harvester's line to the core is clear
RING = {"chain.ring": True}                      # B1+E4: cover the first harvester's 8-tile ring (dec_claim)
SENTINEL = {"defense.sentinel_first": True}      # A4+C5: the core's sentinel first, answered off its line (defend)
RISK = {"chain.path": "risk"}                    # A2: the chain path pays for spike reach (dec_claim, nav.chain_risk)
FOLD = {"strike.depart": "fold"}                 # E3+A3: fold the strike preparation while our economy test fails
RELAY_SHADOW = {"line.relay": "shadow"}          # R3 shadow: log what R3 would do, no action (dec_line.relay_eval)
RELAY = {"line.relay": True}                     # R3: lay the lost bundle back on the old path (dec_line.relay_site)
# the arms built on v20 (2026-11-25, docs/build-b1e3fix-2026-11-25.md): v20 = SHIP3D + HOLDN + MARK is the live version, so a
# new arm is BASE20 plus one switch (main_ship3d_<name>20.py = the set + MARK)
BASE20 = dict(SHIP3D, **HOLDN)
RING20 = dict(BASE20, **RING)                    # B1 fixed: the ring on the team's first titanium plan only (dec_claim)
FOLD20 = dict(BASE20, **FOLD)                    # E3 fixed: exit at once, standing harvesters counted, base store (dec_strike)
RELAY20 = dict(BASE20, **RELAY)                  # R3 acting (dec_line.relay_site)
# the state-slot build (2026-11-26, docs/build-stateslot-2026-11-26.md): the builder's state slot and commit_step change
# nothing; with debug.log on, a builder prints one stderr line `DL task_drop ...` per task end (Builder.task_drop_dl).
# TASKLOG20 = v20 + debug.log: diagnosis only (main_ship3d_tasklog20.py), never an upload entry
TASKLOG = {"debug.log": True}
TASKLOG20 = dict(BASE20, **TASKLOG)
ARMA = dict(CLAIM)
ARMC = dict(TIDEF2)
FIRSTONLY = {"claim.first": True}

REPORT = {"debug.report": True}
MARK = {"debug.mark": True}
LOG = {"debug.report": True, "debug.log": True}
DEFX = {"debug.defx": True}

# add-ons of earlier arguments, each off in SHIP3 (params.py 출처 lines say why each stayed out)
FIRST4 = {"salvo.first4": True}
REPLACE = {"home.replace": True}
RECALL = {"gate.recall": True}
HOLD2 = {"ring.hold2": True}
AVOID = {"chain.avoid": True, "chain.duel_pay": True}
CLOCK = {"gate.clock": True}
CORNERS = {"ring.corners": True}
RAID = {"raid.dry": True}
KEEP = {"raid.keep": True}
VERIFY = {"turret.verify": True}
SALVO_RESERVE = {"salvo.reserve": True}
# the diagnosis "duel2 off" arm (bots/v13/c_log_noduel2.py), by its v14 name: params.as_cfg lays it on as
# in_vision = v10, out_vision = clocked, guard = on (architecture 1.3 as corrected in 12 F8; the placebo check's "off")
NODUEL2 = {"line.duel2": False}
# diagnosis only, never the default (architecture 12 F8): the clean "no duel in the core's vision": no in-vision duel, no
# guard step, the out-of-vision duel as in SHIP3
DUEL_CLEAN_OFF = {"line.duel.in_vision": "off", "line.duel.guard": False, "line.duel.out_vision": "clocked"}
