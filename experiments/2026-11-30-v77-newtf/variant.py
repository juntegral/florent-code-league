"""Copy a bot folder to UPDIR/NAME and append Python lines to its mapcfg.py (a MAPCFG override to try).
  python3 -I variant.py SRC UPDIR NAME 'MAPCFG["heimaey"] = {...}' ..."""
import os, shutil, sys
src, up, name = sys.argv[1:4]
dst = os.path.join(up, name)
shutil.rmtree(dst, ignore_errors=True)
shutil.copytree(src, dst)
with open(os.path.join(dst, "mapcfg.py"), "a") as f:
    f.write("\n# variant %s (experiments/2026-11-30-v77-newtf/variant.py)\n" % name)
    for line in sys.argv[4:]:
        f.write(line + "\n")
print(dst)
