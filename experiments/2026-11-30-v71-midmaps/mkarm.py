"""Arm = a copy of an upload-shaped folder with MAPCFG overrides appended (v66 mkarm.py's form, one folder):
  python3 -I mkarm.py UP NAME BASEFOLDER MAP JSON [MAP JSON ...]
JSON lists become tuples (recursively); a value null removes nothing (it is written as None)."""
import json, os, shutil, sys
up, name, base = sys.argv[1:4]
pairs = sys.argv[4:]


def tup(v):
    return tuple(tup(x) for x in v) if isinstance(v, list) else v


src = os.path.join(up, base)
dst = os.path.join(up, name)
shutil.rmtree(dst, ignore_errors=True)
shutil.copytree(src, dst)
with open(os.path.join(dst, 'mapcfg.py'), 'a') as f:
    f.write('\n# arm %s\n' % name)
    for i in range(0, len(pairs), 2):
        ov = {k: tup(v) for k, v in json.loads(pairs[i + 1]).items()}
        f.write('MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n' % (pairs[i], pairs[i], ov))
print('ok', name, pairs)
