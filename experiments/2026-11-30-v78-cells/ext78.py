"""Extract one team's order from a server game (v61 extract_sched.py + make_data.py) and print a per-builder summary.
  python3 -I experiments/2026-11-30-v78-cells/ext78.py OUTDIR MAP GAME TEAM [GAME TEAM ...]
GAME = <match8>_g<k> (matched in the scout replay cache). Writes OUTDIR/<map>_<game>_<team>.json / _data.py."""
import glob, importlib.util, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
E = os.path.join(ROOT, "experiments", "2026-11-29-v61-race")
REP = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"
out, m = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)


def ld(p):
    s = importlib.util.spec_from_file_location("m", p)
    mm = importlib.util.module_from_spec(s)
    s.loader.exec_module(mm)
    return mm.SCHEDS


args = sys.argv[3:]
for gi in range(0, len(args), 2):
    g, team = args[gi], args[gi + 1]
    mid, k = g.split("_g")
    rep = glob.glob(os.path.join(REP, "%s*_game_%s.replay26" % (mid, k)))[0]
    j = os.path.join(out, "%s_%s_%s.json" % (m, g, team))
    subprocess.run([sys.executable, "-I", E + "/extract_sched.py", rep, team, j], check=True, capture_output=True)
    dp = os.path.join(out, "%s_%s_%s_data.py" % (m, g, team))
    subprocess.run([sys.executable, "-I", E + "/make_data.py", dp, "%s:%s" % (m, j)], check=True, capture_output=True)
    for core, v in ld(dp)[m].items():
        print("%s %s %s core=%s %s" % (m, g, team, core, {kk: v[kk] for kk in v if kk not in ("ops",)}))
        for b, ops in v["ops"].items():
            kinds = {}
            for a in ops:
                kk = a[2] if a[0] == "b" else a[0]
                kinds[kk] = kinds.get(kk, 0) + 1
            hv = [(a[1], a[3], a[4]) for a in ops if a[0] == "b" and a[2] == "harvester"]
            print("   b%d n=%d first=%s last=%s %s harv=%s" % (b, len(ops), ops[0][:3] if ops else None,
                                                             ops[-1][:3] if ops else None, kinds, hv[:12]))
