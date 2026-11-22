"""Switch fire markers (docs/change-process.md "스위치 작동 확인"). With debug.mark on, a switch prints ONE stdout line at the
moment it changes what a unit does:  SW <switch> r<round> u<unit id> <x>,<y> <what>
The line is a locator for the replay (stdout is kept in the replay, decode.py emits it as a "stdout" event; the decoder keeps
at most 200 per game), nothing reads it back. At most CAP lines per switch and process, then one "SW <switch> capped" line.
A marker never raises."""

CAP = 25
_N = {}


def mark(cfg, ct, sw, what, xy=None):
    try:
        if not cfg["debug"]["mark"]:
            return
        n = _N.get(sw, 0)
        if n > CAP:
            return
        _N[sw] = n + 1
        if n == CAP:
            print("SW %s capped" % sw)
            return
        if xy is None:
            p = ct.get_position()
            xy = (p.x, p.y)
        print("SW %s r%d u%d %d,%d %s" % (sw, ct.get_current_round(), ct.get_id(), xy[0], xy[1], what))
    except Exception:
        pass
