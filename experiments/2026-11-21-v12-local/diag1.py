#!/usr/bin/env python3
"""Diagnosis 1 of docs/selection-argument-3.md (5.5 item 1, "branch B: where does defend turn away?"). Written before the
diagnosis games were read; the definitions below are fixed here.

  python3 -I experiments/2026-11-21-v12-local/diag1.py d1_games.jsonl > diag1.txt

Games: rows of rungames.py with replay_path; the v12 seat runs bots/v12/c_log_base.py (every new switch off = v11 SHIP,
with the event log: every way out of defend() is an event "defx <why> <target> th=<threat tiles>", bots/v12/defend.py
docstring; "defx squad" = a squad builder with a known enemy turret, defend not consulted; "defx then_heal" = defend let
the turn go and the core heal (Builder.emergency) took it).
Scene ("bare shooter"): an enemy sentinel or gunner within turret_r2 50 of our core position (defend.threats "near",
bots/v11/defend.py:23) that stands >= 20 rounds in a row with no spike of ours on its 8 neighbours and no gunner of ours in
line geometry with it (defend.covered's two answers, occupancy ignored). For each scene, every log event of our builders
in those rounds is put in one class:
  on_<why>       an event of defend() whose target is this shooter
  other_<why>    an event of defend() whose target is another threat; "+listed" when this shooter was in its threat list
                 (defend answers only the nearest threat: bots/v11/defend.py:126-127)
  listed_<why>   a covered/none event with this shooter in the threat list (only "covered": the builder's memory counts it
                 as covered although no answer of ours stands: a memory phantom)
  notlisted_<why> a covered/none event without this shooter in the list (the builder does not count it as a threat)
  unknown / far / squad   the builder knows no enemy turret / is too far from the core / is in the squad
  then_heal      counted apart (it follows one of the above in the same turn)
  silent         builder-rounds of ours with no defx event (a scheduled turn, an economy branch, or no V3LOG line)
The dominant class of a scene is the most frequent class but then_heal. Because squad and far builders never answer by
design and count once per builder, a second view is also printed (added after a first look at the counts, which were
dominated by those two): each round of a scene gets the class of the "furthest along" builder, in the order
ROUND_ORDER below (an answer underway first, then the reasons of builders that consulted defend about this shooter, then
the blocking by a nearer threat, then the builders who do not count it, then nobody home); the per-scene dominant round
class is the cause named for that scene. Fix rule registered in 5.5: on_cannot repeated ->
mark that spot bad for that target and take the next (implementation defect); on_nostand / on_unreach / on_nopath and
other_* +listed (nearest-only blocking) -> next spot, next target (implementation defect, 5.1 item 5); on_unpaid ->
report, no fix (value rule = judgment); anything else -> report."""
import collections
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lr  # noqa: E402

MIN_RUN = 20
ROUND_ORDER = ["on_built", "on_going_moved", "on_cannot", "on_going_wait", "on_going_blocked", "on_nopath", "on_unreach",
               "on_nostand", "on_nospot", "on_unpaid", "other+listed", "listed_covered", "notlisted", "other", "unknown",
               "far", "squad", "silent"]


def round_class(c):
    if c.startswith("other_") and c.endswith("+listed"):
        return "other+listed"
    if c.startswith("other_"):
        return "other"
    if c.startswith("notlisted_"):
        return "notlisted"
    return c


def parse_defx(e):
    f = e.split(" ", 3)
    k = f[1]
    tgt = None
    if len(f) > 2 and f[2].startswith("("):
        tgt = tuple(int(v) for v in f[2][1:-1].split(","))
    th = []
    if len(f) > 3 and f[3].startswith("th="):
        for z in f[3][3:].split(","):
            if ":" in z:
                a, b = z.split(":")
                th.append((int(a), int(b)))
    return k, tgt, th


def scenes(G, us):
    them = "B" if us == "A" else "A"
    c = G["cores"][us]
    ours = [e for e in G["ents"].values() if e["team"] == us and e["kind"] in ("spike", "gunner")]
    out = []
    for i, e in G["ents"].items():
        if e["team"] != them or e["kind"] not in ("sentinel", "gunner"):
            continue
        t = (e["x"], e["y"])
        if not lr.near_core(t, c):
            continue
        end = e["died"] if e["died"] is not None else G["turns"]
        run = []
        for r in range(e["born"], end):
            cov = any(lr.alive(o, r) and ((o["kind"] == "spike" and lr.cheb1((o["x"], o["y"]), t)) or
                                         (o["kind"] == "gunner" and lr.lined((o["x"], o["y"]), t))) for o in ours)
            if not cov:
                run.append(r)
            else:
                if len(run) >= MIN_RUN:
                    out.append((i, e["kind"], t, run[0], run[-1]))
                run = []
        if len(run) >= MIN_RUN:
            out.append((i, e["kind"], t, run[0], run[-1]))
    return out


