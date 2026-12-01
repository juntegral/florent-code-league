"""(v55 build, 2026-11-29: entry v55.) (v51 build, 2026-11-29: entries v51, v51log, v51flog, v50log.) (v53 build, 2026-11-29: entries v53, v53log.) (v49 build, 2026-11-29: entries v49, v49log.) (v48 build, 2026-11-29: entries v48, v48log.) (v46 build, 2026-11-29: entries v46, v46log.) (v47 build, 2026-11-29: entries v47, v47log.) (v45 build, 2026-11-29: entries v45, v45log.) (v44 build, 2026-11-29: entries v44, v44log.) (v43 build, 2026-11-29: entries v43, v43log, v42log.) (v37 build, 2026-11-29: entries v37, v34d, v37log, v34dlog, rusht. Earlier: v35b build.) (v35b build, 2026-11-29: entries v34d, v35b, v35blog, v34dlog, rusht. Earlier: v34d build: entries v33x, v34d, v34dlog, v33xlog, rusht (test rusher). Earlier: v33r build, 2026-11-29: entries v32b, v33 (raider, a cutting opponent for diagnosis), v32blog, v33r, v33rlog; missing entries skipped. Earlier: v33 build, 2026-11-29: entries v32b, v33 and the v33 LOG copy; the rest is experiments/2026-11-29-v31/mkup.py.)
Upload-shaped folders of the package-4 build (scratch, outside the repo), from a git revision or a staged copy of bots/v15,
the method of experiments/2026-11-27-build-pkg3/mkup.py: every bots/v15/*.py except the diagnostic files (diag_placebo.py,
c_diag_*, ref_*, c_log*, c_report*, every main_*.py), main.py = a copy of the chosen entry file.
  off       = main_base26.py        (BASE26 + MARK = PKG4_BASE + MARK: the bundle off, the base's play)
  pkg4      = main_pkg4.py          (PKG4 + MARK: the upload entry of the package-4 arm)
  pkg4on3   = main_pkg4on3.py       (PKG4_ON3 + MARK: package 4 on package 3)
  pkg3      = main_pkg3.py          (PKG3 + MARK: the reference of pkg4on3)
  pkg4log   = c_log_pkg4.py         (PKG4 + MARK + LOG)
  nok1log   = c_log_pkg4_nok1.py    (K1 off = BASE26 + K2: K2 alone, identity S2 of K2)
  nok2log   = c_log_pkg4_nok2.py    (K2 off = BASE26 + K1: K1 alone, identity S2 of K1; the same settings as PKG4_K1B26)
  k1b26log  = c_log_pkg4_k1b26.py   (PKG4_K1B26 + MARK + LOG: the (ㄱ) arm, S3)
  baselog   = c_log_base26.py       (BASE26 + MARK + LOG: the (ㄱ) reference)
  pkg4on3log = c_log_pkg4on3.py, pkg3log = c_log_pkg3.py (+ LOG)
Prints per folder: file count and the hash (sha256 of all .py contents in sorted name order, first 16 hex).
  python3 -I experiments/2026-11-27-build-pkg4/mkup.py OUTDIR (REV | --src DIR)"""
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


ENT = {"v99": "main_v99.py", "v99f": "main_v99f.py", "v95": "main_v95.py", "v76h": "main_v76h.py", "v76s": "main_v76s.py", "v76n": "main_v76n.py", "v76r": "main_v76r.py", "v76a": "main_v76a.py", "v76b": "main_v76b.py", "v75": "main_v75.py", "v74": "main_v74.py", "v74log": "c_log_v74.py", "v69": "main_v69.py", "v69log": "c_log_v69.py", "clxt": "c_log_clxt.py", "v65": "main_v65.py", "v65log": "c_log_v65.py", "v60": "main_v60.py", "v60log": "c_log_v60.py", "v59": "main_v59.py", "v55": "main_v55.py", "v57": "main_v57.py", "v57log": "c_log_v57.py", "v58": "main_v58.py", "v54f": "c_chk_v54f.py", "v54s": "c_chk_v54s.py", "v54r": "c_chk_v54r.py", "v56": "main_v56.py", "v51": "main_v51.py", "v51log": "c_log_v51.py", "v51flog": "c_log_v51f.py", "v50log": "c_log_v50.py", "v52": "main_v52.py", "v52log": "c_log_v52.py", "v54": "main_v54.py", "v53": "main_v53.py", "v53log": "c_log_v53.py", "v50": "main_v50.py", "v49": "main_v49.py", "v49log": "c_log_v49.py", "v49nf": "c_log_v49nf.py", "v48": "main_v48.py", "v48log": "c_log_v48.py", "v47": "main_v47.py", "v47log": "c_log_v47.py", "v46": "main_v46.py", "v46log": "c_log_v46.py", "v45": "main_v45.py", "v45log": "c_log_v45.py", "v44": "main_v44.py", "v44log": "c_log_v44.py", "v43": "main_v43.py", "v43log": "c_log_v43.py", "v42": "main_v42.py", "v42log": "c_log_v42.py", "v41": "main_v41.py", "v41log": "c_log_v41.py", "v39": "main_v39.py", "v39log": "c_log_v39.py", "noretry": "c_log_v39_noretry.py", "nocov": "c_log_v39_nocov.py", "nolive": "c_log_v39_nolive.py", "v38log": "c_log_v38.py", "v38": "main_v38.py", "v35t": "main_v35t.py", "v37": "main_v37.py", "v34d": "main_v34d.py", "v37log": "c_log_v37.py", "v34dlog": "c_log_v34d.py", "rusht": "c_log_rusht.py", "cutt": "c_log_cutt.py", "v40": "main_v40.py", "v40log": "c_log_v40.py", "face": "c_log_v37_face.py", "watch": "c_log_v37_watch.py", "cov": "c_log_v37_cov.py", "v60nlog": "c_log_v60n.py"}
for name, ent in ENT.items():
    if ent not in files:
        continue
    d = os.path.join(out, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    for n, b in sorted(files.items()):
        if keep(n) and n != "main.py":
            open(os.path.join(d, n), "wb").write(b)
    open(os.path.join(d, "main.py"), "wb").write(files[ent])
    h = hashlib.sha256()
    for n in sorted(os.listdir(d)):
        if n.endswith(".py"):
            h.update(open(os.path.join(d, n), "rb").read())
    print("%-10s %-22s files=%d hash=%s" % (name, ent, len(os.listdir(d)), h.hexdigest()[:16]))
