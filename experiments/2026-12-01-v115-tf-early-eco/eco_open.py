"""v115 (docs/build-v115-tf-early-eco-2026-12-01.md): per team of a replay, the economy opening to round R (default 120).
Spawns, every builder's builds (round, kind, tile), harvesters (ore kind, Chebyshev distance from the core block),
Ti on hand / harvesters / conveyors at checkpoints, idle builder-rounds (alive, no move / build / destroy), non-economy
builds before r100 (kind counts and base Ti), the round of the 1st..10th harvester.
  python3 -I eco_open.py REPLAY [R]   (prints one block per team)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-29-v61-race"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402
import extract_sched  # noqa: E402

BASE = {"spike": 20, "mine": 6, "barrier": 3, "sentinel": 30, "gunner": 20, "launcher": 20}
ECON = ("harvester", "conveyor", "splitter")


def cheb_core(c, x, y):
    cx, cy = c
    dx = max(cx - x, 0, x - (cx + 1))
    dy = max(cy - y, 0, y - (cy + 1))
    return max(dx, dy)


def run(path, R=120, quiet=False):
    d = decode.decode(path)
    rows = d["header"]["rows"]
    out = {}
    for team in ("A", "B"):
        s = extract_sched.extract(path, team)
        core = tuple(s["core"])
        lines = []
        spawn_r = [sp[0] for sp in s["spawns"] if sp[0] <= R]
        lines.append("team %s core %s spawns<=%d: %s" % (team, core, R, spawn_r))
        harv = []
        nonecon = {}
        idle = 0
        per_b = {}
        for k, ops in sorted(s["sched"].items(), key=lambda kv: int(kv[0])):
            k = int(k)
            born = s["spawns"][k][0] if k < len(s["spawns"]) else None
            death = s["deaths"][k] if k < len(s["deaths"]) else None
            if isinstance(death, list):
                death = death[0]
            act = set()
            blds = []
            for op in ops:
                r = op[0]
                act.add(r)
                if op[1] == "b" and r <= R:
                    kind, x, y = op[2], op[3], op[4]
                    blds.append((r, kind, x, y))
                    if kind == "harvester":
                        ore = {2: "Ti", 4: "V"}.get(int(rows[y][x]), "?%s" % rows[y][x])
                        harv.append((r, k, x, y, ore, cheb_core(core, x, y)))
                    elif kind not in ECON and r < 100:
                        nonecon[kind] = nonecon.get(kind, 0) + 1
            if born is not None and born <= R:
                end = min(R, death) if isinstance(death, int) and death else R
                idle_k = sum(1 for r in range(born + 1, end + 1) if r not in act)
                idle += idle_k
                per_b[k] = (born, death, idle_k, blds)
        harv.sort()
        for k, (born, death, idle_k, blds) in sorted(per_b.items()):
            summ = " ".join("%d%s(%d,%d)" % (r, kind[:2], x, y) for r, kind, x, y in blds)
            lines.append("  b%d born %d death %s idle %d: %s" % (k, born, death, idle_k, summ[:500]))
        lines.append("  harvesters<=%d: %s" % (R, " ".join("r%d b%d (%d,%d)%s d%d" % h for h in harv)))
        lines.append("  h-th round: %s" % [h[0] for h in harv][:10])
        chk = []
        for rr in (10, 20, 30, 40, 50, 60, 80, 100, 120):
            if rr < len(d["rounds"]):
                t = d["rounds"][rr][team]
                chk.append("r%d Ti%d col%d h%d c%d b%d" % (rr, t["titanium"], t["titanium_collected"],
                                                          t["kinds"].get("harvester", 0), t["kinds"].get("conveyor", 0),
                                                          t["kinds"].get("builder_bot", 0)))
        lines.append("  " + " | ".join(chk))
        lines.append("  idle builder-rounds<=%d: %d; non-econ<100: %s base Ti %d" % (
            R, idle, nonecon, sum(BASE.get(k, 0) * v for k, v in nonecon.items())))
        last = d["rounds"][-1][team]
        col200 = d["rounds"][min(200, len(d["rounds"]) - 1)][team]["titanium_collected"]
        lines.append("  collected r200 %d end %d (rounds %d)" % (col200, last["titanium_collected"], len(d["rounds"]) - 1))
        out[team] = {"harv": harv, "spawns": spawn_r, "idle": idle, "nonecon": nonecon, "col200": col200}
        if not quiet:
            print("\n".join(lines))
    return out


if __name__ == "__main__":
    run(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 120)
