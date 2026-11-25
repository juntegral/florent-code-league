"""Upload-shaped folders of this build (scratch, outside the repo), from a git revision (default HEAD) so that they are what
the commit holds: every bots/v15/*.py except the diagnostic files the argument-9 upload folders left out (diag_placebo.py,
c_diag_*, ref_*, c_log*, c_report*, every main_*.py but the chosen one), main.py = a copy of the chosen entry file.
  base  = main_ship3d_base20.py   ring = main_ship3d_ring20.py   fold = main_ship3d_fold20.py   relay = main_ship3d_relay20.py
Prints per folder: file count and the hash (sha256 of all .py contents in sorted name order, first 16 hex: the method of
experiments/2026-11-25-arg9-send/upload.md).
  python3 -I experiments/2026-11-25-presend10/mkup.py OUTDIR [REV]"""
import hashlib, io, os, shutil, subprocess, sys, tarfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
out = os.path.abspath(sys.argv[1]); rev = sys.argv[2] if len(sys.argv) > 2 else "HEAD"
tar = subprocess.run(["git", "archive", rev, "bots/v15"], cwd=ROOT, capture_output=True, check=True).stdout
files = {}
with tarfile.open(fileobj=io.BytesIO(tar)) as t:
    for m in t.getmembers():
        if m.isfile() and m.name.endswith(".py"):
            files[os.path.basename(m.name)] = t.extractfile(m).read()
def keep(n):
    return not (n == "diag_placebo.py" or n.startswith(("c_diag_", "ref_", "c_log", "c_report", "main_")))
ENT = {"base": "main_ship3d_base20.py", "ring": "main_ship3d_ring20.py", "fold": "main_ship3d_fold20.py", "relay": "main_ship3d_relay20.py"}
print("rev", rev, subprocess.run(["git", "rev-parse", rev], cwd=ROOT, capture_output=True, text=True).stdout.strip())
for name, ent in ENT.items():
    d = os.path.join(out, name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for n, b in sorted(files.items()):
        if keep(n) and n != "main.py":
            open(os.path.join(d, n), "wb").write(b)
    open(os.path.join(d, "main.py"), "wb").write(files[ent])
    if True:      # REPORT variant (diagnosis only, never uploaded): main.py = the same entry + debug.report (V3ERR / V3 lines on stderr)
        dr = d + "_report"; shutil.rmtree(dr, ignore_errors=True); shutil.copytree(d, dr)
        m = open(os.path.join(dr, "main.py")).read(); assert m.count("MARK)") == 1
        open(os.path.join(dr, "main.py"), "w").write(m.replace("MARK)", "MARK, REPORT)"))
    h = hashlib.sha256()
    for n in sorted(os.listdir(d)):
        if n.endswith(".py"):
            h.update(open(os.path.join(d, n), "rb").read())
    print("%-6s %s files=%d hash=%s" % (name, ent, len(os.listdir(d)), h.hexdigest()[:16]))
