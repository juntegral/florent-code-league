"""Decision marks (DL lines on stdout, indicator dots in local replays). Server replays keep neither (R-REP-01/02)."""
import sys

ON = True


def dl(ct, tag, *args):
    if not ON:
        return
    try:
        p = ct.get_position()
        sys.stdout.write("DL %d %d %s @%d,%d %s\n" % (ct.get_current_round(), ct.get_id(), tag, p.x, p.y,
                                                      " ".join(str(a) for a in args)))
    except Exception:
        pass


def dot(ct, pos, rgb):
    try:
        ct.draw_indicator_dot(pos, rgb[0], rgb[1], rgb[2])
    except Exception:
        pass


def line(ct, a, b, rgb):
    try:
        ct.draw_indicator_line(a, b, rgb[0], rgb[1], rgb[2])
    except Exception:
        pass
