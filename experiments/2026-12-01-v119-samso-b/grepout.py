"""grepout.py REPLAY PREFIX [R0 R1]: stdout lines starting with PREFIX, with turn and unit id."""
import sys
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D
rp = D.read_replay(sys.argv[1])
pre = sys.argv[2]
r0 = int(sys.argv[3]) if len(sys.argv) > 3 else 0
r1 = int(sys.argv[4]) if len(sys.argv) > 4 else 10 ** 9
for i, t in enumerate(rp.get("turns", [])):
    if i < r0 or i > r1:
        continue
    for u in t.get("updates", []):
        bo = u.get("bot_output")
        if bo and bo.get("stdout"):
            for ln in bo["stdout"].splitlines():
                if ln.startswith(pre):
                    print(i, bo["id"], ln)
