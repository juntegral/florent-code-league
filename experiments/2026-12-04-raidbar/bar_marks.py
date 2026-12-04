"""Local replays (DL marks kept): every RAID.deadbar / RAID.inletbar / RAID.bar mark of our bots, checked against the
replay state.
  placed   our barrier was born on the mark's tile in the mark round (or the next: turn order)
  before   the last enemy piece on the tile before the mark (kind, died round): a dead belt for RAID.deadbar
  life     rounds the barrier stood (to its death or the game's end); killed = it died before the game's end
  relay    the first enemy piece built on the tile after the barrier: rounds after the mark (none = never relaid there)
  near     enemy conveyors / splitters born within Chebyshev 1 of the tile while the barrier stood (the line they laid
           around it instead)
  python3 -I bar_marks.py REPLAY...   (seat from the file name: <map>_<A|B>_<opp>_<seed>.r26)"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode, read_replay  # noqa: E402

TAGS = (" RAID.deadbar ", " RAID.inletbar ", " RAID.bar ")
LINE = ("conveyor", "splitter", "harvester")


def check(path):
    seat = os.path.basename(path).split("_")[-3]
    th = "B" if seat == "A" else "A"
    d = decode(path, with_entities=True)
    life = d["lifetimes"]
    last = d["result"]["turns"]
    bld = {}
    for lf in life:
        if lf["kind"] in ("builder_bot", "core"):
            continue
        bld.setdefault((lf["x"], lf["y"]), []).append((lf["born"], lf["died"], lf["kind"], lf["team"]))
    ids = {lf["id"] for lf in life if lf["kind"] == "builder_bot" and lf["team"] == seat}
    out = []
    for r, turn in enumerate(read_replay(path).get("turns", [])):
        for u in turn.get("updates", []):
            bo = u.get("bot_output")
            if not (bo and bo.get("id", 0) in ids and bo.get("stdout")):
                continue
            for ln in bo["stdout"].splitlines():
                if not ln.startswith("DL ") or not any(t in ln for t in TAGS):
                    continue
                f = ln.split()
                rr, tag = int(f[1]), f[3]
                mt = re.search(r"\((\d+), (\d+)\)", ln)
                t = (int(mt.group(1)), int(mt.group(2)))
                rest = ln[mt.end():].strip()
                pcs = bld.get(t, ())
                bar = [p for p in pcs if p[2] == "barrier" and p[3] == seat and rr <= p[0] <= rr + 1]
                placed = bool(bar)
                before = None
                for p in pcs:
                    if p[3] == th and p[2] in LINE and p[1] is not None and p[1] <= rr:
                        if before is None or p[1] > before[1]:
                            before = (p[2], p[1])
                bl = None
                if bar:
                    b0 = bar[0]
                    bl = ((b0[1] if b0[1] is not None else last) - b0[0], b0[1] is not None)
                relay = None
                for p in pcs:
                    if p[3] == th and p[2] in LINE and p[0] > rr:
                        relay = p[0] - rr if relay is None else min(relay, p[0] - rr)
                near = 0
                if bar:
                    b0 = bar[0]
                    end = b0[1] if b0[1] is not None else last
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            for p in bld.get((t[0] + dx, t[1] + dy), ()):
                                if p[3] == th and p[2] in ("conveyor", "splitter") and b0[0] < p[0] <= end:
                                    near += 1
                out.append((os.path.basename(path), rr, tag, t, placed, before, bl, relay, near, rest))
    return out


def main():
    cnt = {}
    for p in sys.argv[1:]:
        for row in check(p):
            name, rr, tag, t, placed, before, bl, relay, near, rest = row
            c = cnt.setdefault(tag, {"marks": 0, "placed": 0, "dead_belt_before": 0, "killed": 0, "life_sum": 0,
                                     "relaid": 0, "relay_delay_sum": 0, "never_relaid": 0, "near_belts": 0})
            c["marks"] += 1
            c["placed"] += placed
            c["dead_belt_before"] += 1 if (before and before[0] in ("conveyor", "splitter")) else 0
            if bl:
                c["life_sum"] += bl[0]
                c["killed"] += bl[1]
            if relay is None:
                c["never_relaid"] += 1
            else:
                c["relaid"] += 1
                c["relay_delay_sum"] += relay
            c["near_belts"] += near
            print("%-28s r=%d %-14s at=%s placed=%s before=%s life=%s relay=%s near=%d | %s"
                  % (name, rr, tag, t, placed, before, bl, relay, near, rest))
    for tag, c in sorted(cnt.items()):
        print("TOTAL %s %s" % (tag, " ".join("%s=%d" % kv for kv in c.items())))


main()
