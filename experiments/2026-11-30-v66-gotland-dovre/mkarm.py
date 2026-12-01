"""copy UP/cur/v65log to UP/NAME/v65log (and v65) and append MAPCFG overrides: mkarm.py UP NAME BASE MAP JSON [MAP JSON ...]
JSON values: lists become tuples (recursively)."""
import json, os, shutil, sys
up, name, base = sys.argv[1:4]
pairs = sys.argv[4:]


def tup(v):
    return tuple(tup(x) for x in v) if isinstance(v, list) else v


for ent in ('v65log', 'v65'):
    src = os.path.join(up, base, ent)
    dst = os.path.join(up, name, ent)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src, dst)
    with open(os.path.join(dst, 'mapcfg.py'), 'a') as f:
        f.write('\n# arm %s\n' % name)
        for i in range(0, len(pairs), 2):
            ov = {k: tup(v) for k, v in json.loads(pairs[i + 1]).items()}
            f.write('MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n' % (pairs[i], pairs[i], ov))
print('ok', name)
