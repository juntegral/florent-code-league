"""Local replays (DL marks kept): every RAID.boxed / RAID.unbox_* mark of our bots, checked against the replay state.
  RAID.boxed          the 4 cardinal sides of the mark tile are closed at that round (wall/pit/edge, a blocking
                      building, another builder, or an enemy mine) -> ok
  RAID.unbox_destroy  our blocking building stood on the named tile and died that round -> ok
  RAID.unbox_mine     an enemy mine stood on the named tile at that round -> ok
  RAID.unbox_bar      an enemy building stood on the named tile -> ok
  RAID.unbox_out      the bot stands on the freed tile at the end of that round -> ok
  RAID.unbox_sd       the bot died that round (self-destruct) -> ok
  RAID.unbox_wait / RAID.unbox_stuck: sides closed at that round (as RAID.boxed)
Per box (RAID.boxed): rounds until the bot left the tile (or died / game end).
  python3 -I unbox_marks.py REPLAY...   (seat from the file name: <map>_<A|B>_<opp>_<seed>.r26)"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode, read_replay  # noqa: E402

BLOCK = {"harvester", "barrier", "core", "gunner", "sentinel", "launcher", "spike"}
CD = ((0, -1), (1, 0), (0, 1), (-1, 0))


def check(path):
    seat = os.path.basename(path).split("_")[-3]
    th = "B" if seat == "A" else "A"
    d = decode(path, with_entities=True)
    life, H = d["lifetimes"], d["header"]
    W, Hh = H["width"], H["height"]
    last = d["result"]["turns"]
    wall = {(x, y) for y, row in enumerate(H["rows"]) for x, c in enumerate(row) if c in "15"}
    cores = {c["team"]: tuple(c["pos"]) for c in H["cores"]}
    bld = {}
    for lf in life:
        if lf["kind"] == "builder_bot":
            continue
        if lf["kind"] == "core":
            p = cores[lf["team"]]
            for a in (0, 1):
                for b in (0, 1):
                    bld.setdefault((p[0] + a, p[1] + b), []).append((-1, None, "core", lf["team"]))
            continue
        bld.setdefault((lf["x"], lf["y"]), []).append((lf["born"], lf["died"], lf["kind"], lf["team"]))
    bots = {lf["id"]: lf for lf in life if lf["kind"] == "builder_bot"}

    def at(lf, r):
        q = (lf["x"], lf["y"])
        for pp in lf.get("path", ()):
            if pp[0] <= r:
                q = (pp[1], pp[2])
            else:
                break
        return q

    def alive(lf, r):
        return lf["born"] <= r and (lf["died"] is None or lf["died"] > r)

    def building(q, r):
        """The building on q at some point of round r (standing at its start or at its end: units act in turn order,
        and a piece destroyed or built in round r stood there for part of it)."""
        for (bo, di, kind, tm) in bld.get(q, ()):
            if bo <= r and (di is None or di >= r):
                return kind, tm, di
        return None

    def closed(q, r, me):
        if not (0 <= q[0] < W and 0 <= q[1] < Hh) or q in wall:
            return True
        b = building(q, r)
        if b is not None and (b[0] in BLOCK or (b[0] == "mine" and b[1] == th)):
            return True
        # a builder on q at the end of round r or of round r - 1 (units act in turn order inside a round: one that
        # moved after our bot acted is gone from q in the round-r position)
        return any(o["id"] != me and ((alive(o, r) and at(o, r) == q) or (alive(o, r - 1) and at(o, r - 1) == q))
                   for o in bots.values())
    ids = {i for i, lf in bots.items() if lf["team"] == seat}
    out = []
    for r, turn in enumerate(read_replay(path).get("turns", [])):
        for u in turn.get("updates", []):
            bo = u.get("bot_output")
            if not (bo and bo.get("id", 0) in ids and bo.get("stdout")):
                continue
            for ln in bo["stdout"].splitlines():
                if not ln.startswith("DL ") or (" RAID.boxed " not in ln and " RAID.unbox_" not in ln):
                    continue
                f = ln.split()
                rr, bid, tag = int(f[1]), int(f[2]), f[3]
                here = tuple(int(x) for x in f[4][1:].split(","))
                ok = None
                note = ""
                if tag in ("RAID.boxed", "RAID.unbox_wait", "RAID.unbox_stuck"):
                    ok = all(closed((here[0] + dx, here[1] + dy), rr, bid) for dx, dy in CD)
                    if tag == "RAID.boxed":
                        lf = bots[bid]
                        out_r = None
                        for x in range(rr, last):
                            if not alive(lf, x):
                                note = "died r%d (+%d)" % (x, x - rr)
                                break
                            if at(lf, x) != here:
                                out_r = x
                                note = "left r%d (+%d)" % (x, x - rr)
                                break
                        if not note:
                            note = "game end"
                else:
                    mt = re.search(r"\((\d+), (\d+)\)", " ".join(f[5:]))
                    t = (int(mt.group(1)), int(mt.group(2)))
                    b = building(t, rr)
                    if tag == "RAID.unbox_destroy":
                        ok = b is not None and b[1] == seat and b[2] is not None and b[2] <= rr + 1
                    elif tag == "RAID.unbox_sd":
                        ok = bots[bid]["died"] in (rr, rr + 1)
                        note = "died r%s" % bots[bid]["died"]
                    elif tag == "RAID.unbox_out":
                        ok = at(bots[bid], rr) == t
                        note = "at %s after r%d" % (at(bots[bid], rr), rr)
                    elif tag == "RAID.unbox_mine":
                        ok = b is not None and b[0] == "mine" and b[1] == th
                    elif tag == "RAID.unbox_bar":
                        ok = b is not None and b[1] == th
                    note = note or "%s" % (b,)
                out.append((os.path.basename(path), rr, bid, tag, here, ok, note, " ".join(f[5:])))
    return out


def main():
    cnt = {}
    for p in sys.argv[1:]:
        for row in check(p):
            name, rr, bid, tag, here, ok, note, rest = row
            c = cnt.setdefault(tag, [0, 0])
            c[0] += 1
            c[1] += 1 if ok else 0
            print("%-28s r=%d bot=%d %-18s at=%s ok=%s %s | %s" % (name, rr, bid, tag, here, ok, note, rest))
    for tag, (n, k) in sorted(cnt.items()):
        print("TOTAL %s marks=%d ok=%d" % (tag, n, k))


main()
