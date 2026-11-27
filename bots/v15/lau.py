"""nav.launcher (package 3 part C3: docs/selection-argument-12.md 3.3, 12.4, 12.10 C3-1..C3-6; docs/build-pkg3-2026-11-27.md),
the builder side: the `lau known` line after a danger rebuild, the walk verdict lines, the stand filter and the step-off at
the start of a turn. Rule facts: a Launcher picks a builder up from its 8 neighbours only, not from Chebyshev 2, and a
launcher spawned after the bot picks it up in the round the bot walks in (R-LAU-05, P45); it throws to any bot-passable tile
in r2 26 (R-LAU-02) and a builder thrown onto its team's mine dies (R-MIN-06); a launcher does not run in the round it is
built and an older bot beside it can step off before its first turn (R-LAU-06, P46). MapMem.lau_adj holds the 8 neighbours
of every known enemy launcher (empty when the switch is off or on economy maps), so every function here is a no-op then."""
from mapmem import DIRS, DX, DY
from run_dlog import dl, p3


def _xy(W, t):
    return (t % W, t // W)


def known_dl(b, ct):
    """After MapMem.rebuild_danger: one `lau known` line (and dot) per launcher that entered lau_adj for the first time
    (the identity check's split point, 12.10 S2)."""
    mem = b.mem
    if not mem.lau_new:
        return
    for t in mem.lau_new:
        p3(b.cfg, ct, b, "lau known", _xy(b.W, t), "")
        dl(b.cfg, ct, "nav.launcher", "known", "known", _xy(b.W, t), b)
    mem.lau_new = []


def walk_dl(b, ct, br):
    """After nav.walk_bfs in Builder.go_inner: the launcher verdict of that walk (mem.lau_last). `lau avoid` once per
    launcher (the walk left its neighbours out), `lau forced` per new (launcher, branch, round) (a mandatory branch walks
    beside it: no other walk), `lau refuse` once per (launcher, branch) (an optional branch got no walk)."""
    mem = b.mem
    lv = mem.lau_last
    if lv is None:
        return
    kind, t = lv
    lt = mem.lau_of.get(t, t)
    W = b.W
    rest = "l=(%d,%d) br=%s" % (lt % W, lt // W, br)
    if kind == "avoid":
        if lt not in b.lau_avoided:
            b.lau_avoided.add(lt)
            p3(b.cfg, ct, b, "lau avoid", _xy(W, t), rest)
            dl(b.cfg, ct, "nav.launcher", "avoid", br or "-", _xy(W, t), b)
    elif kind == "forced":
        k = (lt, br, ct.get_current_round())
        if k != b.lau_forced_last:
            b.lau_forced_last = k
            p3(b.cfg, ct, b, "lau forced", _xy(W, t), rest)
            dl(b.cfg, ct, "nav.launcher", "forced", br or "-", _xy(W, t), b)
    elif kind == "refuse":
        k = (lt, br)
        if k not in b.lau_refused:
            b.lau_refused.add(k)
            p3(b.cfg, ct, b, "lau refuse", _xy(W, t), rest)


def drop(b, ct, tiles):
    """The stand filter (Builder.narrow, C3-5): the stand tiles off every known enemy launcher's neighbours. When it
    leaves none, none is used (the job is not done from there: the caller's own nostand / nopath / bad spot). One
    `lau stand_drop` line per (first tile of the set, emptied or not) and builder."""
    la = b.mem.lau_adj
    out = set(v for v in tiles if v not in la)
    if len(out) != len(tiles):
        k = (min(tiles), not out)
        if k not in b.lau_sd:
            b.lau_sd.add(k)
            t = min(v for v in tiles if v in la)
            lt = b.mem.lau_of.get(t, t)
            p3(b.cfg, ct, b, "lau stand_drop", _xy(b.W, t), "l=(%d,%d) n=%d left=%d br=%s" % (
                lt % b.W, lt // b.W, len(tiles), len(out), b.branch_now))
            dl(b.cfg, ct, "nav.launcher", "stand_drop", "left%d" % len(out), _xy(b.W, t), b)
    return out


def stepoff(b, ct, r):
    """C3-6: at the start of my turn (after the sense and the danger rebuild, before the chain), on a launcher-adjacent
    tile I step to an orthogonal neighbour off every launcher's neighbours and off found mines, whose mine check
    (Builder.step_safe) answers "ok"; the lowest path danger first, then the DIRS order. True when I stepped (the turn
    is used: Builder.turn ends it). None found: `lau noexit` and the chain goes on. Exceptions: False."""
    mem = b.mem
    la = mem.lau_adj
    try:
        pos = ct.get_position()
        W = b.W
        i = pos.y * W + pos.x
        if i not in la:
            return False
        lt = mem.lau_of.get(i, i)
        cand = []
        for k in range(4):
            x = pos.x + DX[k]
            y = pos.y + DY[k]
            if not (0 <= x < W and 0 <= y < b.H):
                continue
            j = y * W + x
            if j in la or j in mem.mines:
                continue
            dg = mem.danger[j] if mem.danger is not None else 0
            cand.append((dg, k, j))
        cand.sort()
        why = "none"
        for dg, k, j in cand:
            if not ct.can_move(DIRS[k]):
                why = "move"
                continue
            sf = b.step_safe(ct, j)
            if sf == "ok":
                ct.move(DIRS[k])
                b.did = True
                b.path = None
                p3(b.cfg, ct, b, "lau stepoff", (pos.x, pos.y), "l=(%d,%d) to=(%d,%d)" % (lt % W, lt // W, j % W, j // W))
                dl(b.cfg, ct, "nav.launcher", "stepoff", "stepoff", (pos.x, pos.y), b)
                return True
            why = sf
            if b.did:
                break           # step_safe hit a mine (clearing): my action is spent
        p3(b.cfg, ct, b, "lau noexit", (pos.x, pos.y), "l=(%d,%d) why=%s cand=%d" % (lt % W, lt // W, why, len(cand)))
        return False
    except Exception:
        return False
