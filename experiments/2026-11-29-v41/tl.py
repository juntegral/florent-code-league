"""v41 diagnosis: timeline of one game for team T from the replay: every 10 rounds Ti, ammo, core HP, our turrets/builders,
enemy turrets within Chebyshev R of our core; who damaged our core (by shooter kind and position, per 20-round bucket);
every turret placed within R of either core (round, team, kind, pos, dir, died).
  python3 -I experiments/2026-11-29-v41/tl.py REPLAY T [R=10]"""
import collections, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402
rep, T = sys.argv[1], sys.argv[2]
R = int(sys.argv[3]) if len(sys.argv) > 3 else 10
E = "B" if T == "A" else "A"
D = decode.decode(rep, True)
core = [(l["x"], l["y"]) for l in D["lifetimes"] if l["kind"] == "core" and l["team"] == T][0]
cd = lambda x, y: max(max(core[0] - x, 0, x - core[0] - 1), max(core[1] - y, 0, y - core[1] - 1))
TUR = ("gunner", "sentinel", "spike", "breach", "launcher")
print("core", core, "result", D["result"]["winner"], D["result"]["win_condition"], D["result"].get("turns"))
for x in D["rounds"]:
    if x["r"] % 10 == 0:
        a, b = x[T], x[E]
        print("r%3d Ti=%4d ammo=%4d hp=%3d my=%s | en Ti=%d ammo=%d kinds=%s" % (x["r"], a["titanium"], a["ammo"], a["core_hp"],
              {k: v for k, v in a["kinds"].items() if k not in ("core",)}, b["titanium"], b["ammo"],
              {k: v for k, v in b["kinds"].items() if k in TUR + ("builder_bot",)}))
print("-- turrets within %d of our core" % R)
for l in sorted(D["lifetimes"], key=lambda l: l["born"]):
    if l["kind"] in TUR and cd(l["x"], l["y"]) <= R:
        print("  b%3s d%4s %s %-8s (%2d,%2d) d=%d dir=%s hpmin=%s" % (l["born"], l["died"], l["team"], l["kind"], l["x"], l["y"],
              cd(l["x"], l["y"]), l["dir"], l["hp_min"]))
print("-- damage to our core by 20-round bucket: shooter kind@pos")
fires = collections.defaultdict(list)
for e in D["events"]:
    if e[1] == "fire":
        fires[e[0]].append(e)
dmg = collections.Counter()
for e in D["events"]:
    if e[1] == "damage" and e[3] == T and e[4] == "core":
        sh = [f for f in fires[e[0]] if f[2] == E and (f[6], f[7]) == (e[5], e[6])]
        k = "%s@%d,%d" % (sh[0][3], sh[0][4], sh[0][5]) if sh else "?"
        dmg[(e[0] // 20 * 20, k)] += -e[7]
for k in sorted(dmg):
    print("  r%3d %-22s %d" % (k[0], k[1], dmg[k]))
print("-- our fire count by kind, per 50 rounds")
fc = collections.Counter((f[0] // 50 * 50, f[3]) for r in fires for f in fires[r] if f[2] == T)
print("  ", sorted(fc.items()))
