#!/usr/bin/env python3
"""v140 Fable / Pantheon sognefjord puppets from the scene atlas games (docs/scenes-fable-2026-12-02.md F1 / F2,
docs/scenes-pantheon-2026-12-02.md P1), scripted as mkpup128.py (gauntlet mkpup.script + v122 "lsd"), "mineaware" on
(Fable attacks our mines: v126; Pantheon unknown - on, the harder reading), "patient" 12 (v128). No "spikeaware" (Fable
stands in spike reach, v126; Pantheon unknown).
  python3 -I mkpup140b.py REPLAYDIR      (REPLAYDIR holds <match>_game_<g>.replay26 from `fcode match replay`)"""
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
GAMES = [  # (slug, match_game, our seat, team, our version)
    ("fabs1_sognefjord_A", "8eb799a5-f85e-4972-b6f2-7321fc079e97_game_4", "A", "fab", 92),
    ("fabs2_sognefjord_A", "4370b997-38e9-402f-a7bb-0fe2f134c7fe_game_3", "A", "fab", 88),
    ("fabs_sognefjord_B", "6af63f6c-5d95-4415-81c7-2b1f0248a882_game_5", "B", "fab", 0),
    ("pans_sognefjord_B", "26f226f7-7312-4b77-95be-7331808ab05f_game_5", "B", "pan", 0),
]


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
    os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
    for slug, g, seat, team, ver in GAMES:
        p = os.path.join(rep, g + ".replay26")
        sc = G["script"](p, seat)
        sc["lsd"] = G2["lsd"](p, seat)
        sc["mineaware"] = True
        sc["patient"] = 12
        sc.update({"team": team, "map": "sognefjord", "seat": seat, "version": ver, "src": g[:8] + "_g" + g[-1]})
        z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
        open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
        s = sc["server"]
        print(slug, s["winner"], s["cond"], s["turns"], "Ti us", s["ti_us"], "them", s["ti_them"], "bots", len(sc["bots"]),
              "throws", sc["throws"][:4])


if __name__ == "__main__":
    main()
