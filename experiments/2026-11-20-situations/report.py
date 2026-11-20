#!/usr/bin/env python3
"""Report over the situation corpus (build_corpus.py). Associations, not causes: every verdict compares what followed
one of our actions with what followed our other actions in the SAME situation key, within the same game
(situations.cells: paired games, sign-flip permutation test, Holm over every tested cell; primary metric
ti_share_next = our share of the titanium collected by both sides over the next 50 rounds; guard d_core = our core HP
change over those rounds).

  python3 -I experiments/2026-11-20-situations/report.py [--corpus PATH] > experiments/2026-11-20-situations/report.txt
Also writes cells.jsonl (every (situation, action) cell with its verdict, and for "undetermined" the experiment that
would settle it) and spike_check.jsonl (the concrete check) in this folder."""
import argparse
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import situations as S  # noqa: E402

SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/"
TOP = 20


def read_jsonl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.mean(xs), 3) if xs else None


def experiment(c, pts, latest):
    """The experiment that would settle an undetermined cell, named from the cell's own points."""
    mine = [p for p in pts if p["act"] == c["act"]]
    other = [p for p in pts if p["act"] != c["act"]]
    alt = max(S.LABELS, key=lambda a: sum(1 for p in other if p["act"] == a)) if other else None
    mo = {}
    for p in mine:
        mo[(p["map"], p["opponent"])] = mo.get((p["map"], p["opponent"]), 0) + 1
    (mp, opp), _ = max(mo.items(), key=lambda kv: kv[1])
    ex = next(p for p in mine if (p["map"], p["opponent"]) == (mp, opp))
    if alt is None:
        return ("no alternative action was ever taken in this situation: local scene test on %s against a probe "
                "shaped like %s, recreating the state of %s r%d (map, our chain, the enemy's units), our current bot with the "
                "action '%s' vs a forced alternative, 10 seeds per arm" % (mp, opp, ex["gid"][:13], ex["r"], c["act"]))
    need = c.get("pairs_needed")
    more = ("about %d paired games (now %d)" % (need, c["pairs"]) if need else
            "at least 5 paired games (now %d)" % c["pairs"])
    return ("local scene test on %s against a probe shaped like %s, recreating the state of %s r%d (map, our chain, "
            "the enemy's units): our current bot with '%s' vs '%s' forced by a switch, 10 seeds per arm, metrics "
            "ti_share_next and d_core; or more server games until %s meet this situation with both actions" % (
                mp, opp, ex["gid"][:13], ex["r"], c["act"], alt, more))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=os.path.join(SCR, "situations", "corpus.jsonl"))
    a = ap.parse_args()
    games = read_jsonl(os.path.join(HERE, "games.jsonl"))
    pts = read_jsonl(a.corpus)
    dec = [g for g in games if g["status"] == "decoded"]
    latest = max(g["version"] for g in dec)
    st = {}
    for g in games:
        k = g["status"].split(":")[0]
        st[k] = st.get(k, 0) + 1
    print("# Situation corpus (associations, not causes)")
    print("games %d: %s" % (len(games), ", ".join("%s %d" % kv for kv in sorted(st.items()))))
    byv = {}
    for g in dec:
        b = byv.setdefault(g["version"], [0, 0, 0])
        b[0] += 1
        b[1] += bool(g["won"])
        b[2] += g["kind"] == "ladder"
    print("decoded by our version (games, won, ladder): " + "; ".join(
        "v%s %d/%d/%d" % (v, *byv[v]) for v in sorted(byv)))
    print("decision points %d; distinct key2 %d, distinct key %d; latest version in the corpus v%s" % (
        len(pts), len(set(p["key2"] for p in pts)), len(set(p["key"] for p in pts)), latest))

    cells = S.cells(pts, key="key2")
    by_key = {}
    for p in pts:
        by_key.setdefault(p["key2"], []).append(p)
    for c in cells:
        if c["verdict"] == "undetermined":
            c["experiment"] = experiment(c, by_key[c["key"]], latest)
    with open(os.path.join(HERE, "cells.jsonl"), "w") as fh:
        for c in sorted(cells, key=lambda c: (c["key"], S.LABELS.index(c["act"]))):
            fh.write(json.dumps(c, sort_keys=True) + "\n")
    vc = {}
    for c in cells:
        vc[c["verdict"]] = vc.get(c["verdict"], 0) + 1
    tested = sum(1 for c in cells if c["p"] is not None)
    print("cells (situation key2 x action) %d: %s; tested (>= 5 paired games) %d" % (
        len(cells), ", ".join("%s %d" % kv for kv in sorted(vc.items())), tested))
    print("non-undetermined cells:")
    for c in sorted(cells, key=lambda c: (c["verdict"], c["key"])):
        if c["verdict"] != "undetermined":
            print("  %-8s %-40s %-8s pairs %3d diff %+.3f core %+.1f  %s" % (
                c["verdict"], c["key"], c["act"], c["pairs"], c["mean_diff"], c["guard_diff"] or 0, c["why"]))

    print("\nfollow-up order: tested undetermined cells by Benjamini-Hochberg q (ranking only, not a verdict):")
    fu = sorted((c for c in cells if c["p"] is not None and c["verdict"] == "undetermined"),
                key=lambda c: min(c.get("p_bh") or 1, c.get("p_guard_bh") or 1))[:12]
    for c in fu:
        print("  q %.3f / guard q %s  %-40s %-8s pairs %3d diff %+.3f core %+.1f" % (
            c.get("p_bh") or 1, "%.3f" % c["p_guard_bh"] if c.get("p_guard_bh") is not None else "-", c["key"],
            c["act"], c["pairs"], c["mean_diff"], c["guard_diff"] or 0))

    print("\n## The %d situations met in the most games (key2 = phase|connected|threat|enemy builders|squad|core)" % TOP)
    ranked = sorted(by_key, key=lambda k: -len(set(p["gid"] for p in by_key[k])))[:TOP]
    for k in ranked:
        ps = by_key[k]
        gids = set(p["gid"] for p in ps)
        gw = set(p["gid"] for p in ps if p["won"])
        print("\n%s: %d points in %d games (won %d, lost %d; points in won games %d, lost %d); opponents %d, versions %s" % (
            k, len(ps), len(gids), len(gw), len(gids) - len(gw), sum(1 for p in ps if p["won"]),
            sum(1 for p in ps if not p["won"]), len(set(p["opponent"] for p in ps)),
            ",".join(str(v) for v in sorted(set(p["version"] for p in ps)))))
        print("  what each version did (points): " + "; ".join(
            "v%s %s" % (v, " ".join("%s %d" % (x, sum(1 for p in ps if p["version"] == v and p["act"] == x))
                                    for x in S.LABELS if any(p["version"] == v and p["act"] == x for p in ps)))
            for v in sorted(set(p["version"] for p in ps))))
        for c in [c for c in cells if c["key"] == k]:
            sub = [p for p in ps if p["act"] == c["act"]]
            print("  %-8s pts %4d games %3d (won %3d) | next50: ti_share %s d_conn %s d_core %s d_enemy_core %s | pairs %3d "
                  "diff %s -> %s (%s)" % (
                      c["act"], len(sub), c["games"], len(set(p["gid"] for p in sub if p["won"])),
                      mean(p["down"]["ti_share_next"] for p in sub), mean(p["down"]["d_conn"] for p in sub),
                      mean(p["down"]["d_core"] for p in sub), mean(p["down"]["d_enemy_core"] for p in sub),
                      c["pairs"], c["mean_diff"], c["verdict"], c["why"]))
            if c["verdict"] == "undetermined":
                print("           settle: " + c["experiment"])

    spike_check(games, pts, latest)


