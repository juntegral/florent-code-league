"""Entry settings of v14: see the v14 block at the end (docs/selection-argument-7.md). v13 docstring follows.
Entry settings of v13 (docs/selection-argument-5.md section 11 as amended in 13.2-13.3). SHIP is v12's SHIP2 (the v12 upload
entry: v11 SHIP + turret.hold + line.duel2, docs/decisions.md 2026-11-22 05:xx). FIRST = SHIP + chain.avoid (with
chain.duel_pay, the O7 rule of the amended chain.avoid) + line.duel3 (built: the O1 count passed,
experiments/2026-11-22-v13-local/o1_count.txt); the add-ons go one at a time on FIRST (CLOCK = gate.clock, CORNERS =
ring.corners). Every new switch off = SHIP (main_base.py, c_report_base.py). main.py and c_report.py run FIRST.

v12's docstring follows (the names below it are kept so that SHIP is built exactly as in v12).
Entry settings of v12 (docs/selection-argument-3.md section 11, pre-registered at 5dd2a13, amended in 13.2 at 56b4998).
SHIP is v11's upload entry unchanged (bots/v11/entries.py SHIP); FIRST = SHIP + turret.verify + turret.hold + line.duel2
(13.2 G7); the add-ons go one at a time on FIRST (RECALL = gate.recall, HOLD2 = ring.hold2). Every new switch off = SHIP (main_base.py,
c_report_base.py). main.py and c_report.py run FIRST (loop/mistakes.md row 10).

v11's docstring follows (the names below it are kept so that SHIP is built exactly as in v11).
Entry settings of v11 (docs/selection-argument-2.md section 11 as amended in section 13). Every entry starts from V4D,
the overrides of bots/v4d/main.py (the spike axis off). BASE is v10's first candidate less gate.reserve (home.sense +
line.heal + line.rebuild); FIRST, the first candidate of v11, is BASE + spawn.safe + salvo.reserve. Every new switch off = BASE
(main_base.py, c_report_base.py). main.py and c_report.py run the same settings (loop/mistakes.md row 10); c_report.py
only adds the report lines. The add-ons go one at a time on top of FIRST (c_report_<name>.py)."""

V4D = {"c3": {"narrow": False}, "spike": {"home_clear": False, "forward": False}}


def plus(*parts):
    """Deep merge of setting dicts, later ones win."""
    out = {}
    for p in parts:
        for k, v in p.items():
            if isinstance(v, dict) and isinstance(out.get(k), dict):
                out[k] = plus(out[k], v)
            elif isinstance(v, dict):
                out[k] = plus(v)
            else:
                out[k] = v
    return out


# the base (section 11 "바탕"): v10's first candidate less gate.reserve
BASE = plus(V4D, {"home": {"sense": True}, "line": {"heal": True, "rebuild": True}})
# the first candidate (section 13 "고친 1차 후보"): spawn.safe + salvo.reserve (amended form)
V11FIRST = plus(BASE, {"spawn": {"safe": True}, "salvo": {"reserve": True}})   # v11's first candidate (not used in v12)

REPORT = {"debug": {"report": True}}
MARK = {"debug": {"mark": True}}      # switch fire markers (mark.py); on in the upload-facing entries, off in the base ones
LOG = {"debug": {"report": True, "log": True}}
DEFX = {"debug": {"defx": True}}       # v12 diagnosis 1 events (bots/v12/defend.py docstring), with LOG only
# add-ons, one at a time on FIRST (section 13 "얹는 것": salvo.first4, home.replace, gate.reserve2)
FIRST4 = {"salvo": {"first4": True}}
REPLACE = {"home": {"replace": True}}
RESERVE2 = {"gate": {"reserve2": True}}

# the upload entry chosen by the main session (docs/decisions.md 2026-11-21, after the local checks): BASE + spawn.safe +
# gate.reserve2. salvo.reserve stays out: its behaviour scene did not appear (need_ti still rose 30/60 vs 32/61) and it cost
# expansion; salvo.first4 and home.replace stay add-ons.
SHIP = plus(BASE, {"spawn": {"safe": True}}, RESERVE2)

# v12 (docs/selection-argument-3.md 11, amended in 13.2 G7): the first candidate is SHIP + turret.verify + turret.hold +
# line.duel2 (each its own switch: diagnosis 2's registered rule said build line.duel2, experiments/2026-11-21-v12-local/
# diag2.txt); gate.recall and ring.hold2 are add-ons on it
DUEL2 = {"line": {"duel2": True}}
FIRST = plus(SHIP, {"turret": {"verify": True, "hold": True}}, DUEL2)
# the upload candidate after the local verdict (docs/decisions.md 2026-11-22 04:1x, af21cc0): turret.verify withdrawn
# (behaviour scene missed, economy-collapse loop), turret.hold and line.duel2 kept. main.py and c_report.py run SHIP2;
# FIRST stays as a named entry (main_first.py, c_report_first.py) for the record
SHIP2 = plus(SHIP, {"turret": {"hold": True}}, DUEL2)
RECALL = {"gate": {"recall": True}}
HOLD2 = {"ring": {"hold2": True}}

# v13 (docs/selection-argument-5.md 11, 13.2-13.3): the base is v12's upload entry
V11SHIP = SHIP
V12FIRST = FIRST
V12SHIP2 = SHIP2
SHIP = V12SHIP2
AVOID = {"chain": {"avoid": True, "duel_pay": True}}
DUEL3 = {"line": {"duel3": True}}
FIRST = plus(SHIP, AVOID, DUEL3)
CLOCK = {"gate": {"clock": True}}
CORNERS = {"ring": {"corners": True}}
# v13 add-on (docs/selection-argument-6.md 11, 13.2-13.3): raid.dry on top of FIRST (main_raid.py, c_report_raid.py),
# raid.keep on top of that (main_raidkeep.py); not in main.py
RAID = {"raid": {"dry": True}}
KEEP = {"raid": {"keep": True}}

# upload entry chosen by the main session (docs/decisions.md 2026-11-22 07:xx): v12 SHIP2 + line.duel3 only;
# chain.avoid withdrawn (local economy starvation against healed spike rings), raid.dry fails its own build-up rule
SHIP3 = plus(SHIP, DUEL3)

# v14 (docs/selection-argument-7.md 5, 11 as amended in 13.2 O3, O11 and 13.3): the base is v13's upload entry SHIP3;
# the bundles are named in posture.py. Arm A = SHIP3 + claim.first + claim.contest (main.py, c_report.py, main_armA.py,
# c_report_armA.py); arm C = SHIP3 + tidef2 (main_armC.py, c_report_armC.py). Every new switch off = SHIP3 (main_base.py).
from posture import CLAIM, TIDEF2  # noqa: E402

V13SHIP3 = SHIP3
SHIP = V13SHIP3
FIRSTONLY = {"claim": {"first": True}}      # claim.first alone (local behaviour scenes only)
ARMA = plus(SHIP, CLAIM)
ARMC = plus(SHIP, TIDEF2)
