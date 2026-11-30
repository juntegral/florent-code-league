"""Puppet marks of one local gauntlet game: counts of `pup <event>` lines and the distinct error texts.
  python3 -I marks.py REPLAY [EVENT ...]   (EVENT: print those mark lines in full, e.g. err alt skip)"""
import collections
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

d = decode.decode(sys.argv[1])
show = set(sys.argv[2:])
c = collections.Counter()
errs = collections.Counter()
for e in d["events"]:
    if e[1] not in ("stdout", "stdout_error"):
        continue
    for ln in e[5].splitlines():
        if ln.startswith("pup "):
            k = ln.split()[1]
            c[k] += 1
            if k == "err":
                errs[" ".join(ln.split()[3:])[:90]] += 1
            if k in show:
                print(e[0], e[3], ln[:120])
        elif "Traceback" in ln or "Error" in ln:
            errs["[%s] %s" % (e[3], ln[:90])] += 1
print(dict(c))
for k, v in errs.most_common(12):
    print(v, k)
