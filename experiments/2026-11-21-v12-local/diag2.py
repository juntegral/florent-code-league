#!/usr/bin/env python3
"""Diagnosis 2 of docs/selection-argument-3.md (5.5 item 2): split the local refutation of v10's line.duel by cause.
Written before the re-made games were read; the definitions below are fixed here.

  python3 -I experiments/2026-11-21-v12-local/diag2.py d2_addon.jsonl d2_all.jsonl > diag2.txt

Games: the v10 local grids re-made (checks.sh d2: bots/v10/c_report_duel.py and c_report_all.py, bots/v10 unmodified).
The re-made results are first compared with the stored v10 rows (experiments/2026-11-21-v10-local/b_addon.jsonl,
b_scene.jsonl): the CLI result JSON without the replay path must be the same game for game.
Duel (v10 scene.py's definition, experiments/2026-11-21-v10-local/scene.py:23): a spike of ours placed with a live enemy
spike on its 8 neighbours; one row per (our spike, adjacent live enemy spike) pair. Per pair, over the window
[placed, placed + 16] (v10's "16 rounds after"):
  n_e          live enemy spikes on our spike's 8 neighbours at placement (P18: the healer count our spike needs)
  our_heals    heals by our builders on our spike's tile in the window (decode heal events, target tile)
  enemy_heals  heals by enemy builders on the enemy spike's tile in the window
  our_strikes / their_strikes   fires of our spike / of the enemy spike in the window
  gone         rounds from placement to the enemy spike's removal (None = it outlived the game)
  ours_gone    rounds from placement to our spike's removal
  cause        what hit the enemy spike in the 4 rounds up to its removal: "spike" = only spike fire of ours from a
               tile beside it; "gun" = a gunner or sentinel shot of ours at its tile (with or without spike fire);
               "builder" = an attack by a builder of ours on its tile (without gunner shots); "none" = none of ours
Leftover = gone is None or gone > 16. Each leftover is explained when at least one of: (a) n_e >= 2, (b) enemy_heals >= 1,
(c) our_heals == 0 (read literally: "우리 가시가 고쳐지지 않았다"). Printed apart, not counted as explanations: (c2) our
heals 1-2 in the window (fewer than the 3 that duel2's behaviour scene asks, section 7), (c3) our spike removed before the
enemy spike although healed. line.duel2 is built only if every leftover is
explained (5.5 item 2: "16라운드 뒤에도 남은 사례가 셋 가운데 하나로 설명된다"); otherwise the other causes are reported."""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import lr  # noqa: E402

WIN = 16
V10 = os.path.join(ROOT, "experiments", "2026-11-21-v10-local")


def key(r):
    res = dict(r["res"] or {})
    res.pop("replay", None)
    return json.dumps(res, sort_keys=True)


def identity(rows):
    old = {}
    for f in ("b_addon.jsonl", "b_scene.jsonl"):
        for l in open(os.path.join(V10, f)):
            r = json.loads(l)
            old[(r["a"], r["b"], r["map"], r["seed"])] = key(r)
    same = diff = missing = 0
    bad = []
    for r in rows:
        k = (r["a"], r["b"], r["map"], r["seed"])
        if k not in old:
            missing += 1
        elif old[k] == key(r):
            same += 1
        else:
            diff += 1
            bad.append("%s %s %s" % k[:3])
    return same, diff, missing, bad


def duels(G, us):
    them = "B" if us == "A" else "A"
    E = G["ents"]
    mysp = [(i, e) for i, e in E.items() if e["team"] == us and e["kind"] == "spike"]
    ensp = [(i, e) for i, e in E.items() if e["team"] == them and e["kind"] == "spike"]
    out = []
    for i, e in mysp:
        g = (e["x"], e["y"])
        r0 = e["born"]
        adj = [(j, f) for j, f in ensp if lr.alive(f, r0) and lr.cheb1((f["x"], f["y"]), g)]
        if not adj:
            continue
        n_e = len(adj)
        for j, f in adj:
            t = (f["x"], f["y"])
            r1 = r0 + WIN
            oh = sum(1 for h in G["heals"] if h[2] == us and (h[3], h[4]) == g and r0 <= h[0] <= r1)
            eh = sum(1 for h in G["heals"] if h[2] == them and (h[3], h[4]) == t and r0 <= h[0] <= r1)
            os_ = sum(1 for x in G["fires"] if x[1] == us and (x[3], x[4]) == g and r0 <= x[0] <= r1)
            ts_ = sum(1 for x in G["fires"] if x[1] == them and (x[3], x[4]) == t and r0 <= x[0] <= r1)
            gone = None if f["died"] is None else f["died"] - r0
            ours_gone = None if e["died"] is None else e["died"] - r0
            cause = None
            if f["died"] is not None:
                d = f["died"]
                w = [x for x in G["fires"] if x[1] == us and d - 4 <= x[0] <= d]
                gun = any(x[2] in ("gunner", "sentinel") and (x[5], x[6]) == t for x in w)
                spk = any(x[2] == "spike" and lr.cheb1((x[3], x[4]), t) for x in w)
                bld = any(a[2] == us and (a[3], a[4]) == t and d - 4 <= a[0] <= d for a in G["attacks"])
                cause = "gun" if gun else "spike" if spk else "builder" if bld else "none"
            out.append({"r": r0, "ours": g, "enemy": t, "n_e": n_e, "our_heals": oh, "enemy_heals": eh,
                        "our_strikes": os_, "their_strikes": ts_, "gone": gone, "ours_gone": ours_gone, "cause": cause})
    return out


