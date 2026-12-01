"""v83: play each seat's order vs an idle bot (economy alone; evalsched.Evaluator) on varanger / inari / oresund.
DATA files are make_data outputs (one seat each). Prints (Ti collected, Ti stored, tracebacks) per seat.
  python3 -I evalnew.py BASE SCR DATA.py ..."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-v62-race-opt"))
from evalsched import Evaluator, load_scheds  # noqa: E402
base, scr = sys.argv[1], sys.argv[2]
files = [f for f in sys.argv[3:] if f.endswith(".py")]
sc = load_scheds(os.path.join(ROOT, "bots", "v15", "race_sched_data.py"))
ev = Evaluator(base, scr, sc)
cands = []
for f in files:
    for m, d in load_scheds(f).items():
        for core, seat in d.items():
            cands.append((m, core, seat, f))
t = time.time()
res = ev.run([(m, c, s) for m, c, s, _ in cands])
for (m, c, s, f), r in zip(cands, res):
    print(m, c, os.path.basename(f), "server", s["final"], "local", r)
print("secs", int(time.time() - t))
