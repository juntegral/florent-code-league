"""Blackout decode (v72): where the siege builders of Clankers / Coreflood stand and walk near the victim's core.
Games: our server games v>=MINV vs Clankers / Coreflood (ops/scoreboard_rows.jsonl) and the top-7 games of
experiments/2026-11-29-map-plans/games_index.jsonl with Clankers vs VICTIM (e.g. Merch). Held-out games refused
(tools/replay/holdout.py). Per (map, victim seat): the attacker's spike tiles at Chebyshev <= D of the victim core by
r<=RMAX, the tiles its builder stood on to build them (build_action), the tiles its builders walked through at d<=D
(visits = builder-rounds), the first tile each builder reached at d<=D (entry), and the victim's mine kills.
  python3 -I blk.py MAPS ours|VICTIM [D] [RMAX] [-g]   (-g: one line per game)"""
import collections, json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
import decode
from holdout import Holdout
H = Holdout(ROOT)
SCR = "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad"
REP = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"
OUT = SCR + "/v72/dec"
os.makedirs(OUT, exist_ok=True)
args = [a for a in sys.argv[1:] if not a.startswith("-")]
maps = args[0].split(",")
WHO = args[1]
D = int(args[2]) if len(args) > 2 else 8
RMAX = int(args[3]) if len(args) > 3 else 300
PERG = "-g" in sys.argv
ATT = ("Clank", "Coref")


def load(p):
    cp = os.path.join(OUT, os.path.basename(p) + ".json")
    if os.path.exists(cp):
        return json.load(open(cp))
    d = decode.decode(p, with_entities=True)
    d = {"header": d["header"], "events": d["events"], "lifetimes": d["lifetimes"],
         "harv": [(x["r"], (x["A"].get("kinds") or {}).get("harvester", 0), (x["B"].get("kinds") or {}).get("harvester", 0))
                  for x in d["rounds"] if x["r"] in (100, 200, 400, 700)]}
    json.dump(d, open(cp, "w"))
    return d


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def games():
    seen = set()
    if WHO.startswith("rep:"):          # a local replay: rep:PATH:VICTIMSEAT
        _, path, vs = WHO.split(":")
        yield maps[0], vs, "B" if vs == "A" else "A", "local", False, path
        return
    if WHO == "ours":
        for l in open(ROOT + "/ops/scoreboard_rows.jsonl"):
            r = json.loads(l)
            if r.get("map") not in maps or (r.get("version") or 0) < 46 or r["opp"][:5] not in ATT or r["gid"] in seen:
                continue
            seen.add(r["gid"])
            try:
                if H.why(r["match_id"], r["map"], r["opp_id"]):
                    continue
            except Exception:
                pass
            p = os.path.join(REP, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
            if os.path.exists(p):
                yield r["map"], r["seat"], "B" if r["seat"] == "A" else "A", r["opp"][:5], bool(r["result"]), p
    else:
        for l in open(ROOT + "/experiments/2026-11-29-map-plans/games_index.jsonl"):
            r = json.loads(l)
            if r["map"] not in maps:
                continue
            n = {r["A"]["name"][:5]: "A", r["B"]["name"][:5]: "B"}
            if "Clank" not in n or WHO[:5] not in n:
                continue
            v = n[WHO[:5]]
            try:
                if H.why(r["match_id"], r["map"], n.get("Clank") and r[n["Clank"]]["id"]):
                    continue
            except Exception:
                pass
            if r.get("replay") and os.path.exists(r["replay"]):
                yield r["map"], v, n["Clank"], "Clank", r["winner_side"] == v, r["replay"]


agg = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
ng = collections.Counter()
for m, vs, at, opp, won, p in games():
    d = load(p)
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    vc = cores[vs]
    key = (m, vs)
    ng[key] += 1
    A = agg[key]
    spk = []
    for e in d["events"]:
        if e[0] > RMAX:
            break
        if e[1] == "place" and e[3] == at and e[4] == "spike" and cheb((e[5], e[6]), vc) <= D:
            spk.append((e[0], e[5], e[6]))
            A["spike"][(e[5], e[6])] += 1
        if e[1] == "build_action" and e[3] == at and cheb((e[6], e[7]), vc) <= D:
            A["stand"][(e[4], e[5])] += 1
        if e[1] == "mine":
            A["minekill"][(e[4], e[5])] += 1
    ents = 0
    for lf in d["lifetimes"]:
        if lf["team"] != at or lf["kind"] != "builder_bot":
            continue
        path = [[lf["born"], lf["x"], lf["y"]]] + lf.get("path", [])
        got = False
        for i, (r, x, y) in enumerate(path):
            if r > RMAX:
                break
            if cheb((x, y), vc) <= D:
                nxt = path[i + 1][0] if i + 1 < len(path) else (lf["died"] or RMAX)
                A["visit"][(x, y)] += max(1, min(nxt, RMAX) - r)
                if not got:
                    A["entry"][(x, y)] += 1
                    A["entry_r"][r // 25 * 25] += 1
                    got = True
                    ents += 1
    h = {r: (a if vs == "A" else b) for r, a, b in d["harv"]}
    A["res"]["W" if won else "L"] += 1
    if PERG:
        print("%s %s v%s %s %s spikes<=r%d d<=%d: %d first %s | builders in %d | harv r100/200/400 %s/%s/%s | %s" % (
            m, os.path.basename(p)[:8], vs, opp, "W" if won else "L", RMAX, D, len(spk), spk[:3], ents, h.get(100),
            h.get(200), h.get(400), "victim core %s" % (vc,)))
for key in sorted(agg):
    A = agg[key]
    print("== %s victim %s (%s) games %d %s" % (key[0], key[1], WHO, ng[key], dict(A["res"])))
    for k in ("spike", "stand", "entry", "visit", "minekill"):
        print("  %-8s %s" % (k, " ".join("%d,%d:%d" % (t[0], t[1], c) for t, c in A[k].most_common(18))))
    print("  entry_r  %s" % sorted(A["entry_r"].items()))
