#!/usr/bin/env python3
"""TF tjorn puppet from the user's review game 8a850dd8 g7 (TF seat A, us seat B, v106), built like
experiments/2026-12-02-v140-landing-zone/mkpup140b.py (gauntlet mkpup.script + v122 "lsd"), TF-faithful: mineaware and
spikeaware on, patient 12. Written to experiments/2026-12-02-v140-landing-zone/puppets/ so run140.py finds it.
  python3 -I mkpup_tjb.py REPLAYDIR"""
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
GAMES = [("tfr_tjorn_B", "8a850dd8-e8ad-4697-8e8a-486320a26c34_game_7", "B", "tf", 106)]


def main():
    rep = sys.argv[1]
    GA = os.path.join(ROOT, "experiments", "2026-11-30-gauntlet")
    sys.path.insert(0, ROOT + "/tools/replay")
    src = open(os.path.join(GA, "mkpup.py")).read()
    src = src[:src.rindex("\nmain()")]
    G = {"__file__": os.path.join(GA, "mkpup.py"), "__name__": "mkpup"}
    exec(compile(src, "mkpup.py", "exec"), G)
    src2 = open(os.path.join(ROOT, "experiments", "2026-12-01-v122-sognefjord-tf", "mkpup122.py")).read()
    G2 = {"decode": G["decode"]}
    exec(compile(src2[src2.index("def lsd("):src2.index("\nrep = sys.argv[1]")], "mkpup122.py", "exec"), G2)
    out = os.path.join(ROOT, "experiments", "2026-12-02-v140-landing-zone", "puppets")
    for slug, g, seat, team, ver in GAMES:
        p = os.path.join(rep, g + ".replay26")
        sc = G["script"](p, seat)
        sc["lsd"] = G2["lsd"](p, seat)
        sc["mineaware"] = True
        sc["spikeaware"] = True
        sc["patient"] = 12
        sc.update({"team": team, "map": "tjorn", "seat": seat, "version": ver, "src": g[:8] + "_g" + g[-1]})
        z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
        open(os.path.join(out, slug + ".json.gz"), "wb").write(z)
        s = sc["server"]
        print(slug, s["winner"], s["cond"], s["turns"], "Ti us", s["ti_us"], "them", s["ti_them"], "bots", len(sc["bots"]))


if __name__ == "__main__":
    main()
