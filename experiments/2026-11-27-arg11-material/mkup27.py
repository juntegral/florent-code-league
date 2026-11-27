"""Upload-shaped folders of the package-2 build (scratch, outside the repo), from a git revision (default HEAD), the method of
experiments/2026-11-26-build-pkg1b/mkup.py: every bots/v15/*.py except the diagnostic files (diag_placebo.py, c_diag_*, ref_*,
c_log*, c_report*, every main_*.py), main.py = a copy of the chosen entry file.
  off     = main_base26.py       (BASE26 + MARK: every package switch off, the base's play)
  pkg2    = main_pkg2.py         (PKG2 + MARK: the upload entry of the package-2 arm)
  pkg2log = c_log_pkg2.py        (PKG2 + MARK + LOG: the local counting copy, never uploaded)
  baselog = c_log_pkg2_base.py   (PKG2_BASE + MARK + LOG: P5 only, the reference of checks 3 and 4)
  nom2log = c_log_pkg2_nom2.py   (PKG2_NOM2 + MARK + LOG: P5 + M1, the (ㄱ) arm of argument 11 13.3)
  nom1log = c_log_pkg2_nom1.py   (PKG2_NOM1 + MARK + LOG: P5 + M2, the M1-off counterfactual)
Prints per folder: file count and the hash (sha256 of all .py contents in sorted name order, first 16 hex).
  python3 -I experiments/2026-11-27-arg11-material/mkup27.py OUTDIR [REV]"""
import hashlib, io, os, shutil, subprocess, sys, tarfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
out = os.path.abspath(sys.argv[1]); rev = sys.argv[2] if len(sys.argv) > 2 else "HEAD"
assert not out.startswith(ROOT + "/")
tar = subprocess.run(["git", "archive", rev, "bots/v15"], cwd=ROOT, capture_output=True, check=True).stdout
files = {}
with tarfile.open(fileobj=io.BytesIO(tar)) as t:
    for m in t.getmembers():
        if m.isfile() and m.name.endswith(".py"):
            files[os.path.basename(m.name)] = t.extractfile(m).read()
def keep(n):
    return not (n == "diag_placebo.py" or n.startswith(("c_diag_", "ref_", "c_log", "c_report", "main_")))
ENT = {"off": "main_base26.py", "pkg2": "main_pkg2.py", "pkg2log": "c_log_pkg2.py", "baselog": "c_log_pkg2_base.py",
       "nom2log": "c_log_pkg2_nom2.py", "nom1log": "c_log_pkg2_nom1.py"}
print("rev", rev, subprocess.run(["git", "rev-parse", rev], cwd=ROOT, capture_output=True, text=True).stdout.strip())
for name, ent in ENT.items():
    d = os.path.join(out, name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for n, b in sorted(files.items()):
        if keep(n) and n != "main.py":
            open(os.path.join(d, n), "wb").write(b)
    open(os.path.join(d, "main.py"), "wb").write(files[ent])
    h = hashlib.sha256()
    for n in sorted(os.listdir(d)):
        if n.endswith(".py"):
            h.update(open(os.path.join(d, n), "rb").read())
    print("%-8s %s files=%d hash=%s" % (name, ent, len(os.listdir(d)), h.hexdigest()[:16]))
