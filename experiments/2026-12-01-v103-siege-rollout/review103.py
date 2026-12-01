"""User review of a server game (v103 3절): enemy units on my side and my response, my raiders' arrival, both sides'
harvester order (the expansion path), my spikes / conveyors / harvesters over time.
  python3 -I review103.py REPLAY US_SEAT [PIT_X0 PIT_X1]     (sognefjord: the pit is x 17-18)"""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

rep, us = sys.argv[1], sys.argv[2]
px0, px1 = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (17, 18)
them = "B" if us == "A" else "A"
d = D.decode(rep, with_entities=True)
ev = d["events"]
life = d.get("entities") or d.get("life") or {}
mine_side = (lambda x: x < px0) if us == "A" else (lambda x: x > px1)
cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
print("cores", cores, "keys", [k for k in d if k != "events"])


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


# 1. enemy units and structures on my side, my answer
alive = {}
first_enemy_bot_side = None
enemy_spk = []
for e in ev:
    if e[1] == "place" and e[3] == them and e[4] == "spike" and mine_side(e[5]):
        enemy_spk.append({"r": e[0], "id": e[2], "xy": (e[5], e[6]), "died": None, "ans": None})
    if e[1] == "place" and e[3] == them and e[4] in ("launcher", "barrier", "mine", "sentinel", "gunner") and mine_side(e[5]):
        print("enemy %s on my side r%d %s" % (e[4], e[0], (e[5], e[6])))
by_id = {s["id"]: s for s in enemy_spk}
for e in ev:
    if e[1] == "remove" and e[2] in by_id:
        by_id[e[2]]["died"] = e[0]
    if e[1] == "place" and e[3] == us and e[4] == "spike":
        for s in enemy_spk:
            if s["ans"] is None and e[0] >= s["r"] and cheb((e[5], e[6]), s["xy"]) <= 1:
                s["ans"] = e[0]
print("\n# 1. enemy spikes on my side: r tile d(core) died answer(my spike Cheb1)")
for s in enemy_spk[:30]:
    print("  r%d %s d=%d died=%s ans=%s" % (s["r"], s["xy"], cheb(s["xy"], cores[us]), s["died"], s["ans"]))
# enemy builders entering my side (path from life rows)
lf = d.get("lifetimes") or {}
rows = lf.values() if isinstance(lf, dict) else lf
eb = []
for row in rows:
    if row["team"] == them and row["kind"] == "builder_bot":
        p = [(r, x, y) for r, x, y in row.get("path", [])]
        on = [r for r, x, y in p if mine_side(x)]
        if on:
            eb.append((on[0], row["id"], row["born"], row["died"], len(on)))
print("\n# 1b. enemy builders on my side: first round, id, born, died, rounds on my side")
for t in sorted(eb):
    print("  r%d id%d born r%d died %s on=%d" % t)
# my builders killed
print("\n# my builders lost (round, tile):", [(e[0], e[5], e[6]) for e in ev if e[1] == "remove" and e[3] == us
                                                and e[4] == "builder_bot"][:20])
# 2. my builders on the enemy side, my launchers
mb = []
for row in rows:
    if row["team"] == us and row["kind"] == "builder_bot":
        on = [r for r, x, y in row.get("path", []) if not mine_side(x) and not (px0 <= x <= px1)]
        if on:
            mb.append((on[0], row["id"], row["born"], row["died"]))
print("\n# 2. my builders on the enemy side (first round, id, born, died):", sorted(mb))
for tm in (us, them):
    print("launchers %s:" % tm, [(e[0], e[5], e[6]) for e in ev if e[1] == "place" and e[3] == tm and e[4] == "launcher"][:8])
# 3. harvester order
for tm in (them, us):
    hv = [(e[0], (e[5], e[6])) for e in ev if e[1] == "place" and e[3] == tm and e[4] == "harvester"]
    print("\n# 3. harvesters %s (first 16):" % tm, hv[:16])
# 4. my and their counts over time
for tm in (us, them):
    cnt = {}
    for R in (50, 100, 150, 200, 300, 500):
        live = {}
        for e in ev:
            if e[0] > R:
                break
            if e[1] == "place" and e[3] == tm:
                live[e[2]] = e[4]
            elif e[1] == "remove":
                live.pop(e[2], None)
        k = {}
        for v in live.values():
            k[v] = k.get(v, 0) + 1
        cnt[R] = {a: k.get(a, 0) for a in ("conveyor", "harvester", "spike", "builder_bot", "barrier", "mine", "launcher")}
    print("\n# 4. %s live at r:" % tm)
    for R, v in cnt.items():
        print("  r%d %s" % (R, v))
    built = {}
    for e in ev:
        if e[1] == "place" and e[3] == tm and e[0] <= 200:
            built[e[4]] = built.get(e[4], 0) + 1
    print("  built by r200:", built)
