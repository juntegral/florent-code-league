#!/usr/bin/env python3
"""Extra tables from detect.jsonl (no replay is opened): does the detector separate losses from wins, and does the
timing of the cut matter. Usage: python3 -I experiments/2026-11-20-replay-reading/detect_tables.py"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
WEAK4 = ("Pantheon", "The Flotte Experience", "Lorem Ipsum", "Big O")
rows = [json.loads(l) for l in open(os.path.join(HERE, "detect.jsonl")) if l.strip()]


def before(x, k):
    return bool(x["cut"]) and (x["milestones"][k] is None or x["cut"]["r"] < x["milestones"][k])


def line(name, xs):
    n = len(xs)
    f = lambda p: "%3d/%-3d (%3.0f%%)" % (sum(1 for x in xs if p(x)), n, 100.0 * sum(1 for x in xs if p(x)) / n if n else 0)  # noqa: E731
    print("%-34s HOME_CUT %s | cut before stock60 %s | cut before GO %s | STARVED %s | RING_CLOSED %s | TI_STALL %s | NO_ANSWER %s" % (
        name, f(lambda x: bool(x["cut"])), f(lambda x: before(x, "stock60")), f(lambda x: before(x, "go")), f(lambda x: x["starved"]),
        f(lambda x: x["entrance_max"] >= 6), f(lambda x: x["stall_ti"] >= 50), f(lambda x: x["no_answer"])))


weak = [x for x in rows if x["opponent"] in WEAK4]
oth = [x for x in rows if x["opponent"] not in WEAK4]
line("weak four, losses", [x for x in weak if not x["won"]])
line("weak four, losses, not read (91)", [x for x in weak if not x["won"] and not x["selected"]])
line("weak four, wins", [x for x in weak if x["won"]])
line("5m + Leviathan, losses", [x for x in oth if not x["won"]])
line("5m + Leviathan, wins", [x for x in oth if x["won"]])
allr = rows
print()
print("win rate by where the first cut falls (all 180 combat games of version 5, band):")
for name, p in (("no HOME_CUT before FIRE", lambda x: not x["cut"]),
                ("HOME_CUT at or after GO", lambda x: bool(x["cut"]) and not before(x, "go")),
                ("HOME_CUT before GO, at or after stock60", lambda x: before(x, "go") and not before(x, "stock60")),
                ("HOME_CUT before stock60", lambda x: before(x, "stock60"))):
    xs = [x for x in allr if p(x)]
    w4 = [x for x in xs if x["opponent"] in WEAK4]
    print("  %-42s games %3d won %3d (%3.0f%%) | weak four only: games %3d won %3d" % (
        name, len(xs), sum(1 for x in xs if x["won"]), 100.0 * sum(1 for x in xs if x["won"]) / len(xs) if xs else 0,
        len(w4), sum(1 for x in w4 if x["won"])))
print()
print("plan end by cut timing, weak-four losses:")
L = [x for x in weak if not x["won"]]
for pe in ("no stock60", "stock60, no GO", "GO, no PLACE", "PLACE/FIRE"):
    xs = [x for x in L if x["plan_end"] == pe]
    print("  %-16s %2d losses: HOME_CUT %2d, cut before stock60 %2d, STARVED %2d, TI_STALL %2d, median stall_ti %s" % (
        pe, len(xs), sum(1 for x in xs if x["cut"]), sum(1 for x in xs if before(x, "stock60")), sum(1 for x in xs if x["starved"]),
        sum(1 for x in xs if x["stall_ti"] >= 50), sorted(x["stall_ti"] for x in xs)[len(xs) // 2] if xs else None))
print()
print("the weak-four losses with none of HOME_CUT / ENTRANCE_BLOCKED / TI_STALL:")
for x in L:
    if not (x["cut"] or x["entrance_max"] >= 2 or x["stall_ti"] >= 50):
        print("  %s %s %s %s rounds %d tags %s first_touch %s plan %s" % (x["gid"][:8], x["opponent"], x["map"], x["win_condition"], x["turns"],
                                                                      ",".join(x["tags"]), x["first_touch"], x["plan_end"]))
