"""v88: our stdout lines from a local replay (decode.overlays), one team, optional regex filter and round window.
  python3 -I logs88.py REPLAY TEAM [REGEX] [R0] [R1]"""
import collections
import re
import sys
import os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

o = decode.overlays(sys.argv[1])
team = sys.argv[2]
rx = re.compile(sys.argv[3]) if len(sys.argv) > 3 else None
r0 = int(sys.argv[4]) if len(sys.argv) > 4 else 0
r1 = int(sys.argv[5]) if len(sys.argv) > 5 else 10 ** 6
cnt = collections.Counter()
for r, uid, text in o["stdout"]:
    if o["team"].get(uid) != team or not (r0 <= r <= r1):
        continue
    for ln in text.splitlines():
        key = " ".join(ln.split()[:3])
        cnt[key] += 1
        if rx and rx.search(ln):
            print(r, uid, ln[:220])
if not rx:
    for k, n in cnt.most_common(60):
        print(n, k)
