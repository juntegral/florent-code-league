"""Money marks of H1+ / H6 in local replays (run_set.py OUT_DIR; our team = seat in the name).
  python3 -I ring_marks.py OUT_DIR
Per game: DEF.ringspike (H6 side spikes on enemy spikes reaching our core inlets) and how many had hold_skipped > 0
(the zero-income hold would have kept them back), DEF.bot_spike spiker=1 (H1 answers) and how many with hold_skipped > 0,
DEF.spiker_wait (H1 answer standing but short of titanium)."""
import collections
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

tot = collections.Counter()
for p in sorted(glob.glob(os.path.join(sys.argv[1], "*.r26"))):
    name = os.path.basename(p)[:-4]
    T = name.split("_")[1]
    ov = decode.overlays(p)
    c = collections.Counter()
    for r, uid, text in ov["stdout"]:
        if ov["team"].get(uid) != T:
            continue
        for line in text.splitlines():
            if not line.startswith("DL "):
                continue
            tag = line.split()[3]
            skip = any(w.startswith("hold_skipped=") and w != "hold_skipped=0" for w in line.split())
            if tag == "DEF.ringspike":
                c["ring"] += 1
                c["ring_skip"] += skip
            elif tag == "DEF.bot_spike" and "spiker=1" in line:
                c["spk_ans"] += 1
                c["spk_skip"] += skip
            elif tag == "DEF.spiker_wait":
                c["spk_wait"] += 1
    tot.update(c)
    print(name, " ".join("%s=%d" % (k, c[k]) for k in ("ring", "ring_skip", "spk_ans", "spk_skip", "spk_wait")))
print("TOTAL " + " ".join("%s=%d" % (k, tot[k]) for k in ("ring", "ring_skip", "spk_ans", "spk_skip", "spk_wait")))
