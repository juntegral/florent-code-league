import sys
sys.path.insert(0, "/home/user/florent-code-league/.claude/worktrees/agent-a4c4820a91924c6d7/tools/replay")
import decode as D
seat = sys.argv[1]
r1 = int(sys.argv[2])
for rep in sys.argv[3:]:
    d = D.decode(rep, with_entities=True)
    o = "A" if seat == "B" else "B"
    print("==", rep.split("/")[-1])
    us = sorted((lf["born"], lf["kind"], lf["x"], lf["y"], lf.get("died")) for lf in d["lifetimes"]
                if lf["team"] == seat and lf["born"] <= r1)
    print(" ours:", [u for u in us if u[1] in ("builder_bot", "launcher", "spike", "harvester", "sentinel", "gunner")])
    op = sorted((lf["born"], lf["kind"], lf["x"], lf["y"], lf.get("died")) for lf in d["lifetimes"]
                if lf["team"] == o and lf["born"] <= r1 and lf["kind"] != "conveyor")
    print(" opp:", op[:25])
    print(" ti:", [(r, d["rounds"][r][seat]["titanium"], d["rounds"][r][seat]["titanium_collected"], d["rounds"][r][seat]["units"])
                   for r in range(0, min(r1, len(d["rounds"]) - 1) + 1, 5)])
    for e in d["events"]:
        if e[0] > r1:
            break
        if e[1] in ("stdout", "stdout_error") and e[3] == seat and ("race-drop" in e[5] or "pocket" in e[5]):
            print(" ", e[0], e[5].strip()[:200].replace("\n", " | "))
