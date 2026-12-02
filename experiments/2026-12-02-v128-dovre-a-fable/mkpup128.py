#!/usr/bin/env python3
"""v128 dovre seat-A Fable puppets (mechanism D, docs/fable-o1-losses-2026-12-01.md 1).
- fab88am_dovre_A: v123's fab88a_dovre_A (server 4370b997 g1, our v88, L r338, Ti 2,510 / 1,990) with "mineaware" on
  (Fable attacks our mines next to it: "mine<-builder_attack" 1-5 per Fable game, fable-o1 doc 2; dovre A (2,5) r34).
- fab92am_dovre_A: server 8eb799a5 g3 (our v92, L r330, the latest Fable dovre A game), scripted as mkpup123.py
  (gauntlet mkpup.script + v122 "lsd"), "mineaware" on.
Both "patient" 12 (pup_main128.py: the Voltium line is retried while our builder crosses it).
Fable does not dodge spikes (docs/build-v126-fano-rush-2026-12-01.md 2), so no "spikeaware".
  python3 -I mkpup128.py REPLAYDIR"""
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
V123 = os.path.join(ROOT, "experiments", "2026-12-01-v123-tjorn-fable")


def save(slug, sc):
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
    s = sc["server"]
    print("%s v%s %s %s %s r%d Ti us %s them %s bots=%d lsd=%d mineaware=%s" % (
        slug, sc.get("version"), sc.get("src"), s["winner"], s["cond"], s["turns"], s["ti_us"], s["ti_them"],
        len(sc["bots"]), len(sc.get("lsd", [])), sc.get("mineaware")))


os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
sc = json.loads(gzip.open(os.path.join(V123, "puppets", "fab88a_dovre_A.json.gz")).read())
sc["mineaware"] = True
sc["patient"] = 12
save("fab88am_dovre_A", sc)

if len(sys.argv) > 1:
    GA = os.path.join(ROOT, "experiments", "2026-11-30-gauntlet")
    sys.path.insert(0, ROOT + "/tools/replay")
    src = open(os.path.join(GA, "mkpup.py")).read()
    src = src[:src.rindex("\nmain()")]
    G = {"__file__": os.path.join(GA, "mkpup.py"), "__name__": "mkpup"}
    exec(compile(src, "mkpup.py", "exec"), G)
    src2 = open(os.path.join(ROOT, "experiments", "2026-12-01-v122-sognefjord-tf", "mkpup122.py")).read()
    G2 = {"decode": G["decode"]}
    exec(compile(src2[src2.index("def lsd("):src2.index("\nrep = sys.argv[1]")], "mkpup122.py", "exec"), G2)
    rep = sys.argv[1]
    g = "8eb799a5-f85e-4972-b6f2-7321fc079e97_game_3"
    p = os.path.join(rep, g + ".replay26")
    sc = G["script"](p, "A")
    sc["lsd"] = G2["lsd"](p, "A")
    sc["mineaware"] = True
    sc["patient"] = 12
    sc.update({"team": "fab", "map": "dovre", "seat": "A", "version": 92, "src": g[:8] + "_g3"})
    save("fab92am_dovre_A", sc)
