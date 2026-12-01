"""look.py REPLAY TEAM(a|b) R0 R1 [ID]: per turn the S_ENEMY word (unpacked) of TEAM, and stdout / moves of ID."""
import json, sys
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D
rp = D.read_replay(sys.argv[1])
team, r0, r1 = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
uid = int(sys.argv[5]) if len(sys.argv) > 5 else None


def unpack_enemy(v):
    return (v & 63, (v >> 6) & 63, (v >> 12) & 1, (v >> 13) & 63, (v >> 19) & 63, (v >> 28) & 1, (v >> 25) & 7)


for i, t in enumerate(rp.get("turns", [])):
    if i < r0 or i > r1:
        continue
    out = []
    for u in t.get("updates", []):
        if "update_players" in u:
            pl = u["update_players"]["players"].get(team)
            if pl and "communication" in pl:
                en = unpack_enemy(pl["communication"][1])
                out.append("S_ENEMY t=(%d,%d) v=%d k=%d" % (en[3], en[4], en[5], en[6]))
        if uid is not None:
            for k, v in u.items():
                if isinstance(v, dict) and v.get("id") == uid and k != "bot_output":
                    out.append("%s %s" % (k, json.dumps(v)[:120]))
                if k == "bot_output" and v.get("id") == uid and v.get("stdout"):
                    out.append("OUT " + v["stdout"].strip().replace("\n", " | ")[:300])
    print(i, " ; ".join(out))
