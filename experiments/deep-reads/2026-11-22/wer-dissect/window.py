#!/usr/bin/env python3
"""Round-by-round event window of one game of match 746d1c50 (read-only; refuses held-out games like read_wer.py).
Prints, per round in [R0, R1]: every place / remove / attack / heal / build_action / fire / mine event of both teams
(fire rows of one spike strike are folded to one line), and every 5 rounds the builder positions of both teams with
their Chebyshev distance to our core footprint (dA) and to WER's (dB). Our team = A in all three games (read_wer.txt).
Usage: python3 -I experiments/deep-reads/2026-11-22/wer-dissect/window.py GAME R0 R1"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import read_wer as RW  # noqa: E402
import decode  # noqa: E402  (path set by read_wer)
import graphfeat as G  # noqa: E402


def main():
    n, r0, r1 = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    import json
    feat = json.load(open(os.path.join(RW.ROOT, "ops", "features", "%s_%s.json" % (RW.MID, n))))
    why = RW.refuse(n, feat["map"], feat["teams"])
    if why:
        sys.exit("refused: " + why)
    path = os.path.join(RW.REPLAYS, "%s_game_%s.replay26" % (RW.MID, n))
    D = decode.decode(path, with_entities=True)
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    print("game %d %s cores %s" % (n, feat["map"], cores))
    ev = {}
    for e in D["events"]:
        ev.setdefault(e[0], []).append(e)
    bots = {}
    for st in G.iter_states(path):
        if r0 <= st.r <= r1 and st.r % 5 == 0:
            bots[st.r] = {t: sorted((b["x"], b["y"], RW.cheb_block((b["x"], b["y"]), cores["A"]), RW.cheb_block((b["x"], b["y"]), cores["B"])) for b in st.bots[t]) for t in "AB"}
    for r in range(r0, r1 + 1):
        rows = D["rounds"][r]
        lines = []
        seen_spike = set()
        for e in ev.get(r, []):
            k = e[1]
            if k == "fire":
                if e[3] == "spike":
                    if (e[4], e[5]) in seen_spike:
                        continue
                    seen_spike.add((e[4], e[5]))
                    lines.append("fire %s spike@(%d,%d)" % (e[2], e[4], e[5]))
                else:
                    lines.append("fire %s %s (%d,%d)->(%s,%s)" % (e[2], e[3], e[4], e[5], e[6], e[7]))
            elif k in ("place", "remove"):
                if e[4] == "builder_bot" and k == "place":
                    lines.append("spawn %s (%d,%d)" % (e[3], e[5], e[6]))
                else:
                    lines.append("%s %s %s (%d,%d) dA%d dB%d" % (k, e[3], e[4], e[5], e[6], RW.cheb_block((e[5], e[6]), cores["A"]), RW.cheb_block((e[5], e[6]), cores["B"])))
            elif k in ("attack", "heal", "build_action"):
                lines.append("%s %s (%d,%d)->(%d,%d)" % (k, e[3], e[4], e[5], e[6], e[7]))
            elif k == "mine":
                lines.append("mine id%s victim%s (%s,%s)" % (e[2], e[3], e[4], e[5]))
            elif k == "damage" and e[4] == "core":
                lines.append("core_dmg %s %d hp%d" % (e[3], e[7], e[8]))
        a, b = rows["A"], rows["B"]
        print("r%d A ti%d am%d vo%d | B ti%d am%d vo%d :: %s" % (r, a["titanium"], a["ammo"], a["voltium"], b["titanium"], b["ammo"], b["voltium"], "; ".join(lines)))
        if r in bots:
            print("   bots A %s" % bots[r]["A"])
            print("   bots B %s" % bots[r]["B"])


if __name__ == "__main__":
    main()
