"""Entry settings of v10 (docs/selection-argument-homecut.md section 7). Every entry starts from V4D, the overrides of
bots/v4d/main.py (the spike axis off), so an entry with no home-cut switch plays v4d (main_off.py, c_report_off.py).
main.py and c_report.py run the same settings (loop/mistakes.md row 10); c_report.py only adds the report lines."""

V4D = {"c3": {"narrow": False}, "spike": {"home_clear": False, "forward": False}}

# the first candidate (section 7 "켜는 순서"): home.sense + line.heal + line.rebuild + gate.reserve
FIRST = {"home": {"sense": True}, "line": {"heal": True, "rebuild": True}, "gate": {"reserve": True}}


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


REPORT = {"debug": {"report": True}}
SENSE = {"home": {"sense": True}}
DUEL = {"line": {"duel": True}}
RING = {"ring": {"hold": True}}
FLOW = {"gate": {"flow": True}}
