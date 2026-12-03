"""Local v16 games (DL marks): every enemy spike that stood within Chebyshev 1 of one of our harvesters / conveyors or
within 5 of our core, classified by what our builders did while it stood: side spike placed (DEF.side_spike vs it),
picked only (DEF.pick spike at it, no side spike), never picked. For picked-only, our stock at the first pick against
the spike cost then (scale read from the replay counts). Question (2026-12-03, core_spike.py: top teams answer 75-85%
of enemy spikes by their core with a spike beside it, median life 28-35 rounds; v16 50%, 113 rounds): why not?
  python3 spike_answer.py DIR [DIR..]"""
import collections
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
import decode  # noqa: E402

PICK = re.compile(r"DEF\.pick @\S+ spike \((\d+), (\d+)\)")
SIDE = re.compile(r"DEF\.side_spike @\S+ \(\d+, \d+\) vs \((\d+), (\d+)\)")
SCALE = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
         "builder_bot": 20, "gunner": 20, "sentinel": 20}


def main():
    tot = collections.Counter()
    gap = []
    near = collections.Counter()
    for d in sys.argv[1:]:
        for p in sorted(glob.glob(os.path.join(d, "*.r26"))):
            seat = os.path.basename(p).split("_")[1]
            them = "B" if seat == "A" else "A"
            g = Game(p)
            ov = decode.overlays(p)
            picks = collections.defaultdict(list)
            sides = collections.defaultdict(list)
            for r, uid, text in ov["stdout"]:
                if str(ov["team"].get(uid)).upper() not in (seat, "TEAM." + seat):
                    continue
                for ln in text.splitlines():
                    m = PICK.search(ln)
                    if m:
                        picks[(int(m.group(1)), int(m.group(2)))].append(r)
                    m = SIDE.search(ln)
                    if m:
                        sides[(int(m.group(1)), int(m.group(2)))].append(r)
            cx, cy = [tuple(c["pos"]) for c in g.d["header"]["cores"] if c["team"] == seat][0]
            place = {}
            gone = {}
            for e in g.d["events"]:
                if e[1] == "place":
                    place[e[2]] = e
                elif e[1] == "remove":
                    gone[e[2]] = e[0]
            n = len(g.d["rounds"])
            for sid, e in place.items():
                if e[4] != "spike" or e[3] != them:
                    continue
                r0, r1, x, y = e[0], gone.get(sid, n), e[5], e[6]
                snap = g._snap[min(r0 + 1, n - 1)]
                ours = [(v[2], v[3]) for i, v in snap.items() if g.life.get(i, {}).get("team") == seat
                        and g.life[i]["kind"] in ("harvester", "conveyor")]
                hit = any(max(abs(a - x), abs(b - y)) <= 1 for a, b in ours)
                close = max(abs(x - cx), abs(y - cy)) <= 5
                if not (hit or close):
                    continue
                pk = [r for r in picks.get((x, y), []) if r0 <= r < r1]
                sd = [r for r in sides.get((x, y), []) if r0 <= r < r1]
                if sd:
                    k = "side"
                elif pk:
                    k = "picked_only"
                    R = g.d["rounds"][pk[0]][seat]
                    sc = 100 + sum(SCALE.get(kk, 0) * v for kk, v in R.get("kinds", {}).items() if kk != "core")
                    gap.append((R.get("titanium", 0), 20 * sc // 100))
                else:
                    k = "never"
                tot[k] += 1
                near["core" if close else "assets"] += 1
                tot[(k, "life")] += r1 - r0
    n = sum(tot[k] for k in ("side", "picked_only", "never"))
    print("enemy spikes by our pieces: %d (by core %d, by assets only %d)" % (n, near["core"], near["assets"]))
    for k in ("side", "picked_only", "never"):
        print("  %-12s %4d (%2.0f%%) mean life %5.1f" % (k, tot[k], 100 * tot[k] / max(1, n), tot[(k, "life")] / max(1, tot[k])))
    poor = sum(1 for s, c in gap if s < c)
    print("picked_only: stock below spike cost at the first pick %d / %d" % (poor, len(gap)))


if __name__ == "__main__":
    main()
