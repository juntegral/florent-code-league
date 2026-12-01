"""v118 (docs/build-v118-stale-defend-2026-12-01.md 1): in the server tjorn B games of the v116 hoard list (us seat B, core
(17,13)), when did the buildings of ours that touch an enemy spike die, against the round our builders start the far-edge
loop (core box Manhattan distance 14 <-> 15 crossings, v116 sig.py's sign)?
  python3 -I srvdead.py HOARD.jsonl DEC_DIR
Per game: result, the enemy spikes born before r150 with the conveyors / harvesters of ours on their 8 tiles (born, died),
the first round of the loop (the first of 20 consecutive rounds holding a 14<->15 crossing within the last 10 rounds), and
the rounds the spikes touch only dead buildings of ours."""
import json
import os
import sys

CORE = (17, 13)


def dbox(x, y):
    cx, cy = CORE
    return max(cx - x, 0, x - (cx + 1)) + max(cy - y, 0, y - (cy + 1))


def main():
    rows = [json.loads(l) for l in open(sys.argv[1])]
    dd = sys.argv[2]
    for r in rows:
        if r["map"] != "tjorn" or r["seat"] != "B":
            continue
        d = json.load(open(os.path.join(dd, r["gid"] + ".json")))
        L = d["lifetimes"]
        mine = [e for e in L if e["team"] == "B" and e["kind"] in ("harvester", "conveyor")]
        spikes = [e for e in L if e["team"] == "A" and e["kind"] == "spike" and e["born"] < 150]
        # loop start: per round, any builder crossing 14 <-> 15
        cross = set()
        for e in L:
            if e["team"] != "B" or e["kind"] != "builder_bot":
                continue
            p = e.get("path") or []
            for a, b in zip(p, p[1:]):
                if {dbox(a[1], a[2]), dbox(b[1], b[2])} == {14, 15}:
                    cross.add(b[0])
        loop = None
        for t in range(0, 1000):
            if all(any(u in cross for u in range(s - 10, s + 1)) for s in range(t, t + 20)):
                loop = t
                break
        out = []
        for s in spikes:
            tch = [m for m in mine if abs(m["x"] - s["x"]) <= 1 and abs(m["y"] - s["y"]) <= 1
                   and (m["died"] is None or m["died"] > s["born"]) and m["born"] < (s["died"] or 10 ** 6)]
            if not tch:
                continue
            last = max((m["died"] if m["died"] is not None else 10 ** 6) for m in tch)
            out.append("spike(%d,%d) b%d d%s touch=%s dead_all=%s" % (
                s["x"], s["y"], s["born"], s["died"],
                ",".join("%s(%d,%d)%d-%s" % (m["kind"][0], m["x"], m["y"], m["born"], m["died"]) for m in tch),
                last if last < 10 ** 6 else "-"))
        print("%s %s %s %s loop_from=%s n_cross=%d" % (r["gid"][:8], r["gid"][-1], r["opp"], r["res"], loop, len(cross)))
        for o in out:
            print("   ", o)


if __name__ == "__main__":
    main()
