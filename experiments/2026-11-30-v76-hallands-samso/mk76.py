"""Builds v76 arm folders under UP (experiments/2026-11-29-v37/mkup.py UP --src bots/v15; clxb from
experiments/2026-11-30-v72-blackout/mk72.py): NAME = BASE (v75) + cfg76.arm(NAME), NAMEnv = NAME + the squad-off device on
hallands / samso (strike.depart_volt 1e6, strike.finish / tl.plan off: without it our squad kills the CLXB core, unlike the
server; v72 doc 2).  python3 -I mk76.py UP [--base v75] NAME [NAME ...]   (NAME may be a+b: both arms' overrides)"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cfg76  # noqa: E402
MK = os.path.join(HERE, "..", "2026-11-30-v71-midmaps", "mkarm.py")
NV = {"strike.finish": False, "tl.plan": False, "strike.depart_volt": 1000000}
args = sys.argv[2:]
base = "v75"
if args and args[0] == "--base":
    base, args = args[1], args[2:]
up = sys.argv[1]


def mk(name, pairs):
    a = [sys.executable, "-I", MK, up, name, base]
    for m, ov in pairs:
        a += [m, json.dumps(ov)]
    subprocess.run(a, check=True, stdout=subprocess.DEVNULL)


for n in args:
    ov = {}
    for part in n.split("+"):
        for m, o in cfg76.arm(part).items():
            ov.setdefault(m, {}).update(o)
    mk(n, list(ov.items()))
    nv = dict((m, dict(ov.get(m, {}), **NV)) for m in ("hallands", "samso"))
    mk(n + "nv", list(nv.items()))
print("ok", args)