def main():
    rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]
    same, diff, missing, bad = identity(rows)
    print("re-make vs stored v10 rows: same %d, different %d, not in the stored rows %d %s" % (same, diff, missing,
                                                                                               bad[:10]))
    print()
    allp = []
    for row in rows:
        rp = row.get("replay_path")
        if not rp or not os.path.exists(rp):
            continue
        for us, bot in (("A", row["a"]), ("B", row["b"])):
            if not bot.startswith("bots/v10/c_report_"):
                continue
            G = lr.read(rp)
            ds = duels(G, us)
            opp = (row["b"] if us == "A" else row["a"]).split("/")[-1]
            for d in ds:
                d.update({"entry": bot.split("/")[-1], "opp": opp, "map": row["map"], "seat": us})
                allp.append(d)
    T = collections.Counter()
    expl = collections.Counter()
    unexpl = []
    for d in allp:
        left = d["gone"] is None or d["gone"] > WIN
        why = []
        if left:
            if d["n_e"] >= 2:
                why.append("a:n_e>=2")
            if d["enemy_heals"] >= 1:
                why.append("b:enemy_healed")
            if d["our_heals"] == 0:
                why.append("c:ours_unhealed")
            for w in why:
                expl[w] += 1
            if 1 <= d["our_heals"] <= 2:
                d["c2"] = True
                expl["(c2 heals 1-2)"] += 1
            if d["our_heals"] > 0 and d["ours_gone"] is not None and (d["gone"] is None or d["ours_gone"] < d["gone"]):
                d["c3"] = True
                expl["(c3 healed, lost first)"] += 1
            if not why:
                unexpl.append(d)
        d["left"] = left
        d["why"] = why
        T["pairs"] += 1
        T["left" if left else "gone<=16"] += 1
        if not left:
            T["gone<=16 cause " + str(d["cause"])] += 1
        print("%-20s %-20s %-9s %s r%-4d ours %s enemy %s n_e %d heals ours %d theirs %d strikes ours %d theirs %d gone %s "
              "ours_gone %s cause %s %s" % (d["entry"], d["opp"], d["map"], d["seat"], d["r"], d["ours"], d["enemy"],
                                            d["n_e"], d["our_heals"], d["enemy_heals"], d["our_strikes"],
                                            d["their_strikes"], d["gone"], d["ours_gone"], d["cause"],
                                            ("LEFT " + ",".join(why)) if left else ""))
    print()
    print("pairs %d; %s" % (T["pairs"], ", ".join("%s %d" % kv for kv in sorted(T.items()) if kv[0] != "pairs")))
    nl = T["left"]
    print("leftovers %d: explained %d (%s), unexplained %d" % (nl, nl - len(unexpl), ", ".join(
        "%s %d" % kv for kv in sorted(expl.items())), len(unexpl)))
    for d in unexpl:
        print("  unexplained: %s %s %s %s r%d ours %s enemy %s n_e %d heals ours %d theirs %d gone %s ours_gone %s cause %s%s%s" % (
            d["entry"], d["opp"], d["map"], d["seat"], d["r"], d["ours"], d["enemy"], d["n_e"], d["our_heals"],
            d["enemy_heals"], d["gone"], d["ours_gone"], d["cause"], " c2" if d.get("c2") else "",
            " c3" if d.get("c3") else ""))
    print("rule (5.5 item 2): build line.duel2 = %s" % (nl > 0 and not unexpl))
    with open(os.path.join(HERE, "diag2.json"), "w") as f:
        json.dump(allp, f)


if __name__ == "__main__":
    main()
