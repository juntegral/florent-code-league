"""Our mines per replay: count laid by r200 / r400 / all, tiles laid more than once, enemy kinds seen, Ti collected r200.
  python3 -I mines.py DECDIR REPLAY:TEAM ..."""
import collections, json, os, subprocess, sys

ROOT = "/home/user/florent-code-league/.claude/worktrees/agent-a02f7e37b651fee65"
out = sys.argv[1]
for arg in sys.argv[2:]:
    rep, team = arg.rsplit(":", 1)
    j = os.path.join(out, os.path.basename(rep) + ".json")
    if not os.path.exists(j):
        subprocess.run(["python3", "-I", os.path.join(ROOT, "tools/replay/decode.py"), rep, "--out", j, "--entities"],
                       capture_output=True)
    d = json.load(open(j))
    ms = [e for e in d["lifetimes"] if e["kind"] == "mine" and e["team"] == team]
    c = collections.Counter((e["x"], e["y"]) for e in ms)
    ek = collections.Counter(e["kind"] for e in d["lifetimes"] if e["team"] != team)
    ti = {rr["r"]: rr[team]["titanium_collected"] for rr in d["rounds"]}
    print("%-34s us=%s mines r100=%d r200=%d r400=%d all=%d relaid=%d  ti200=%s ti400=%s  enemy sent=%d lau=%d spk=%d win=%s r%s" % (
        os.path.basename(rep), team, sum(e["born"] <= 100 for e in ms), sum(e["born"] <= 200 for e in ms),
        sum(e["born"] <= 400 for e in ms), len(ms), sum(v - 1 for v in c.values()), ti.get(200), ti.get(400),
        ek["sentinel"], ek["launcher"], ek["spike"], d["result"]["winner"], d["result"]["turns"]))
