import json, os, sys
sys.path.insert(0, "/home/user/florent-code-league/experiments/2026-11-29-server-v31v32")
import common
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode
H = common.holdout.Holdout()
L = json.load(open("/home/user/florent-code-league/experiments/2026-11-29-v35-losses/losses.json"))
rows = {json.loads(l)["gid"]: json.loads(l) for l in open(os.path.join(common.ROOT, "ops", "scoreboard_rows.jsonl"))}
for g in L:
    r = rows[g["gid"]]; assert r["map"] not in common.FORBID and not H.why(r["match_id"], r["map"], common.OUR_ID)
    D = decode.decode(os.path.join(common.REPLAYS, g["gid"] + ".replay26"), False); rd = D["rounds"]; S = r["seat"]; E = "B" if S == "A" else "A"
    N = len(rd)
    def first(T, k, v): return next((i for i in range(N) if rd[i][T][k] >= v), None)
    print("%-10s %-8s %-6s %4d vcol150 %4d/%4d  firstammo>=40 us %s them %s  ti>=60@r<150 rounds %d  maxti<150 %d" % (
        g["opp"][:10], g["map"], g["cond"][:6], N, rd[min(150,N-1)][S]["voltium_collected"], rd[min(150,N-1)][E]["voltium_collected"],
        first(S, "ammo", 40), first(E, "ammo", 40), sum(1 for i in range(min(150,N)) if rd[i][S]["titanium"] >= 60), max(rd[i][S]["titanium"] for i in range(10, min(150,N)))))
