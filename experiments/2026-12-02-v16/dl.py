"""Print the v16 DL lines (stdout) of one replay, optionally for one team and a tag prefix.
  python3 -I experiments/2026-12-02-v16/dl.py REPLAY [TEAM a|b] [TAGPREFIX]"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

ov = decode.overlays(sys.argv[1])
team = sys.argv[2].upper() if len(sys.argv) > 2 and sys.argv[2] != "-" else None
pre = sys.argv[3] if len(sys.argv) > 3 else ""
for r, uid, text in ov["stdout"]:
    tm = ov["team"].get(uid)
    if team is not None and str(tm).upper() not in (team, "TEAM." + team):
        continue
    for ln in text.splitlines():
        if ln.startswith("DL ") and ln.split()[3].startswith(pre):
            print(tm, ln)
