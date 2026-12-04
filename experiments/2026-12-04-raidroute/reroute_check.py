"""Was each RAID.reroute pick right on the true board? For every RAID.reroute mark (our seat) in local replays, rebuild
the board at that round from the replay (every piece of both teams, belt facings) and recompute for the picked spot and
the spot the old order would have taken (raid.py raid_reroute, same rules, full information instead of the raider's
memory): cut = enemy harvesters whose line runs through an enemy belt in the spike's 8 tiles, stall = sum over them of
the new conveyors (0-1 BFS from the enemy core around the reach; enemy belts outside it 0, empty tile 1, capped at
RAID_KEEP 80). "right" when the pick's (stall, cut) beats the default's on the true board.
  python3 -I reroute_check.py REPLAY...   (seat from the file name: <map>_<A|B>_<opp>_<seed>.r26)"""
import os
import re
import sys
from collections import deque

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode  # noqa: E402


def dl_lines(path, team, life=None):
    """Every DL line our bots printed (decode keeps only 200 stdout texts of 160 chars, STDOUT_CAP): (round, text)."""
    from decode import read_replay
    if life is None:
        life = decode(path, with_entities=True)["lifetimes"]
    ids = {lf["id"] for lf in life if lf["team"] == team}
    out = []
    for r, turn in enumerate(read_replay(path).get("turns", [])):
        for u in turn.get("updates", []):
            bo = u.get("bot_output")
            if bo and bo.get("id", 0) in ids and bo.get("stdout"):
                out += [(r, ln) for ln in bo["stdout"].splitlines() if ln.startswith("DL ")]
    return out

DV = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}
KEEP = 80
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def board(d, r):
    out = {}
    for lf in d["lifetimes"]:
        if lf["kind"] in ("builder_bot", "core"):
            continue
        if lf["born"] <= r and (lf["died"] is None or lf["died"] > r):
            out[(lf["x"], lf["y"])] = (lf["team"], lf["kind"], lf.get("dir"))
    return out


def judge(d, r, spot, th):
    H = d["header"]
    W, Hh = H["width"], H["height"]
    wall = {(x, y) for y, row in enumerate(H["rows"]) for x, c in enumerate(row) if c in "15"}
    b = board(d, r)
    ec = next(tuple(c["pos"]) for c in H["cores"] if c["team"] == th)
    foot = {(ec[0] + a, ec[1] + c) for a in (0, 1) for c in (0, 1)}
    reach = {(spot[0] + a, spot[1] + c) for a in (-1, 0, 1) for c in (-1, 0, 1)}
    belt = lambda p: p in b and b[p][0] == th and b[p][1] in ("conveyor", "splitter")  # noqa: E731
    cut = set()
    for j in reach:
        if not belt(j):
            continue
        todo, seen = [j], {j}
        while todo:
            i = todo.pop()
            for dx, dy in N4:
                q = (i[0] + dx, i[1] + dy)
                if q in seen or q not in b or b[q][0] != th:
                    continue
                if b[q][1] == "harvester":
                    if q not in reach:
                        cut.add(q)
                elif b[q][1] == "splitter" or (b[q][1] == "conveyor" and b[q][2] in DV and
                                               (q[0] + DV[b[q][2]][0], q[1] + DV[b[q][2]][1]) == i):
                    seen.add(q)
                    todo.append(q)
    stall = 0
    if cut:
        def cost(v):
            if not (0 <= v[0] < W and 0 <= v[1] < Hh) or v in reach or v in foot or v in wall:
                return None
            if belt(v):
                return 0
            if v not in b or b[v][1] == "mine":
                return 1
            return None
        dist, dq = {}, deque()
        for f in foot:
            for dx, dy in N4:
                v = (f[0] + dx, f[1] + dy)
                cv = cost(v)
                if cv is not None and cv < dist.get(v, 1 << 30):
                    dist[v] = cv
                    (dq.appendleft if cv == 0 else dq.append)(v)
        while dq:
            u = dq.popleft()
            for dx, dy in N4:
                v = (u[0] + dx, u[1] + dy)
                cv = cost(v)
                if cv is None:
                    continue
                if dist[u] + cv < dist.get(v, 1 << 30):
                    dist[v] = dist[u] + cv
                    (dq.appendleft if cv == 0 else dq.append)(v)
        for h in cut:
            need = [dist[(h[0] + dx, h[1] + dy)] for dx, dy in N4 if (h[0] + dx, h[1] + dy) in dist]
            stall += min(min(need), KEEP) if need else KEEP
    return stall, len(cut)


PAT = re.compile(r"DL (\d+) \d+ RAID\.reroute @\S+ \((\d+), (\d+)\) stall=(\d+) cut=(\d+) over \((\d+), (\d+)\) "
                 r"stall=(\d+) cut=(\d+) ties=(\d+)")
if __name__ == "__main__":
    n = right = same = 0
    for p in sys.argv[1:]:
        seat = os.path.basename(p).split("_")[-3]
        th = "B" if seat == "A" else "A"
        d = decode(p, with_entities=True)
        rows = []
        for r, ln in dl_lines(p, seat, d["lifetimes"]):
            rows += [m.groups() for m in PAT.finditer(ln)]
        for g in rows:
            r, px, py, ps, pc, dx, dy, ds, dc, nt = map(int, g)
            tp = judge(d, r, (px, py), th)
            td = judge(d, r, (dx, dy), th)
            n += 1
            ok = tp > td
            right += ok
            same += tp == td
            print("%s r%d pick (%d,%d) bot %d/%d true %d/%d | default (%d,%d) bot %d/%d true %d/%d | ties %d | %s" % (
                os.path.basename(p), r, px, py, ps, pc, tp[0], tp[1], dx, dy, ds, dc, td[0], td[1], nt,
                "right" if ok else ("equal" if tp == td else "WRONG")))
    print("SUM reroute marks %d, right on the true board %d, equal %d, wrong %d" % (n, right, same, n - right - same))
