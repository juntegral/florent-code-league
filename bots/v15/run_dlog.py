"""Decision log (docs/architecture-v15.md 4.2, 12 item 2), in place of v14's mark.py. With debug.mark on, the moment a
non-base method (or a switched-on step) changes what a unit does, the unit
  - prints ONE stdout line   DL <decision> <method> r<round> <unit> u<id> <x>,<y> <chosen>
    (<unit>: c = core, b<worker number>@<birth round> = builder (b?@r when the number is not known yet), t = turret);
  - draws ONE indicator dot  ct.draw_indicator_dot(Position(x, y), r, g, b) at that tile, the colour being
    params.DL_COLOURS[(decision, method)].
Why both: local replays keep stdout, server replays do not (R-REP-01, docs/decisions.md 2026-11-22 17:4x); the dot is
the server channel (doc:185, doc:1466). Whether server replays keep dots is unverified. tools/replay/dl_decode.py reads
both back from a replay.
Caps (review F14), counted per unit id whatever the process layout: DL_CAP_METHOD lines per (decision, method), then one
`... capped` line and nothing more for that pair; DL_CAP_UNIT lines per unit, then one `DL dl total ... capped` line;
DL_CAP_IND indicators (dots and lines) per unit. Nothing is formatted before the flag is checked, and the log never
raises (the old mark.py guard)."""
import sys

from fcode import EntityType, Position

from params import DL_CAP_IND, DL_CAP_METHOD, DL_CAP_UNIT, DL_COLOURS

_N = {}   # (unit id, decision, method) -> lines; unit id -> lines; ("ind", unit id) -> indicators. The one mutable
          # module global the v15 layers allow (architecture 9 risk 6).


def _who(ct, unit):
    if unit is not None:
        n = unit.num
        return "b%s@%d" % ("?" if n is None else n, unit.start_round)
    return "c" if ct.get_entity_type() == EntityType.CORE else "t"


def dl(cfg, ct, decision, method, chosen, xy=None, unit=None):
    """unit: the Builder (for its number and birth round); None for the core and turrets."""
    try:
        if not cfg["debug"]["mark"]:
            return
        uid = ct.get_id()
        k = (uid, decision, method)
        n = _N.get(k, 0)
        if n > DL_CAP_METHOD:
            return
        tot = _N.get(uid, 0)
        if tot > DL_CAP_UNIT:
            return
        _N[k] = n + 1
        _N[uid] = tot + 1
        if xy is None:
            p = ct.get_position()
            xy = (p.x, p.y)
        head = "DL %s %s r%d %s u%d %d,%d " % (decision, method, ct.get_current_round(), _who(ct, unit), uid, xy[0], xy[1])
        if tot == DL_CAP_UNIT:
            print("DL dl total" + head[len("DL %s %s" % (decision, method)):] + "capped")
            return
        if n == DL_CAP_METHOD:
            print(head + "capped")
            return
        print(head + chosen)
        ki = ("ind", uid)
        m = _N.get(ki, 0)
        if m < DL_CAP_IND:
            _N[ki] = m + 1
            c = DL_COLOURS[(decision, method)]
            ct.draw_indicator_dot(Position(xy[0], xy[1]), c[0], c[1], c[2])
    except Exception:
        pass


def p3(cfg, ct, unit, what, xy, rest=""):
    """Package 3 (docs/selection-argument-12.md 12.10, 13): with debug.log on, one stderr line
        DL pkg3 <what> r<round> <unit> u<id> <x>,<y> <rest>
    (<unit> as dl(): c = core, b<num>@<birth> = builder). The counting copies (c_log_pkg3*) read it; nothing reads it for a
    decision and it never raises."""
    try:
        if not cfg["debug"]["log"]:
            return
        if xy is None:
            p = ct.get_position()
            xy = (p.x, p.y)
        print("DL pkg3 %s r%d %s u%d %d,%d %s" % (what, ct.get_current_round(), _who(ct, unit), ct.get_id(), xy[0], xy[1],
                                                  rest), file=sys.stderr)
    except Exception:
        pass


def p4(cfg, ct, unit, what, xy, rest=""):
    """Package 4 (docs/selection-argument-13.md 12.10 9, 14.2): with debug.log on, one stderr line
        DL pkg4 <what> r<round> <unit> u<id> <x>,<y> <rest>
    the form of p3. The counting copies (c_log_pkg4*) read it; nothing reads it for a decision and it never raises."""
    try:
        if not cfg["debug"]["log"]:
            return
        if xy is None:
            p = ct.get_position()
            xy = (p.x, p.y)
        print("DL pkg4 %s r%d %s u%d %d,%d %s" % (what, ct.get_current_round(), _who(ct, unit), ct.get_id(), xy[0], xy[1],
                                                  rest), file=sys.stderr)
    except Exception:
        pass
