"""Stack tracing on a replay (DistributeResources moves carry a resource_id): which stacks reach the team's core by the
last round, and per building tile of the team the last round a stack that does reach the core left that tile (after it
the tile carries nothing that counts: removing it then costs no collected Ti, unless the removal changes a splitter's
choices upstream). Prints the team's building tiles alive at round R (default 970) sorted by that last useful round.
  python3 -I trace.py REPLAY TEAM CX CY [R]"""
import collections, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D  # noqa: E402

path, T = sys.argv[1], sys.argv[2]
cx, cy = int(sys.argv[3]), int(sys.argv[4])
R = int(sys.argv[5]) if len(sys.argv) > 5 else 970
core = {(cx + dx, cy + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
rp = D.read_replay(path)
ents, alive_at = {}, {}
path_of = collections.defaultdict(list)     # resource_id -> [(round, from, to)]
for r, turn in enumerate(rp.get("turns", [])):
    for u in turn.get("updates", []):
        if "place_entity" in u:
            e = u["place_entity"].get("entity", {})
            ents[e.get("id", 0)] = (D._pos(e.get("position")), D._kind_of(e), D.team_name(e.get("team", 0)))
        elif "remove_entity" in u:
            ents.pop(u["remove_entity"].get("id", 0), None)
        elif "distribute_resources" in u:
            for m in u["distribute_resources"].get("moves", []):
                path_of[m.get("resource_id", 0)].append((r, D._pos(m.get("from")), D._pos(m.get("to"))))
    if r == R:
        alive_at = {p: k for p, k, t in ents.values() if t == T and k not in ("builder_bot", "core")}
useful_last = collections.defaultdict(lambda: -1)
any_last = collections.defaultdict(lambda: -1)
n_use = n_lost = 0
for rid, mv in path_of.items():
    ok = any(to in core for _, _, to in mv)
    if ok:
        n_use += 1
    else:
        n_lost += 1
    for r, fr, to in mv:
        any_last[fr] = max(any_last[fr], r)
        if ok:
            useful_last[fr] = max(useful_last[fr], r)
print("stacks reaching the core", n_use, "not reaching", n_lost)
rows = sorted(alive_at.items(), key=lambda kv: (useful_last[kv[0]], kv[0]))
for p, k in rows:
    print("%-10s %-9s last_useful %4d last_any %4d" % (p, k, useful_last[p], any_last[p]))
