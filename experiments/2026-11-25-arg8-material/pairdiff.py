"""Tasks 2 and 4: our / opponent first divergence between server replays of the same cell.
Placebo = base1 vs base5; arm pairs = arm vs base1 and arm vs base5. Units matched by (kind, birth tile, birth order),
spike shots left out (as experiments/2026-11-22-switch-diag/action_diff.py keyed/first_div). Holdout checked first
(common.load flags it; flagged games are skipped).
  python3 -I experiments/2026-11-25-arg8-material/pairdiff.py"""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
import branch

def keyed(sc, team):
    kinds, key, cnt = {}, {}, collections.Counter()
    for b in sorted(sc["born"][team], key=lambda b: (b[0], b[4])):
        r, kind, x, y, i = b
        k = cnt[(kind, x, y)]; cnt[(kind, x, y)] += 1
        key[str(i)] = (kind, x, y, k); kinds[str(i)] = kind
    out = {}
    for r, units in sc["teams"][team].items():
        c = collections.Counter()
        for uid, acts in units.items():
            if kinds.get(uid) == "spike":
                continue
            for a in acts:
                c[(key.get(uid, ("?", 0, 0, 0)), tuple(a))] += 1
        out[int(r)] = c
    return out

def first_div(a, b):
    for r in range(0, max(list(a) + list(b) + [-1]) + 1):
        if a.get(r, collections.Counter()) != b.get(r, collections.Counter()):
            return r
    return None

def fmt(item):
    (kind, x, y, k), act = item
    return "%s@(%d,%d)#%d %s" % (kind, x, y, k, " ".join(str(v) for v in act))

def diffs(a, b, r):
    ca, cb = a.get(r, collections.Counter()), b.get(r, collections.Counter())
    return sorted(fmt(i) for i in (ca - cb).elements()), sorted(fmt(i) for i in (cb - ca).elements())

def end_round(sc):
    return sc["turns"]

_cache = {}
def script(g):
    if g["gid"] not in _cache:
        _cache[g["gid"]] = branch.build_script(g["path"], g["map"], g["team_id"])
    return _cache[g["gid"]]

def compare(ga, gb):
    """ga = the arm (or base1), gb = reference (base1/base5). Our side = ga seat (same seat for same cell)."""
    assert ga["team_id"] == gb["team_id"] and ga["map"] == gb["map"]
    if ga["seat"] != gb["seat"]:
        return {"seat_mismatch": True, "seat_a": ga["seat"], "seat_b": gb["seat"], "seed_equal": ga["seed"] == gb["seed"],
                "end_a": script(ga)["turns"], "end_b": script(gb)["turns"]}
    seed_equal = ga["seed"] == gb["seed"]
    sa, sb = script(ga), script(gb)
    us, them = ga["seat"], ga["opp_side"]
    oa, ob = keyed(sa, us), keyed(sb, us)
    pa, pb = keyed(sa, them), keyed(sb, them)
    d_us, d_opp = first_div(oa, ob), first_div(pa, pb)
    res = {"r_div": d_us, "r_opp": d_opp,
           "first": "none" if d_us is None and d_opp is None else ("tie" if d_us == d_opp else ("us" if d_opp is None or (d_us is not None and d_us < d_opp) else "opp")),
           "end_a": end_round(sa), "end_b": end_round(sb), "seed_equal": seed_equal}
    if d_us is not None:
        x, y = diffs(oa, ob, d_us)
        res["our_only_arm"], res["our_only_ref"] = x[:6], y[:6]
    if d_opp is not None:
        x, y = diffs(pa, pb, d_opp)
        res["opp_only_arm"], res["opp_only_ref"] = x[:6], y[:6]
    return res

def main():
    gs, ops = common.load()
    print("$ python3 -I experiments/2026-11-25-arg8-material/pairdiff.py  (%d games)" % len(gs), flush=True)
    by = {(g["arm"], g["team"], g["map"]): g for g in gs}
    teams = sorted({g["team"] for g in gs})
    out = []
    for t in teams:
        for m in common.MAPS:
            for arm, ref in (("base5", "base1"), ("hold", "base1"), ("ring", "base1"), ("risk", "base1"),
                             ("hold", "base5"), ("ring", "base5"), ("risk", "base5")):
                ga, gb = by.get((arm, t, m)), by.get((ref, t, m))
                if not ga or not gb:
                    print("missing", arm, ref, t, m); continue
                if ga["holdout"] or gb["holdout"]:
                    out.append({"team": t, "map": m, "arm": arm, "ref": ref, "holdout": ga["holdout"] or gb["holdout"]}); continue
                try:
                    r = compare(ga, gb)
                except Exception as e:
                    print("EXIT 1 compare %s %s %s %s: %r" % (arm, ref, t, m, e)); continue
                r.update({"team": t, "map": m, "arm": arm, "ref": ref, "seat": ga["seat"], "seat_a": ga["seat"], "seat_b": gb["seat"], "win_a": ga["d"], "win_b": gb["d"],
                          "cond_a": ga["cond"], "cond_b": gb["cond"], "gid_a": ga["gid"], "gid_b": gb["gid"]})
                out.append(r)
        print("done", t, flush=True)
    with open(os.path.join(common.HERE, "pairs.jsonl"), "w") as fh:
        for r in out:
            fh.write(json.dumps(r) + "\n")
    print("wrote pairs.jsonl rows:", len(out))

main()