def classify(L, t, r0, r1):
    cnt = collections.Counter()
    seen = set()
    best = {}
    for r, uid, num, xy, evs in L:
        if r < r0 or r > r1:
            continue
        got = False
        for ev in evs:
            if not ev.startswith("defx "):
                continue
            k, tgt, th = parse_defx(ev)
            got = True
            if k == "then_heal":
                cnt["then_heal"] += 1
                continue
            if k in ("unknown", "far", "squad"):
                c = k
            elif k in ("covered", "none"):
                c = ("listed_" if t in th else "notlisted_") + k
            elif tgt == t:
                c = "on_" + k
            else:
                c = "other_" + k + ("+listed" if t in th else "")
            cnt[c] += 1
            if True:
                rc = round_class(c)
                o = ROUND_ORDER.index(rc) if rc in ROUND_ORDER else len(ROUND_ORDER)
                if r not in best or o < best[r][0]:
                    best[r] = (o, rc)
        if got:
            seen.add((r, uid))
    rounds = collections.Counter(best[r][1] if r in best else "silent" for r in range(r0, r1 + 1))
    return cnt, seen, rounds


def main():
    rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]
    tot = collections.Counter()
    dom = collections.Counter()
    rdom = collections.Counter()
    rtot = collections.Counter()
    nsc = 0
    per_opp = collections.Counter()
    for row in rows:
        rp = row.get("replay_path")
        if not rp or not os.path.exists(rp):
            continue
        us = "A" if row["a"].startswith("bots/v12") else "B"
        G = lr.read(rp)
        L = lr.read_log(rp + ".err")
        sc = scenes(G, us)
        if not sc:
            continue
        builders = [i for i, e in G["ents"].items() if e["team"] == us and e["kind"] == "builder_bot"]
        opp = (row["b"] if us == "A" else row["a"]).split("/")[-1]
        for i, kind, t, r0, r1 in sc:
            nsc += 1
            per_opp[opp] += 1
            cnt, seen, rounds = classify(L, t, r0, r1)
            silent = sum(1 for r in range(r0, r1 + 1) for b in builders if lr.alive(G["ents"][b], r) and (r, b) not in seen)
            cnt["silent"] += silent
            tis = [G["play"][r][us]["titanium"] for r in range(r0, r1 + 1)]
            e = G["ents"][i]
            gone = e["died"]
            # what removed it: fires of ours at its tile / our spike beside it / our builder attacks in the 4 rounds before
            how = None
            if gone is not None:
                f4 = [f for f in G["fires"] if gone - 4 <= f[0] <= gone and f[1] == us]
                hit_g = any(f[2] in ("gunner", "sentinel") and (f[5], f[6]) == t for f in f4)
                hit_s = any(f[2] == "spike" and lr.cheb1((f[3], f[4]), t) for f in f4)
                hit_b = any(a[2] == us and (a[3], a[4]) == t and gone - 4 <= a[0] <= gone for a in G["attacks"])
                how = "+".join(n for n, v in (("gun", hit_g), ("spike", hit_s), ("builder", hit_b)) if v) or "other"
            main_c = [kv for kv in cnt.most_common() if kv[0] != "then_heal"]
            d = main_c[0][0] if main_c else "none"
            dom[d] += 1
            rd = rounds.most_common(1)[0][0]
            rdom[rd] += 1
            rtot.update(rounds)
            tot.update(cnt)
            print("%s %s %s seat %s: %s at %s bare r%d-r%d (%d rounds), Ti median %s min %s, gone %s (%s)" % (
                opp, row["map"], "s%d" % row["seed"], us, kind, t, r0, r1, r1 - r0 + 1,
                statistics.median(tis), min(tis), gone, how))
            print("   classes: %s" % ", ".join("%s %d" % kv for kv in cnt.most_common()))
            print("   dominant: %s" % d)
            print("   rounds by furthest-along builder: %s; dominant round class: %s" % (
                ", ".join("%s %d" % kv for kv in rounds.most_common()), rd))
    print()
    print("scenes %d; by opponent %s" % (nsc, dict(per_opp)))
    print("dominant class per scene: %s" % ", ".join("%s %d" % kv for kv in dom.most_common()))
    print("all builder-round classes: %s" % ", ".join("%s %d" % kv for kv in tot.most_common()))
    print("dominant round class per scene: %s" % ", ".join("%s %d" % kv for kv in rdom.most_common()))
    print("all scene rounds by round class: %s" % ", ".join("%s %d" % kv for kv in rtot.most_common()))


if __name__ == "__main__":
    main()
