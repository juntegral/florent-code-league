"""Upload-shaped folders of the state-slot build (scratch, outside the repo), from a git revision (default HEAD), the method of
experiments/2026-11-25-presend10/mkup10.py: every bots/v15/*.py except the diagnostic files (diag_placebo.py, c_diag_*, ref_*,
c_log*, c_report*, every main_*.py), main.py = a copy of the chosen entry file.
  base    = main_ship3d_base20.py     (v20's sets: the upload shape)
  tasklog = main_ship3d_tasklog20.py  (v20 + debug.log: diagnosis only, never uploaded)
Prints per folder: file count and the hash (sha256 of all .py contents in sorted name order, first 16 hex).
  python3 -I experiments/2026-11-26-build-stateslot/mkup.py OUTDIR [REV]"""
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
ENT = {"base": "main_ship3d_base20.py", "tasklog": "main_ship3d_tasklog20.py"}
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
