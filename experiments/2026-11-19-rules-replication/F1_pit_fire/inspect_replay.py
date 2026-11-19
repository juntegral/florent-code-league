"""Print replay header (game mode, pit) and the combat events (fire/damage/remove) of the first 40 rounds."""
import json, sys, subprocess, os
rep, out = sys.argv[1], sys.argv[2]
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
subprocess.run([sys.executable, "-I", os.path.join(root, "tools/replay/decode.py"), rep, "--out", out, "--entities"], check=True)
d = json.load(open(out))
h = d["header"]
print("header:", {k: h[k] for k in h if k != "rows"})
print("result:", {k: d["result"][k] for k in ("winner", "win_condition", "turns") if k in d["result"]})
for e in d["events"]:
    if e[0] <= 40 and e[1] not in ("place",):
        print("event:", e)
for e in d["events"]:
    if e[0] <= 40 and e[1] == "place":
        print("event:", e)
