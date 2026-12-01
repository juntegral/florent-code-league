#!/usr/bin/env python3
"""v122: TF's first thrown builder in the server sognefjord games since v83 (scoreboard rows, TF, version >= 83):
its landing tile / round, its first spike, our first two core-side harvesters' death rounds, our Ti collected by r100 /
end, the result; and our siege raider's back-and-forth (rounds < 400 in which it moved back onto the tile it held two
rounds before) with the rounds of its siege builds (from the replay; no stdout needed).
  python3 -I srv122.py REPLAYDIR"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402


def main():
    rep = sys.argv[1]
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
    for r in rows:
        if r.get("map") != "sognefjord" or r.get("opp") != "TF" or (r.get("version") or 0) < 83:
            continue
        p = os.path.join(rep, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
        if not os.path.exists(p):
            print(r["match_id"][:8], "no replay")
            continue
        us = r["seat"]
        tf = "B" if us == "A" else "A"
        d = D.decode(p, with_entities=True)
        cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
        life = d["lifetimes"]
        first = min((l for l in life if l["team"] == tf and l["kind"] == "builder_bot"), key=lambda l: l["born"])
        land = None
        prev = (first["x"], first["y"])
        for q in first.get("path", []):
            if abs(q[1] - prev[0]) + abs(q[2] - prev[1]) > 1 and (abs(q[1] - cores[us][0]) < abs(q[1] - cores[tf][0])):
                land = (q[0], q[1], q[2])
            prev = (q[1], q[2])
            if land and q[0] > land[0]:
                break
        sp = [e for e in d["events"] if e[1] == "place" and e[3] == tf and e[4] == "spike"
              and abs(e[5] - cores[us][0]) < abs(e[5] - cores[tf][0])]
        hv = sorted((l["born"], l["died"], l["x"], l["y"]) for l in life if l["team"] == us and l["kind"] == "harvester"
                    and max(abs(l["x"] - cores[us][0]), abs(l["y"] - cores[us][1])) <= 5)[:2]
        ti100 = d["rounds"][min(100, len(d["rounds"]) - 1)][us]["titanium_collected"]
        # our siege raider: the builder of ours that first stood within Chebyshev 3 of TF's core block
        E = cores[tf]

        def cb(x, y):
            return max(max(E[0] - x, 0, x - (E[0] + 1)), max(E[1] - y, 0, y - (E[1] + 1)))
        osc, arr, rid = 0, None, None
        for l in life:
            if l["team"] != us or l["kind"] != "builder_bot":
                continue
            path = [(l["born"], l["x"], l["y"])] + [tuple(q) for q in l.get("path", [])]
            a = next((t for t, x, y in path if cb(x, y) <= 3), None)
            if a is None or (arr is not None and a >= arr):
                continue
            arr, rid = a, l["id"]
            osc = sum(1 for (r0, x0, y0), (r1, x1, y1), (r2, x2, y2) in zip(path, path[1:], path[2:])
                      if r2 < 400 and (x2, y2) == (x0, y0) and (x1, y1) != (x0, y0) and r2 - r0 <= 2)
        blt = [e[0] for e in d["events"] if e[1] == "build_action" and e[2] == rid]
        print("%s g%d v%s us=%s %s r%d %s | TF lands %s, spikes on our half %s | our core-side harvesters (born, died, x, y) %s"
              " | Ti us r100 %d end %s / TF %s | raider arr r%s osc %d builds %d" % (
                  r["match_id"][:8], r["game"], r.get("version"), us, "W" if r["result"] == 1 else "L", r["rounds"],
                  r["cond"], land, [(e[0], e[5], e[6]) for e in sp[:3]], hv, ti100,
                  d["result"]["%s_titanium_collected" % us.lower()], d["result"]["%s_titanium_collected" % tf.lower()],
                  arr, osc, len(blt)))


if __name__ == "__main__":
    main()
