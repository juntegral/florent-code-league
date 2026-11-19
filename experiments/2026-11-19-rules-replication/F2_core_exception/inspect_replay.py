"""Decode each F2 replay and print the result plus remove events and core lifetimes.
usage: python3 -I inspect_replay.py <replay-dir> <tag>..."""
import json, subprocess, sys, os
REPO = "/home/user/florent-code-league"
rd = sys.argv[1]
for tag in sys.argv[2:]:
    rp = os.path.join(rd, f"F2_{tag}.replay26"); out = os.path.join(rd, f"F2_{tag}.dec.json")
    subprocess.run([sys.executable, "-I", f"{REPO}/tools/replay/decode.py", rp, "--out", out, "--entities"], check=True, stdout=subprocess.DEVNULL)
    d = json.load(open(out)); r = d["result"]
    print(f"== {tag}: winner={r['winner']} win_condition={r['win_condition']} turns={r['turns']} lost={r['lost']}")
    for e in d["events"]:
        if e[1] == "remove": print("  remove event:", e)
    for L in d["lifetimes"]:
        if L["kind"] == "core": print(f"  core id={L['id']} team={L['team']} died={L['died']} hp_min={L['hp_min']} hp_last={L['hp_last']}")
