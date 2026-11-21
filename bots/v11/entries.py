"""Entry settings of v11 (docs/selection-argument-2.md section 11 as amended in section 13). Every entry starts from V4D,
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
FIRST = plus(BASE, {"spawn": {"safe": True}, "salvo": {"reserve": True}})

REPORT = {"debug": {"report": True}}
LOG = {"debug": {"report": True, "log": True}}
# add-ons, one at a time on FIRST (section 13 "얹는 것": salvo.first4, home.replace, gate.reserve2)
FIRST4 = {"salvo": {"first4": True}}
REPLACE = {"home": {"replace": True}}
RESERVE2 = {"gate": {"reserve2": True}}

# the upload entry chosen by the main session (docs/decisions.md 2026-11-21, after the local checks): BASE + spawn.safe +
# gate.reserve2. salvo.reserve stays out: its behaviour scene did not appear (need_ti still rose 30/60 vs 32/61) and it cost
# expansion; salvo.first4 and home.replace stay add-ons.
SHIP = plus(BASE, {"spawn": {"safe": True}}, RESERVE2)
