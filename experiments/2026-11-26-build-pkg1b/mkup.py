"""Upload-shaped folders of the PKG1 build (P1 + P5) (scratch, outside the repo), from a git revision (default HEAD), the method of
experiments/2026-11-26-build-r1clean/mkup.py: every bots/v15/*.py except the diagnostic files (diag_placebo.py, c_diag_*, ref_*,
c_log*, c_report*, every main_*.py), main.py = a copy of the chosen entry file.
  off   = main_base26.py  (BASE26 + MARK: P1 off, the base's play)
  pkg1  = main_pkg1.py    (PKG1 + MARK: the upload entry of the P1 arm)
  pkg1log = the pkg1 folder with main.py = c_log_pkg1.py (PKG1 + MARK + LOG: the local counting copy, never uploaded)
  nop1log / nop5log = the same with c_log_nop1.py (P5 only) / c_log_nop5.py (P1 only = the first PKG1): the counterfactual copies (never uploaded)
Prints per folder: file count and the hash (sha256 of all .py contents in sorted name order, first 16 hex).
  python3 -I experiments/2026-11-26-build-pkg1b/mkup.py OUTDIR [REV]"""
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
ENT = {"off": "main_base26.py", "pkg1": "main_pkg1.py", "pkg1log": "c_log_pkg1.py", "nop1log": "c_log_nop1.py", "nop5log": "c_log_nop5.py"}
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
