"""Is the side's core sealed off from its builders by buildings? python3 -I seal.py REPLAY SIDE [EVERY]
Every EVERY rounds (default 25): the tiles a builder can reach from the core's spawn ring (graphfeat bot_passable: empty,
ore, conveyors, splitters, mines pass; walls, harvesters, barriers, cores, turrets, spikes block), the side's builders
outside that region, and the single buildings (own / enemy, kind) whose removal joins a builder to the region."""
import os, sys
from collections import deque
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import graphfeat as G  # noqa: E402


def region(st, src, extra=None):
    seen = set(src)
    dq = deque(src)
    while dq:
        x, y = dq.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q in seen or not st.inb(*q):
                continue
            if st.bot_passable(*q) or q == extra:
                seen.add(q)
                dq.append(q)
    return seen


def main():
    path, side = sys.argv[1], sys.argv[2]
    every = int(sys.argv[3]) if len(sys.argv) > 3 else 25
    for st in G.iter_states(path):
        if st.r % every:
            continue
        ct = st.core_tiles(side)
        if not ct:
            break
        ring = [(x + dx, y + dy) for x, y in ct for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                if (x + dx, y + dy) not in ct and st.inb(x + dx, y + dy) and st.bot_passable(x + dx, y + dy)]
        reg = region(st, ring)
        out = [(e["x"], e["y"]) for e in st.bots[side] if (e["x"], e["y"]) not in reg]
        if not out:
            continue
        # which single blocking building next to the region opens it to an outside builder
        keys = []
        border = set()
        for (x, y) in reg:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + dx, y + dy)
                b = st.bld.get(q)
                if q not in reg and b is not None and b["kind"] != "core" and st.walkable(*q):
                    border.add(q)
        for q in sorted(border):
            r2 = region(st, ring, extra=q)
            n = sum(1 for p in out if p in r2)
            if n:
                b = st.bld[q]
                keys.append("%s%s@%d,%d+%d" % ("own-" if b["team"] == side else "en-", b["kind"], q[0], q[1], n))
        print("r%d region=%d builders_out=%d/%d openers=%s" % (st.r, len(reg), len(out), len(st.bots[side]), keys))


def census(path, side, every=10):
    """Per game side: sampled rounds with builders outside the core's walk region, split by what seals it (an own building
    opens it / only an enemy building does / no single building), and the own kinds named."""
    n = own = en = none = 0
    kinds = {}
    first = None
    for st in G.iter_states(path):
        if st.r % every:
            continue
        ct = st.core_tiles(side)
        if not ct:
            break
        n += 1
        ring = [(x + dx, y + dy) for x, y in ct for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                if (x + dx, y + dy) not in ct and st.inb(x + dx, y + dy) and st.bot_passable(x + dx, y + dy)]
        reg = region(st, ring)
        out = [(e["x"], e["y"]) for e in st.bots[side] if (e["x"], e["y"]) not in reg]
        if not out or len(reg) > 400:
            continue
        border = set()
        for (x, y) in reg:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + dx, y + dy)
                b = st.bld.get(q)
                if q not in reg and b is not None and b["kind"] != "core" and st.walkable(*q):
                    border.add(q)
        o = e_ = False
        for q in sorted(border):
            r2 = region(st, ring, extra=q)
            if any(p in r2 for p in out):
                b = st.bld[q]
                if b["team"] == side:
                    o = True
                    kinds[b["kind"]] = kinds.get(b["kind"], 0) + 1
                else:
                    e_ = True
        if o:
            own += 1
            first = st.r if first is None else first
        elif e_:
            en += 1
        else:
            none += 1
    return {"samples": n, "own_seal": own, "enemy_seal": en, "other_seal": none, "own_kinds": kinds, "first_own": first}


def _w(row):
    try:
        o = census(row["path"], row["side"])
    except Exception as e:  # noqa: BLE001
        o = {"error": repr(e)}
    o.update({k: v for k, v in row.items() if k != "path"})
    return o


if __name__ == "__main__":
    if sys.argv[1] == "--list":
        import json, multiprocessing as mp
        rows = [json.loads(l) for l in open(sys.argv[2])]
        with mp.Pool(2) as p, open(sys.argv[3], "w") as f:
            for o in p.imap_unordered(_w, rows):
                f.write(json.dumps(o) + "\n")
    else:
        main()
