"""Our DL marks from a local replay: tag counts, and optional grep. python3 marks.py REPLAY [TEAM] [TAGPREFIX ...]"""
import collections
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

path = sys.argv[1]
team = sys.argv[2] if len(sys.argv) > 2 else "A"
pref = sys.argv[3:]
ov = decode.overlays(path)
cnt = collections.Counter()
for r, uid, text in ov["stdout"]:
    if ov["team"].get(uid) != team:
        continue
    for line in text.splitlines():
        if not line.startswith("DL "):
            continue
        parts = line.split()
        tag = parts[3]
        cnt[tag] += 1
        if pref and any(tag.startswith(p) for p in pref):
            print(line)
if not pref:
    for k, v in sorted(cnt.items(), key=lambda x: -x[1]):
        print("%6d %s" % (v, k))
