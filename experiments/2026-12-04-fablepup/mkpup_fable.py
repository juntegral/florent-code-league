#!/usr/bin/env python3
"""Fable Maximus puppets: experiments/2026-12-04-tfpup/mkpup_tf.py with Fable_<map>_<seat>.r26 (server scout replays,
our seat in the name). Writes puppets/mt<ver>_<map>_<seat>.json.gz here.
  python3 -I mkpup_fable.py DIR [DIR ...]      (each DIR holds Fable_<map>_<seat>.r26; the folder name's digits = our version)"""
import gzip
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-04-tfpup"))
import mkpup_tf as M  # noqa: E402


def main():
    script, lsd, dec = M.load()
    os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
    for rep in sys.argv[1:]:
        ver = int(re.findall(r"\d+", os.path.basename(rep.rstrip("/")))[0])
        for n in sorted(os.listdir(rep)):
            m = re.match(r"Fable_([a-z]+)_([AB])\.r26$", n)
            if not m or m.group(1) not in M.MAPS:
                continue
            mp, seat = m.group(1), m.group(2)
            p = os.path.join(rep, n)
            sc = script(p, seat)
            sc["lsd"] = lsd(p, seat)
            sc["mineaware"] = True
            sc["spikeaware"] = True
            sc["patient"] = 12
            sc["srvti"], sc["srvcurve"] = M.srvti(dec, p, seat)
            slug = "fb%d_%s_%s" % (ver, mp, seat)
            sc.update({"team": "fable", "map": mp, "seat": seat, "version": ver, "src": n})
            z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
            open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
            s = sc["server"]
            print("%-22s %s %-18s r%-4d Ti us %5s Fable %5s | bots %d %dKB" % (
                slug, s["winner"], s["cond"], s["turns"], s["ti_us"], s["ti_them"], len(sc["bots"]), len(z) // 1024))


if __name__ == "__main__":
    main()
