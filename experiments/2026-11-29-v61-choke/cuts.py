"""v61 choke build: experiments/2026-11-29-v51/cutan.py on all 15 rotation maps (its BAN set predates the 2026-11-29 18:5x
ruling that opened the 8 maps) and on run.sh replay names (<A>_<B>_<map>_<seed>.rep, linked into a temporary folder).
Usage: python3 -I cuts.py BOT REP [REP ...]   (BOT = the folder name of the side to read, e.g. v60nlog)"""
import os
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-v51"))
import cutan  # noqa: E402

cutan.BAN = set()
bot, reps = sys.argv[1], sys.argv[2:]
tmp = tempfile.mkdtemp()
for rp in reps:
    a, b, m, s = os.path.basename(rp)[:-4].split("_")[:4]
    base = os.path.join(tmp, "%s-%s-%s" % (a, b, m + s))
    os.symlink(os.path.abspath(rp), base + ".replay")
    if os.path.isfile(rp[:-4] + ".err"):
        os.symlink(os.path.abspath(rp[:-4] + ".err"), base + ".err")
sys.argv = ["cutan.py", bot, tmp]
cutan.main()
