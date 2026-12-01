"""Extract both teams' orders (experiments/2026-11-29-v61-race extract_sched.py + make_data.py) from the newest new-TF
server game per map (newtf_games.py) and print a per-builder summary (spawn, death, op kinds, first/last op).
  python3 -I experiments/2026-11-30-v77-newtf/extract_all.py OUTDIR MAP:SEAT ...   (SEAT = ours in that game)
Writes OUTDIR/<map>_<seat>_{tf,us}.json and OUTDIR/<map>_<seat>_{tf,us}_data.py."""
import importlib.util, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import newtf_games  # noqa: E402
E = os.path.join(ROOT, "experiments", "2026-11-29-v61-race")
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
G = newtf_games.games()


def ld(p):
    s = importlib.util.spec_from_file_location("m", p)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m.SCHEDS


for arg in sys.argv[2:]:
    m, seat = arg.split(":")
    r = [g for g in G if g["map"] == m and g["seat"] == seat and g["rep"]][-1]
    th = "B" if seat == "A" else "A"
    for who, team in (("tf", th), ("us", seat)):
        j = os.path.join(out, "%s_%s_%s.json" % (m, seat, who))
        subprocess.run([sys.executable, "-I", E + "/extract_sched.py", r["rep"], team, j], check=True, capture_output=True)
        dp = os.path.join(out, "%s_%s_%s_data.py" % (m, seat, who))
        subprocess.run([sys.executable, "-I", E + "/make_data.py", dp, "%s:%s" % (m, j)], check=True, capture_output=True)
        for core, v in ld(dp)[m].items():
            print("%s %s %s core=%s src=%s_g%d %s" % (m, seat, who, core, r["match_id"][:8], r["game"],
                                                     {k: v[k] for k in v if k != "ops"}))
            for b, ops in v["ops"].items():
                kinds = {}
                for a in ops:
                    k = a[2] if a[0] == "b" else a[0]
                    kinds[k] = kinds.get(k, 0) + 1
                print("   b%d n=%d first=%s last=%s %s" % (b, len(ops), ops[0][:3] if ops else None,
                                                         ops[-1][:3] if ops else None, kinds))
