"""Off-switch identity (v33r build): two replays play the same when their turn lists are equal with every bot_output's
exec_time_us dropped. Prints `same` or the first differing turn.
  python3 -I experiments/2026-11-29-v33r/same_play.py A.replay B.replay"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402


def turns(p):
    out = []
    for t in decode.read_replay(p).get("turns", []):
        u2 = []
        for u in t.get("updates", []):
            if "bot_output" in u:
                u = {"bot_output": {k: v for k, v in u["bot_output"].items() if k != "exec_time_us"}}
            u2.append(u)
        out.append(u2)
    return out


a, b = turns(sys.argv[1]), turns(sys.argv[2])
if a == b:
    print("same", len(a))
else:
    k = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
    print("differ at turn", k, "of", len(a), len(b))
