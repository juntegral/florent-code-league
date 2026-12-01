"""Count the throw.raid / throw.siege DL lines in local replays: python3 -I marks98.py REPLAY ... [--show N]
Per replay: counts of 'DL throw.raid <method>' and 'DL throw.siege <method>' stdout lines, first round of each, and the
first N siege lines."""
import collections, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

show = 0
args = sys.argv[1:]
if "--show" in args:
    i = args.index("--show"); show = int(args[i + 1]); del args[i:i + 2]
for p in args:
    o = decode.overlays(p)
    c = collections.Counter(); first = {}; ex = []
    for r, uid, text in o["stdout"]:
        for ln in text.splitlines():
            m = re.match(r"DL (throw\.(?:raid|siege)) (\w+) ", ln)
            if m:
                k = m.group(1) + " " + m.group(2)
                c[k] += 1; first.setdefault(k, r)
                if m.group(1) == "throw.siege" and len(ex) < show:
                    ex.append(ln[:140])
    print(os.path.basename(p), " ".join("%s=%d@r%d" % (k, c[k], first[k]) for k in sorted(c)) or "no throw marks")
    for e in ex:
        print("   ", e)
