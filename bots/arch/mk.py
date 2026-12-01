"""Build runnable folders of the archetype opponents (docs/archetypes-2026-12-01.md) next to a V75 folder, outside the repo.

Each folder = bots/v15/*.py by experiments/2026-11-29-v37/mkup.py's keep rule (no main_*, c_log*, c_report*, c_diag_*,
ref_*, diag_placebo.py) + bots/arch/arch.py + bots/arch/arch_data.py, main.py = the entry:
  v75     bots/v15/main_v75.py   (no arch files: the same files as mkup.py's v75)
  rusht   bots/v15/c_log_rusht.py, cutt  bots/v15/c_log_cutt.py   (no arch files)
  spiker  bots/arch/main_spiker.py, sentry  bots/arch/main_sentry.py, fasteco  bots/arch/main_fasteco.py
  python3 -I bots/arch/mk.py OUTDIR [--src DIR]      (DIR: the bots/v15 copy to build on; default the repo's)
Prints per folder: file count and the hash (sha256 of all .py contents in sorted name order, first 16 hex)."""
import hashlib
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
out = os.path.abspath(sys.argv[1])
assert not out.startswith(ROOT + "/")
src = os.path.abspath(sys.argv[sys.argv.index("--src") + 1]) if "--src" in sys.argv else os.path.join(ROOT, "bots", "v15")


def keep(n):
    return n.endswith(".py") and not (n == "diag_placebo.py" or n.startswith(("c_diag_", "ref_", "c_log", "c_report", "main_")))


ENT = {"v75": (src, "main_v75.py", False), "rusht": (src, "c_log_rusht.py", False), "cutt": (src, "c_log_cutt.py", False),
       "spiker": (HERE, "main_spiker.py", True), "sentry": (HERE, "main_sentry.py", True),
       "fasteco": (HERE, "main_fasteco.py", True)}
for name, (d0, ent, arch) in ENT.items():
    if not os.path.exists(os.path.join(d0, ent)):
        continue
    d = os.path.join(out, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    for n in sorted(os.listdir(src)):
        if keep(n) and n != "main.py":
            shutil.copy(os.path.join(src, n), os.path.join(d, n))
    if arch:
        for n in ("arch.py", "arch_data.py"):
            shutil.copy(os.path.join(HERE, n), os.path.join(d, n))
    shutil.copy(os.path.join(d0, ent), os.path.join(d, "main.py"))
    h = hashlib.sha256()
    for n in sorted(os.listdir(d)):
        if n.endswith(".py"):
            h.update(open(os.path.join(d, n), "rb").read())
    print("%-8s %-18s files=%d hash=%s" % (name, ent, len(os.listdir(d)), h.hexdigest()[:16]))
