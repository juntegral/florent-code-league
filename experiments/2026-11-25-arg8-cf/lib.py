"""Helpers for the arg8 cf measurements: V3LOG parsing, spike knowledge approximation, hold arithmetic (copied from bots/v15)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scene import *  # noqa

SPIKE_DMG, SPIKE_RELOAD, HEAL_HP = 12, 4, 4
VIS_R2_BUILDER, VIS_R2_CORE = 20, 36
RX = {
    "take": re.compile(r"ld hold take \((\d+),(\d+)\) m=(\d+) hp=(\d+)"),
    "release": re.compile(r"ld release \((\d+),(\d+)\) (.*)"),
    "plan": re.compile(r"plan ore=\((\d+),(\d+)\) mode=(\S+) jobs=(\[.*\])"),
    "ringdiag": re.compile(r"ringdiag (\S+) (.*)"),
    "detour": re.compile(r"risk detour ore=\((\d+),(\d+)\) len (\d+) -> (\d+) reach (\d+) -> (\d+) lim (\d+)"),
}


def parse_log(path):
    """list of dicts {r, id, num, pos, ev: str} per V3LOG line, plus parsed events [(r, id, kind, groups)]."""
    out = []
    for ln in open(path, errors="replace"):
        m = re.match(r"V3LOG r=(\d+) id=(\d+) num=(\S+) pos=\((\d+),(\d+)\) (.*)", ln.rstrip("\n"))
        if not m:
            continue
        r, i = int(m.group(1)), int(m.group(2))
        for part in m.group(6).split("; "):
            for k, rx in RX.items():
                mm = rx.search(part)
                if mm:
                    out.append((r, i, k, mm.groups()))
    return out


def hold_in_time(hp, mx, m, n_e):
    """bots/v15/dec_line.py hold_in_time, verbatim arithmetic."""
    for t in range(0, m + SPIKE_RELOAD + 1):
        if t >= 1 and (t - 1) % SPIKE_RELOAD == 0:
            hp -= n_e * SPIKE_DMG
            if hp <= 0:
                return False
        if t >= m:
            hp = min(mx, hp + HEAL_HP)
    return True


def vis_units(g, t, team):
    """(x, y, r2) of our units that see at the end of turn t: builders (r2 20) and the core (36)."""
    out = []
    for i, s in at(g, t).items():
        if s[4] != team:
            continue
        if s[0] == "builder_bot":
            out.append((s[1], s[2], VIS_R2_BUILDER, 0))
        elif s[0] == "core":
            out.append((s[1], s[2], VIS_R2_CORE, 1))
    return out


def seen_by(g, t, team, xy):
    for (x, y, r2, core) in vis_units(g, t, team):
        if core:       # 2x2: nearest of its four tiles
            d = min((xy[0] - (x + dx)) ** 2 + (xy[1] - (y + dy)) ** 2 for dx in (0, 1) for dy in (0, 1))
        else:
            d = (xy[0] - x) ** 2 + (xy[1] - y) ** 2
        if d <= r2:
            return True
    return False


def first_seen(g, sid, team):
    """first turn t (>= birth) at the end of which spike sid is alive and within the vision of one of our units; None."""
    b = g.born[sid]
    d = g.died.get(sid, g.n)
    xy = (b[2], b[3])
    for t in range(max(b[0], 0), min(d, g.n)):
        if seen_by(g, t, team, xy):
            return t
    return None


def spikes_near(g, r, xy, team_enemy, rad=1):
    """ids of enemy spikes alive at the end of turn r within Chebyshev rad of xy (not on xy)."""
    return [i for i, s in at(g, r).items() if s[0] == "spike" and s[4] == team_enemy and (s[1], s[2]) != xy and cheb((s[1], s[2]), xy) <= rad]


def known_at(g, sid, r, team, cache):
    """approximation of 'the spike is known to us in turn r': first seen (turn <= r) by any unit of ours and still alive."""
    if sid not in cache:
        cache[sid] = first_seen(g, sid, team)
    fs = cache[sid]
    return fs is not None and fs <= r
