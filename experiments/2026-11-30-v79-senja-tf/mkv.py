"""mkv.py UPDIR NAME 'python appended to mapcfg.py' [BASE=v75]: copy UPDIR/BASE to UPDIR/NAME and append the text."""
import os, shutil, sys
up, name, text = sys.argv[1:4]
base = sys.argv[4] if len(sys.argv) > 4 else "v75"
d = os.path.join(up, name)
shutil.rmtree(d, ignore_errors=True)
shutil.copytree(os.path.join(up, base), d)
with open(os.path.join(d, "mapcfg.py"), "a") as f:
    f.write("\n" + text + "\n")
print(name, "ok")
