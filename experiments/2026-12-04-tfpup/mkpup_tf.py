#!/usr/bin/env python3
"""TF puppets for the new map set (tjorn lofoten aland fano samso hallands dovre), one per server game of ours against TF
(v130 / v133 scout replays, TF_<map>_<our seat>.r26; .r26 is the same raw protobuf as .replay26). Scripted as
experiments/2026-12-02-v140-landing-zone/mkpup140b.py: gauntlet mkpup.script + v122 "lsd" (TF's hop launchers vanish
with no damage), with the TF-faithful keys on: "mineaware" (v108), "spikeaware" (v121), "patient" 12 (v128). Adds
"srvti" = server Ti collected {round: [TF, us]} at r200 / r500 / r1000 (the last round if the game ended before) and
"srvcurve" = TF's server Ti collected every 10 rounds (r0, r10, ...; fid.py).
Writes puppets/tf<ver>_<map>_<our seat>.json.gz here.
  python3 -I mkpup_tf.py DIR [DIR ...]      (each DIR holds TF_<map>_<seat>.r26; the folder name's digits = our version)"""
import gzip
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MAPS = ("tjorn", "lofoten", "aland", "fano", "samso", "hallands", "dovre")
CHECK = (200, 500, 1000)


def load():
    GA = os.path.join(ROOT, "experiments", "2026-11-30-gauntlet")
    sys.path.insert(0, ROOT + "/tools/replay")
    src = open(os.path.join(GA, "mkpup.py")).read()
    src = src[:src.rindex("\nmain()")]
    G = {"__file__": os.path.join(GA, "mkpup.py"), "__name__": "mkpup"}
    exec(compile(src, "mkpup.py", "exec"), G)
    src2 = open(os.path.join(ROOT, "experiments", "2026-12-01-v122-sognefjord-tf", "mkpup122.py")).read()
    G2 = {"decode": G["decode"]}
    exec(compile(src2[src2.index("def lsd("):src2.index("\nrep = sys.argv[1]")], "mkpup122.py", "exec"), G2)
    return G["script"], G2["lsd"], G["decode"]


def srvti(dec, path, us):
    d = dec.decode(path)
    th = "B" if us == "A" else "A"
    T = len(d["rounds"])
    out = {}
    for r in CHECK:
        row = d["rounds"][min(r, T - 1)]
        out[str(r)] = [row[th].get("titanium_collected"), row[us].get("titanium_collected")]
    curve = [d["rounds"][r][th].get("titanium_collected") for r in range(0, T, 10)]
    return out, curve


def main():
    script, lsd, dec = load()
    os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
    for rep in sys.argv[1:]:
        ver = int(re.findall(r"\d+", os.path.basename(rep.rstrip("/")))[0])
        for n in sorted(os.listdir(rep)):
            m = re.match(r"TF_([a-z]+)_([AB])\.r26$", n)
            if not m or m.group(1) not in MAPS:
                continue
            mp, seat = m.group(1), m.group(2)
            p = os.path.join(rep, n)
            sc = script(p, seat)
            sc["lsd"] = lsd(p, seat)
            sc["mineaware"] = True
            sc["spikeaware"] = True
            sc["patient"] = 12
            sc["srvti"], sc["srvcurve"] = srvti(dec, p, seat)
            slug = "tf%d_%s_%s" % (ver, mp, seat)
            sc.update({"team": "tf", "map": mp, "seat": seat, "version": ver, "src": n})
            z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
            open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
            s = sc["server"]
            print("%-22s %s %-9s r%-4d Ti us %5s TF %5s | TF@200/500/1000 %s | bots %d lsd %d %dKB" % (
                slug, s["winner"], s["cond"], s["turns"], s["ti_us"], s["ti_them"],
                "/".join(str(sc["srvti"][str(r)][0]) for r in CHECK), len(sc["bots"]), len(sc["lsd"]), len(z) // 1024))


if __name__ == "__main__":
    main()
