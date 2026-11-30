"""Per local game of res*.jsonl (run70.py): the winner, then at the TF horizon (the round TF killed our core on the server:
fano 118, tjorn 434, lofoten 232) and r1000-or-end: our core HP, Ti collected us/them, TF builders killed by our mines,
TF sentinels placed and core hits taken. Our seat = the side that is not a tfp* folder (else B).
  python3 -I summ.py SCRATCH_REPLAYS RES.jsonl [...]"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode
HOR = {"fano": 118, "tjorn": 434, "lofoten": 232}
rep = sys.argv[1]
for f in sys.argv[2:]:
    for l in open(f):
        g = json.loads(l)
        us = "A" if "tfp" in g["B"] or "tfx" in g["B"] else "B"
        th = "B" if us == "A" else "A"
        d = decode.decode(os.path.join(rep, g["tag"] + ".replay26"))
        R = d["rounds"]
        h = min(HOR.get(g["map"], 200), len(R) - 1)
        mines = sum(1 for e in d["events"] if e[1] == "mine" and any(
            x[1] == "place" and x[2] == e[2] and x[3] == us for x in d["events"][:1]) is False)
        mk = sum(1 for e in d["events"] if e[1] == "mine")
        sen = sum(1 for e in d["events"] if e[1] == "place" and e[3] == th and e[4] == "sentinel" and e[0] <= h)
        hits = sum(1 for e in d["events"] if e[1] == "damage" and e[3] == us and e[4] == "core" and e[0] <= h)
        print("%-48s win=%s r%s | h%d core %d Ti %d/%d sen %d hits %d mines %d | end Ti %s/%s" % (
            g["tag"][:48], "us" if g["winner"] == us else "TH" if g["winner"] else "-", g["turns"], h, R[h][us]["core_hp"],
            R[h][us]["titanium_collected"], R[h][th]["titanium_collected"], sen, hits, mk,
            g["tiA" if us == "A" else "tiB"], g["tiB" if us == "A" else "tiA"]))
