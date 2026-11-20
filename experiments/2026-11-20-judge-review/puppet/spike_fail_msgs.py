"""Error texts of failed opponent spike builds in the spike-reactive local_guard / home_clear branches (window)."""
import json, os, re, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode
HERE = os.path.dirname(os.path.abspath(__file__))
games = json.load(open(os.path.join(HERE, "games.json")))
for alt in ("local_guard", "home_clear"):
    c = {}
    for g in games:
        rp = decode.read_replay(os.path.join(HERE, "react", g["gid"], alt + ".replay26"))
        for r, t in enumerate(rp["turns"]):
            if not (g["R"] < r <= g["R"] + 25):
                continue
            for u in t["updates"]:
                so = u.get("bot_output", {}).get("stdout", "") if "bot_output" in u else ""
                for line in so.splitlines():
                    if "PUPPET_FAIL" in line and "'build', 'spike'" in line:
                        msg = line.split("]", 1)[1].strip()
                        c[msg] = c.get(msg, 0) + 1
    print(alt, c)
