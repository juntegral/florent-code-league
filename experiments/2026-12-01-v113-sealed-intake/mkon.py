"""Copy an mkup.py upload folder (OFF) to ON with the v113 MAPCFG lines appended to the v75 entry's mapcfg.py
(the lines bots/v15/mapcfg.py carries commented out). usage: python3 mkon.py OFF_DIR ON_DIR"""
import os, shutil, sys

LINES = '\nMAPCFG["inari@2,11"] = {"race.alt": "v113"}\nMAPCFG["inari@40,11"] = {"race.alt": "v113"}\n'
src, dst = sys.argv[1:3]
shutil.rmtree(dst, ignore_errors=True)
shutil.copytree(src, dst)
p = os.path.join(dst, "v75", "mapcfg.py")
open(p, "a").write(LINES)
print(p)
