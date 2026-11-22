"""Development only (experiments/2026-11-22-switch-diag): prints one stderr line whenever turret.hold withholds a shot
(the only place where turret.hold changes what a gunner does). It wraps turret.hold_ok and returns its value unchanged."""
import sys

import turret

_orig = turret.hold_ok


def _wrapped(ct, st, t, et):
    res = _orig(ct, st, t, et)
    if not res:
        h = getattr(st, "hold", None) or {}
        new = h.get("stop") == ct.get_current_round()
        try:
            p = ct.get_position()
            print("V3HOLD r=%d id=%d at=(%d,%d) tile=%s et=%s %s" % (ct.get_current_round(), ct.get_id(), p.x, p.y, t, et,
                                                                    "stop" if new else "keep"), file=sys.stderr)
        except Exception:
            pass
    return res


turret.hold_ok = _wrapped