def spike_check(games, pts, latest):
    """Enemy spike next to our chain (Chebyshev 1 of our conveyor / splitter / harvester) within Chebyshev 4 of our
    core footprint, placed before r80 (situations.py spike_chain_core)."""
    print("\n## Concrete check: enemy spike next to our chain within 4 of our core, before r80")
    dec = [g for g in games if g["status"] == "decoded"]
    hit = [g for g in dec if any(s["round"] < 80 for s in g.get("spike_chain_core", []))]
    print("decoded games %d; with such a spike %d (won %d, lost %d); opponents %d of %d" % (
        len(dec), len(hit), sum(1 for g in hit if g["won"]), sum(1 for g in hit if not g["won"]),
        len(set(g["opponent"] for g in hit)), len(set(g["opponent"] for g in dec))))
    byo = {}
    for g in hit:
        byo.setdefault(g["opponent"], []).append(g)
    tot = {}
    for g in dec:
        tot[g["opponent"]] = tot.get(g["opponent"], 0) + 1
    print("by opponent (games with it / decoded games against them; won):")
    for o in sorted(byo, key=lambda o: -len(byo[o])):
        gs = byo[o]
        print("  %-28s %3d / %3d  won %d  maps %s  first round median %s" % (
            o, len(gs), tot[o], sum(1 for g in gs if g["won"]), ",".join(sorted(set(g["map"] for g in gs))),
            statistics.median(min(s["round"] for s in g["spike_chain_core"]) for g in gs)))
    print("within (opponent, map): our wins in decoded games with the spike vs without it, strata with both kinds:")
    tw = [0, 0, 0, 0]
    strata = sorted(set((g["opponent"], g["map"]) for g in hit))
    hid = set(g["gid"] for g in hit)
    for o, mp in strata:
        w = [g for g in dec if (g["opponent"], g["map"]) == (o, mp) and g["gid"] in hid]
        wo = [g for g in dec if (g["opponent"], g["map"]) == (o, mp) and g["gid"] not in hid]
        if not wo:
            continue
        a, b = sum(1 for g in w if g["won"]), sum(1 for g in wo if g["won"])
        tw = [tw[0] + a, tw[1] + len(w), tw[2] + b, tw[3] + len(wo)]
        print("  %-28s %-9s with %2d/%-3d without %2d/%-3d" % (o, mp, a, len(w), b, len(wo)))
    print("  pooled over those strata: with %d/%d, without %d/%d (association; the spike also marks the games in "
          "which that opponent played its rush)" % tuple(tw))
    pid = {(p["gid"], p["r"]): p for p in pts}
    rows = []
    for g in hit:
        r = g["first"]["spike_chain_core"]
        p = pid.get((g["gid"], r))
        if p is None:
            continue
        rows.append(p)
    with open(os.path.join(HERE, "spike_check.jsonl"), "w") as fh:
        for p in rows:
            fh.write(json.dumps({k: p[k] for k in ("gid", "r", "map", "version", "opponent", "seat", "won", "act",
                                                    "acts", "a", "down", "key2")}, sort_keys=True) + "\n")
    print("our action in the 20 rounds after the first such spike (points %d):" % len(rows))
    for v in sorted(set(p["version"] for p in rows)):
        vs = [p for p in rows if p["version"] == v]
        print("  v%s: %d games (won %d): %s; attacked an enemy building in our half in %d, built defence in our half "
              "in %d, healed in %d" % (
                  v, len(vs), sum(1 for p in vs if p["won"]),
                  ", ".join("%s %d" % (x, sum(1 for p in vs if p["act"] == x)) for x in S.LABELS
                            if any(p["act"] == x for p in vs)),
                  sum(1 for p in vs if p["a"]["attack_our_half"]), sum(1 for p in vs if p["a"]["defence_our_half"]),
                  sum(1 for p in vs if p["a"]["heals"])))
    print("downstream over the next 50 rounds, by our primary action:")
    for x in S.LABELS:
        xs = [p for p in rows if p["act"] == x]
        if xs:
            print("  %-8s n %3d won %3d | ti_share_next %s d_conn %s d_core %s d_share %s" % (
                x, len(xs), sum(1 for p in xs if p["won"]), mean(p["down"]["ti_share_next"] for p in xs),
                mean(p["down"]["d_conn"] for p in xs), mean(p["down"]["d_core"] for p in xs),
                mean(p["down"]["d_share"] for p in xs)))
    # one point per game, so no within-game pairing: unpaired, games as units, by whether we countered
    ca = [p for p in rows if p["a"]["attack_our_half"] or p["a"]["defence_our_half"]]
    cn = [p for p in rows if not (p["a"]["attack_our_half"] or p["a"]["defence_our_half"])]
    for m in ("ti_share_next", "d_conn"):
        x = [p["down"][m] for p in ca if p["down"][m] is not None]
        y = [p["down"][m] for p in cn if p["down"][m] is not None]
        print("  countered (attacked it or built defence in our half) vs not, %s: %s (n %d) vs %s (n %d), "
              "permutation p %.3g" % (m, mean(x), len(x), mean(y), len(y), S.perm_p(x, y)))
    oc = set(p["opponent"] for p in ca)
    on = set(p["opponent"] for p in cn)
    print("  opponents in the countered group %d, in the other %d, in both %d (an unpaired comparison across "
          "opponents is confounded by who placed the spike)" % (len(oc), len(on), len(oc & on)))


if __name__ == "__main__":
    main()
