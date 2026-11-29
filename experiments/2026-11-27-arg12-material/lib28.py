"""Shared parsers and loaders of the arg12 material (standard library + tools/replay via common28). No game is played here."""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common28 as common  # noqa: E402  (chdir ROOT)

WORK = common.WORK28
RX = re.compile(r"^DL pkg3 (\S+) (?:(\S+) )?r(\d+) (c|b\d+@\d+) u(\d+) (-?\d+),(-?\d+) ?(.*)$")
RX1 = re.compile(r"^DL pkg3 (\S+) r(\d+) (c|b\d+@\d+) u(\d+) (-?\d+),(-?\d+) ?(.*)$")
GIVE = re.compile(r"^V3CLOG r=(\d+) give ore=\((\d+),(\d+)\) w=(\d+)")
DROP = re.compile(r"^DL task_drop (\S+) r(\d+) b(\d+)@")


def kvs(rest):
    out = {}
    for t in rest.split():
        if "=" in t:
            k, v = t.split("=", 1)
            out[k] = v
    return out


def dl(path, cut=None):
    """[(kind, round, who, uid, (x, y), kv, rest)] of the `DL pkg3` lines (kind = 'raid spike', 'turn', ...); cut: keep r < cut."""
    out = []
    for l in open(path, errors="replace"):
        if not l.startswith("DL pkg3 "):
            continue
        m = RX1.match(l.rstrip("\n"))
        if m and m.group(1) == "turn":
            kind, r, who, uid, x, y, rest = m.group(1), int(m.group(2)), m.group(3), int(m.group(4)), int(m.group(5)), int(m.group(6)), m.group(7)
        else:
            m = RX.match(l.rstrip("\n"))
            if not m:
                continue
            kind = m.group(1) + (" " + m.group(2) if m.group(2) else "")
            r, who, uid, x, y, rest = int(m.group(3)), m.group(4), int(m.group(5)), int(m.group(6)), int(m.group(7)), m.group(8)
        if cut is not None and r >= cut:
            continue
        out.append((kind, r, who, uid, (x, y), kvs(rest), rest))
    return out


def gives(path):
    """[(round, (x, y), worker n)] of the core's `V3CLOG give` lines."""
    out = []
    for l in open(path, errors="replace"):
        m = GIVE.match(l)
        if m:
            out.append((int(m.group(1)), (int(m.group(2)), int(m.group(3))), int(m.group(4))))
    return out


def drops(path):
    out = []
    for l in open(path, errors="replace"):
        m = DROP.match(l)
        if m:
            out.append((int(m.group(2)), int(m.group(3)), m.group(1)))
    return out


def runs():
    """{gid: runs/<gid>.json dict}"""
    out = {}
    for p in sorted(glob.glob(os.path.join(HERE, "runs", "*.json"))):
        r = json.load(open(p))
        out[r["gid"]] = r
    return out


def games():
    gs, ops = common.load28()
    return {g["gid"]: g for g in gs}


def wdir(gid):
    return os.path.join(WORK, gid)


def group(team):
    return "pinned" if team in common.PINNED else "others"


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None


def med(xs):
    xs = sorted(xs)
    n = len(xs)
    if not n:
        return None
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0


def table(header, rows):
    out = ["| " + " | ".join(str(h) for h in header) + " |", "|" + "---|" * len(header)]
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(out)
