"""v102 puppet folders: experiments/2026-11-30-gauntlet/run.py build_puppet on a base folder, for the listed puppet scripts.
  python3 -I mkpup102.py BASEDIR OUTDIR SCRIPT.json.gz ...   (OUTDIR/<team>_<map>_<seat>/; a later script of the same slug wins)"""
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(HERE, "..", "2026-11-30-gauntlet", "run.py")
src = open(G).read()
src = src[:src.rindex("\nmain()")]  # run.py calls main() at import; load its definitions only
run = type(sys)("run")
run.__file__ = G
exec(compile(src, G, "exec"), run.__dict__)

base, out = sys.argv[1], sys.argv[2]
for f in sys.argv[3:]:
    slug = os.path.basename(f)[:-8]
    sc = json.loads(gzip.open(f).read())
    run.build_puppet(slug, sc, base, os.path.join(out, slug))
    print(slug, sc["map"], sc["seat"])
