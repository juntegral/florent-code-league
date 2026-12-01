"""How often the core sees an intruder that no builder of ours sees (the condition track.share acts on), on server losses.
  python3 -I vis112.py REPLAYDIR K [MINVER [RESULT]]     (RESULT 0 = our losses, the default; 1 = our wins)
Rows: ops/scoreboard_rows.jsonl, result 0 (our loss), version >= MINVER (default 70), replay REPLAYDIR/<gid>.replay26
present, the K newest per (map, our seat), the 12 walkable / throw maps. Per round (graphfeat.iter_states): intruders =
enemy builders within r^2 R2 (50; aland 64) of our core's top-left tile and on our side (Manhattan to our core + 2 <= to
theirs: foetrack.core_pick's rule; the core itself sees r^2 36, so an intruder beyond 36 is not shared), split into
  seen  some builder of ours within r^2 20 of it (builder vision: icpt.step sees it already)
  core  within r^2 36 of our core and no builder of ours within r^2 20 (only the core sees it: track.share's case)
  none  neither
and "linger" = the same enemy builder (id) within Chebyshev 1 of its tile last round (icpt's target rule).
Also the enemy spikes / turrets / launchers / barriers built within r^2 R2 of our core on our side, by whether the nearest
enemy builder (the builder) was in the core-only case that round."""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat as G  # noqa: E402

MAPS = ("sognefjord", "hallands", "samso", "fano", "heimaey", "andoya", "tjorn", "gotland", "lofoten", "dovre", "aland",
        "senja")
HARM = ("spike", "sentinel", "gunner", "launcher", "barrier")


def man(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def d2(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def one(us, path, R2):
    th = "B" if us == "A" else "A"
    seen_ids = set()
    last = {}
    run = {}                        # enemy builder id -> rounds in a row it was in the core-only case
    stood = {}                      # enemy builder id -> rounds in a row on the same tile
    n = defaultdict(int)
    for st in G.iter_states(path):
        if st.core[us] is None or st.core[th] is None:
            continue
        c = (st.core[us]["x"], st.core[us]["y"])
        ec = (st.core[th]["x"], st.core[th]["y"])
        mine = [(e["x"], e["y"]) for e in st.bots[us]]
        cur = {}
        cls = {}
        ids = {}
        for e in st.bots[th]:
            p = (e["x"], e["y"])
            cur[e["id"]] = p
            if d2(p, c) > R2 or man(p, c) + 2 > man(p, ec):
                continue
            if any(d2(p, q) <= 20 for q in mine):
                k = "seen"
            elif d2(p, c) <= 36:
                k = "core"
            else:
                k = "none"
            q = last.get(e["id"])
            lin = q is not None and max(abs(p[0] - q[0]), abs(p[1] - q[1])) <= 1
            stood[e["id"]] = stood.get(e["id"], 0) + 1 if q == p else 0
            n[k] += 1
            if lin:
                n[k + "_lin"] += 1
            cls[p] = k
            run[e["id"]] = run.get(e["id"], 0) + 1 if k == "core" else 0
            ids[p] = e["id"]
        last = cur
        for e in st.ents:
            if e["id"] in seen_ids:
                continue
            seen_ids.add(e["id"])
            if e["team"] != th or e["kind"] not in HARM:
                continue
            p = (e["x"], e["y"])
            if d2(p, c) > R2 or man(p, c) + 2 > man(p, ec) or not cls:
                continue
            b = min(cls, key=lambda q: max(abs(q[0] - p[0]), abs(q[1] - p[1])))
            if max(abs(b[0] - p[0]), abs(b[1] - p[1])) <= 2:
                n["harm_" + cls[b]] += 1
                if cls[b] == "core":
                    dm = min((max(abs(q[0] - b[0]), abs(q[1] - b[1])) for q in mine), default=99)
                    n["hc_near6"] += dm <= 6          # a builder of mine within land.intercept's walk (Chebyshev 6)
                    n["hc_lead3"] += run.get(ids[b], 0) >= 3   # core-only for 3+ rounds before it built
                    n["hc_still"] += stood.get(ids[b], 0) >= 1  # stood on its tile a round before (foetrack.still)
    return n


def main():
    rd, k = sys.argv[1], int(sys.argv[2])
    mv = int(sys.argv[3]) if len(sys.argv) > 3 else 70
    want = int(sys.argv[4]) if len(sys.argv) > 4 else 0      # 0 = our losses, 1 = our wins
    by = defaultdict(list)
    for line in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")):
        o = json.loads(line)
        if o.get("result") != want or o.get("map") not in MAPS or (o.get("version") or 0) < mv:
            continue
        p = os.path.join(rd, o["gid"] + ".replay26")
        if os.path.exists(p):
            by[(o["map"], o["seat"])].append((o["version"], o["gid"], o["opp"], p))
    keys = ("seen", "core", "none", "harm_seen", "harm_core", "harm_none", "hc_near6", "hc_lead3", "hc_still")
    print("map seat games " + " ".join(keys))
    tot = defaultdict(int)
    for key in sorted(by):
        s = defaultdict(int)
        g = 0
        for (v, gid, opp, p) in sorted(by[key])[-k:]:
            try:
                n = one(key[1], p, 64 if key[0] == "aland" else 50)
            except Exception as ex:  # noqa: BLE001
                print("skip", gid[:10], str(ex)[:60])
                continue
            g += 1
            for x in keys:
                s[x] += n[x]
        for x in keys:
            tot[x] += s[x]
        print("%-10s %s %d %s" % (key[0], key[1], g, " ".join(str(s[x]) for x in keys)))
    print("total      %s" % " ".join("%s=%d" % (x, tot[x]) for x in keys))


if __name__ == "__main__":
    main()
