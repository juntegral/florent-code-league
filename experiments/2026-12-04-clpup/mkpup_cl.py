"""Clankers puppets: mkpup_tf.py with Clankers_<map>_<seat>.r26.  python3 mkpup_cl.py OUTDIR DIR..."""
import gzip, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT + "/experiments/2026-12-04-tfpup")
import mkpup_tf as M
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
script, lsd, dec = M.load()
for rep in sys.argv[2:]:
    ver = int(re.findall(r"\d+", os.path.basename(rep.rstrip("/")))[0])
    for n in sorted(os.listdir(rep)):
        m = re.match(r"Clankers_([a-z]+)_([AB])\.r26$", n)
        if not m: continue
        mp, seat = m.group(1), m.group(2)
        p = os.path.join(rep, n)
        sc = script(p, seat); sc["lsd"] = lsd(p, seat)
        sc["mineaware"] = True; sc["spikeaware"] = True; sc["patient"] = 12
        sc["srvti"], sc["srvcurve"] = M.srvti(dec, p, seat)
        slug = "cl%d_%s_%s" % (ver, mp, seat)
        sc.update({"team": "clankers", "map": mp, "seat": seat, "version": ver, "src": n})
        open(os.path.join(out, slug + ".json.gz"), "wb").write(gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0))
        s = sc["server"]
        print(slug, s["winner"], s["cond"], s["turns"], s["ti_us"], s["ti_them"], len(sc["bots"]))
