"""For each failed opponent spike build (spike-reactive local_guard / home_clear branches, window): did the same unit
have a failed move earlier (a puppet builder whose move failed stays off its recorded path: later moves raise
'not a cardinal step', tools/replay/branch.py:221-226,260-264), or was it on its recorded path?"""
import json, os, re, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode
HERE = os.path.dirname(os.path.abspath(__file__))
games = json.load(open(os.path.join(HERE, "games.json")))
PF = re.compile(r"PUPPET_FAIL r(\d+) id(\d+) \['(\w+)'(?:, '(\w+)')?")
for alt in ("local_guard", "home_clear"):
    after_move_fail = other = 0
    for g in games:
        rp = decode.read_replay(os.path.join(HERE, "react", g["gid"], alt + ".replay26"))
        mf = {}
        for r, t in enumerate(rp["turns"]):
            for u in t["updates"]:
                if "bot_output" not in u:
                    continue
                for m in PF.finditer(u["bot_output"].get("stdout", "") or ""):
                    rr, uid = int(m.group(1)), m.group(2)
                    if m.group(3) == "move":
                        mf.setdefault(uid, rr)
                    elif m.group(3) == "build" and m.group(4) == "spike" and g["R"] < rr <= g["R"] + 25:
                        if uid in mf and mf[uid] < rr:
                            after_move_fail += 1
                        else:
                            other += 1
    print("%-12s failed opp spike builds: after an earlier failed move of the same unit %d, otherwise %d" % (
        alt, after_move_fail, other))
