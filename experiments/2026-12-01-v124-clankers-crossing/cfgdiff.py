"""Static identity check: the MAPCFG of two upload folders differ only in the listed keys, and every other file is the same
bytes. usage: cfgdiff.py BASEDIR ARMDIR [key ...]"""
import filecmp, importlib.util, os, sys


def load(d):
    sp = importlib.util.spec_from_file_location("mapcfg_" + os.path.basename(d), os.path.join(d, "mapcfg.py"))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m.MAPCFG


a, b = sys.argv[1], sys.argv[2]
keys = set(sys.argv[3:])
A, B = load(a), load(b)
diff = sorted(k for k in set(A) | set(B) if A.get(k) != B.get(k))
print("MAPCFG keys that differ:", diff, "| expected:", sorted(keys), "| OK" if set(diff) == keys else "| MISMATCH")
for k in diff:
    print("  %s: base %r -> arm %r" % (k, A.get(k), B.get(k)))
files = []
for root, _, fs in os.walk(a):
    for f in fs:
        p = os.path.relpath(os.path.join(root, f), a)
        if p != "mapcfg.py" and "__pycache__" not in p and not filecmp.cmp(os.path.join(a, p), os.path.join(b, p), shallow=False):
            files.append(p)
print("other files that differ:", files or "none")
