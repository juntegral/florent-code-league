"""v100u: play one candidate (ev100u.candidates) in its seat against the idle bot, keep the replay only long enough to
compare it with the server game: first round whose (collected, harvesters, stored) differs from SERVER_ROUNDS.json, and
the first op per builder whose round / tile differs from the candidate's order (extract_sched.py of the local replay).
  python3 -I diag.py BASE SCR DATA.py REMOVES.json SEAT CAND SERVER_ROUNDS.json SERVER_EXTRACT.json"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import ev100u  # noqa: E402

base, scr, data, remf, seat, cand, srv = sys.argv[1:8]
cands, _ = ev100u.candidates(data, json.load(open(remf)))
s = cands[(seat, cand)]
import copy, shutil  # noqa: E402
sc = copy.deepcopy(ev100u.SCHEDS_V100T)
sc[ev100u.M][ev100u.CORES[seat]] = s
d = os.path.join(scr, "c", "diag_" + seat + cand)
shutil.rmtree(d, ignore_errors=True)
shutil.copytree(base, d)
open(os.path.join(d, "race_sched_v100t.py"), "w").write("SCHEDS_V100T = %r\n" % (sc,))
os.makedirs(os.path.join(scr, "idle"), exist_ok=True)
open(os.path.join(scr, "idle", "main.py"), "w").write(ev100u.IDLE)
rep = os.path.join(scr, "diag_%s%s.replay26" % (seat, cand))
a, b = (d, os.path.join(scr, "idle")) if seat == "A" else (os.path.join(scr, "idle"), d)
subprocess.run([ev100u.FCODE, "run", a, b, os.path.join(ev100u.MAPS, "varanger.map26"), "--seed", "1", "--tle", "10",
                "--json", "--replay", rep], capture_output=True, text=True, timeout=3600)
dd = ev100u.decode.decode(rep, with_entities=True)
sr = json.load(open(srv))
for i, r in enumerate(dd["rounds"]):
    x = r[seat]
    t = [x["titanium_collected"], x["kinds"].get("harvester", 0), x["titanium"]]
    if i < len(sr) and t != sr[i][2]:
        print("first round differing from server TF:", i, "local", t, "server", sr[i][2])
        break
ex = os.path.join(scr, "diag.json")
subprocess.run([sys.executable, "-I", os.path.join(ROOT, "experiments", "2026-11-29-v61-race", "extract_sched.py"), rep, seat,
                ex], capture_output=True, text=True)
os.remove(rep)
shutil.rmtree(d, ignore_errors=True)
loc = json.load(open(ex))
print("local spawns", loc.get("spawns"), "deaths", loc.get("deaths"))
srvx = json.load(open(sys.argv[8]))      # extract_sched.py of the server replay (seat B only: same coordinates)
for k in sorted(srvx["sched"], key=int):
    w = [tuple(a) for a in srvx["sched"][k]]
    g = [tuple(a) for a in loc["sched"].get(k, [])]
    j = next((j for j in range(min(len(w), len(g))) if w[j] != g[j]), None)
    if j is None and len(w) == len(g):
        print("builder", k, "same", len(w))
    else:
        j = min(len(w), len(g)) if j is None else j
        print("builder", k, "first diff at", j, "server", w[j:j + 4], "local", g[j:j + 4])
