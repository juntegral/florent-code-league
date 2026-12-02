#!/usr/bin/env python3
"""v141 server read, part 2: in the counter pairs of srv141.jsonl, who strikes S and does its healer die?
  python3 -I srv141b.py REPLAYDIR srv141.jsonl OUT.jsonl
Per pair: our spikes reaching S while it stood (R and others), the most at once, our strikes on S (fire events of our
spikes whose 8 neighbours hold S), whether S died with a healer still on a heal tile, whether the posted healer died
within 20 rounds of the post. Never reads ops/cache/match_info*."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, HERE)
import decode as D  # noqa: E402
from srv141 import N4, alive, pos_at  # noqa: E402


def main():
    REP, IN, OUT = sys.argv[1:4]
    with open(OUT, "w") as f:
        for line in open(IN):
            g = json.loads(line)
            if "err" in g or not g["pairs"]:
                continue
            d = D.decode(os.path.join(REP, g["gid"] + ".replay26"), with_entities=True)
            T = d["result"]["turns"]
            seat = g["seat"]
            en = "B" if seat == "A" else "A"
            life = d["lifetimes"]
            ours = [l for l in life if l["team"] == seat and l["kind"] == "spike"]
            ebs = [l for l in life if l["team"] == en and l["kind"] == "builder_bot"]
            fires = {}
            for e in d["events"]:
                if e[1] == "fire" and e[3] == seat:
                    fires.setdefault((e[6], e[7]), []).append(e[0])
            for p in g["pairs"]:
                S = tuple(p["S"])
                end = p["s_died"] if p["s_died"] is not None else T
                reach = [l for l in ours if max(abs(l["x"] - S[0]), abs(l["y"] - S[1])) <= 1 and l["born"] < end and
                         (l["died"] is None or l["died"] > p["s_born"])]
                mx = 0
                for r in range(p["s_born"], end):
                    mx = max(mx, sum(1 for l in reach if alive(l, r)))
                o = {"gid": g["gid"], "opp": g["opp"], "map": g["map"], "seat": seat, "S": S,
                     "our_reach": len(reach), "max_at_once": mx, "s_died": p["s_died"], "s_life": end - p["s_born"]}
                if "posted" in p:
                    hts = {(S[0] + a, S[1] + b) for a, b in N4}
                    B = [b for b in ebs if pos_at(b, p["posted"]) in hts]
                    o["b_died20"] = any(b["died"] is not None and b["died"] - p["posted"] <= 20 for b in B)
                    if p["s_died"] is not None:
                        o["healer_at_death"] = any(pos_at(b, p["s_died"] - 1) in hts for b in ebs)
                f.write(json.dumps(o) + "\n")


if __name__ == "__main__":
    main()
