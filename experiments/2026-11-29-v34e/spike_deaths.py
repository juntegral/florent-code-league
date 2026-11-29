"""Why do our builders die to enemy spikes? Per death (v32 server games, rows.jsonl of ../2026-11-29-v32-losses, not held out):
how it came into reach (walked in after the spike stood / spike placed beside it), rounds in reach, hits, what it was doing.
python3 -I spike_deaths.py [losses|all]"""
import json, os, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-server-v31v32"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-27-cut-count"))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import common  # noqa
import cutlib as CL  # noqa
from holdout import Holdout  # noqa
cheb = CL.cheb
mode = sys.argv[1] if len(sys.argv) > 1 else "losses"
HO = Holdout()
tot = Counter(); acts = Counter(); tgt = Counter(); rows_out = []
for l in open(os.path.join(ROOT, "experiments", "2026-11-29-v32-losses", "rows.jsonl")):
    r = json.loads(l)
    if mode == "losses" and r.get("result") != 0.0: continue
    if HO.why(r["gid"].rsplit("_game_", 1)[0], r["map"], r.get("opp_id")): continue
    path = os.path.join(common.REPLAYS, r["gid"] + ".replay26")
    if not os.path.isfile(path): continue
    S = r["seat"]; E = "B" if S == "A" else "A"
    ctx = CL.Ctx(path)
    place = {}
    for e in ctx.D["events"]:
        if e[1] == "place": place[(e[0], e[5], e[6])] = (e[3], e[4])
    bact = {}
    for e in ctx.D["events"]:
        if e[1] in ("build_action", "heal", "attack") and e[3] == S:
            bact.setdefault(e[2], []).append((e[0], e[1], e[6], e[7]))
    esp = ctx.spikes[E]
    core = ctx.core[S]
    for b in ctx.bots[S]:
        if b["died"] is None or b["died"] >= ctx.N - 1: continue
        d = b["died"]; pos = ctx.bpos[b["id"]]
        p = pos.get(d - 1) or (b["last_x"], b["last_y"])
        if ctx.cause(d, b["id"], S, p[0], p[1]) != "spike": continue
        killers = [s for s in esp if CL.Ctx.alive(s, d - 1) and cheb((s["x"], s["y"]), p) <= 1]
        k = min(killers, key=lambda s: s["born"]) if killers else None
        # first round of the final continuous stay in reach of any live enemy spike
        def inreach(rr):
            q = pos.get(rr)
            return q is not None and any(CL.Ctx.alive(s, rr) and cheb((s["x"], s["y"]), q) <= 1 for s in esp)
        rr = d - 1
        while rr - 1 >= b["born"] and inreach(rr - 1): rr -= 1
        entry = rr
        q0 = pos.get(entry - 1); q1 = pos.get(entry)
        moved_in = q0 is not None and q0 != q1
        spk_before = [s for s in esp if CL.Ctx.alive(s, entry - 1) and q1 and cheb((s["x"], s["y"]), q1) <= 1]
        how = "walked_in" if (moved_in and spk_before) else ("spike_placed_beside" if not spk_before else "other")
        hits = sum(1 for (rr2, i) in ctx.dmg if i == b["id"] and entry <= rr2 <= d)
        stay = d - entry
        a = [x for x in bact.get(b["id"], []) if entry - 2 <= x[0] <= d]
        kinds = []
        for (ra, ak, tx, ty) in a:
            pk = place.get((ra, tx, ty))
            kinds.append(ak + ":" + (pk[1] if pk else "?"))
        dist_core = min(cheb(p, c) for c in core)
        prior_in = sum(1 for rr2 in range(max(b["born"], d - 60), entry) if inreach(rr2))
        rec = {"gid": r["gid"][-14:], "opp": r["opp"][:10], "map": r["map"], "res": r["result"], "bot": b["id"], "born": b["born"], "died": d,
               "how": how, "stay": stay, "hits": hits, "core_d": dist_core, "spike_age": (entry - k["born"]) if k else None,
               "acts": Counter(kinds).most_common(4), "npos": len(set(pos.get(x) for x in range(entry, d))), "prior_in60": prior_in,
               "same_spike_kills": None, "kid": k["id"] if k else None}
        rows_out.append(rec)
        tot[how] += 1
        for x in kinds: acts[x] += 1
# spikes that killed more than one of our builders
kc = Counter((x["gid"], x["kid"]) for x in rows_out)
for x in rows_out: x["same_spike_kills"] = kc[(x["gid"], x["kid"])]
for x in rows_out: print(json.dumps(x))
print("TOTAL", len(rows_out), dict(tot))
print("acts in reach", acts.most_common(12))
print("stay hist", sorted(Counter(min(x["stay"], 20) for x in rows_out).items()))
print("npos hist", sorted(Counter(x["npos"] for x in rows_out).items()))
print("spike_age_at_entry hist", sorted(Counter((x["spike_age"] // 10 * 10) if x["spike_age"] is not None and x["spike_age"] >= 0 else -1 for x in rows_out).items()))
print("deaths by spikes that killed >1:", sum(1 for x in rows_out if x["same_spike_kills"] > 1), "spikes:", sum(1 for v in kc.values() if v > 1))
print("core_d hist", sorted(Counter(x["core_d"] for x in rows_out).items()))
print("prior_in60>0:", sum(1 for x in rows_out if x["prior_in60"] > 0))
