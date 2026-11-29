"""Upload-shaped folders of the package-3 build (scratch, outside the repo), from a git revision or a staged copy of bots/v15,
the method of experiments/2026-11-26-build-pkg2/mkup.py: every bots/v15/*.py except the diagnostic files (diag_placebo.py,
c_diag_*, ref_*, c_log*, c_report*, every main_*.py), main.py = a copy of the chosen entry file.
  off      = main_base26.py        (BASE26 + MARK = PKG3_BASE + MARK: the bundle off, the base's play)
  pkg3     = main_pkg3.py          (PKG3 + MARK: the upload entry of the package-3 arm)
  pkg3log  = c_log_pkg3.py         (PKG3 + MARK + LOG: the local counting copy, never uploaded)
  baselog  = c_log_pkg3_base.py    (PKG3_BASE + MARK + LOG)
  noc1log / noc2log / noc3log = c_log_pkg3_noc1/2/3.py (one part off)
  c1log / c2log / c3log: generated main.py (one part alone: BASE26 + raid.off / raid.pass / nav.launcher, + MARK + LOG), for
           the identity check S2 (12.10); diagnosis only, not files of bots/v15
Prints per folder: file count and the hash (sha256 of all .py contents in sorted name order, first 16 hex).
  python3 -I experiments/2026-11-27-build-pkg3/mkup.py OUTDIR (REV | --src DIR)"""
import hashlib, io, os, shutil, subprocess, sys, tarfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
out = os.path.abspath(sys.argv[1])
assert not out.startswith(ROOT + "/")
files = {}
if sys.argv[2] == "--src":
    src = os.path.abspath(sys.argv[3])
    for n in os.listdir(src):
        if n.endswith(".py"):
            files[n] = open(os.path.join(src, n), "rb").read()
    print("src", src)
else:
    rev = sys.argv[2]
    tar = subprocess.run(["git", "archive", rev, "bots/v15"], cwd=ROOT, capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        for m in t.getmembers():
            if m.isfile() and m.name.endswith(".py"):
                files[os.path.basename(m.name)] = t.extractfile(m).read()
    print("rev", rev, subprocess.run(["git", "rev-parse", rev], cwd=ROOT, capture_output=True, text=True).stdout.strip())


def keep(n):
    return not (n == "diag_placebo.py" or n.startswith(("c_diag_", "ref_", "c_log", "c_report", "main_")))


GEN = '''"""%s alone + MARK + LOG (experiments/2026-11-27-build-pkg3/mkup.py): identity check S2, diagnosis only."""
from botcore import make_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_player(as_cfg(dict(BASE26, **{"%s": True}), MARK, LOG))


class Player(_Base):
    pass
'''
ENT = {"off": "main_base26.py", "pkg3": "main_pkg3.py", "pkg3log": "c_log_pkg3.py", "baselog": "c_log_pkg3_base.py",
       "noc1log": "c_log_pkg3_noc1.py", "noc2log": "c_log_pkg3_noc2.py", "noc3log": "c_log_pkg3_noc3.py",
       "c1log": ("C1", "raid.off"), "c2log": ("C2", "raid.pass"), "c3log": ("C3", "nav.launcher")}
for name, ent in ENT.items():
    d = os.path.join(out, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    for n, b in sorted(files.items()):
        if keep(n) and n != "main.py":
            open(os.path.join(d, n), "wb").write(b)
    body = files[ent] if isinstance(ent, str) else (GEN % ent).encode()
    open(os.path.join(d, "main.py"), "wb").write(body)
    h = hashlib.sha256()
    for n in sorted(os.listdir(d)):
        if n.endswith(".py"):
            h.update(open(os.path.join(d, n), "rb").read())
    print("%-8s %-20s files=%d hash=%s" % (name, ent if isinstance(ent, str) else "gen:" + ent[1], len(os.listdir(d)), h.hexdigest()[:16]))
