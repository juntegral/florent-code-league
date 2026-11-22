#!/usr/bin/env python3
"""Numbers for the daily direction check (ops/DIRECTION-CHECK.md). Read-only; prints one Korean-free plain table.

  python3 -I ops/direction_metrics.py [--days 3]

What it reads (all already in the repo):
  - loop/ladder/*-ladder.json        rating and rank of our team over time (one row per day: the last snapshot of the day)
  - ops/results.jsonl                ladder series per our server version (series, won, game score, rating change)
  - ops/our_versions.json            server version -> bot folder
  - ops/challenge.py compare         paired band comparison of each version with the one before it (blocks, dd, dm)
  - docs/decisions.md                decision headings of the last N days (what was decided, in order)
  - ops/token_log.jsonl (optional)   one line per finished agent: {"t", "agent", "kind", "tokens"} (main session appends)
  - experiments/ dirs of the last N days, grouped by kind (selection / scout / deep-reads / v*-local / v*-server / other)
No server calls, no replay decoding.
"""
import argparse
import collections
import glob
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
US = "meowsaurus"


def p(*a):
    return os.path.join(ROOT, *a)


def jl(path):
    if not os.path.isfile(path):
        return []
    return [json.loads(x) for x in open(path) if x.strip()]


def ladder_days(since):
    rows = {}
    for f in sorted(glob.glob(p("loop", "ladder", "*-ladder.json"))):
        m = re.match(r"(\d{8})T\d{6}Z-ladder\.json", os.path.basename(f))
        if not m:
            continue
        day = m.group(1)
        if day < since:
            continue
        teams = json.load(open(f)).get("teams", [])
        for i, t in enumerate(teams, 1):
            if t.get("team_name") == US:
                rows[day] = (i, t.get("rating"), len(teams), os.path.basename(f))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=3)
    a = ap.parse_args()
    now = datetime.now(timezone.utc)
    since = (now - timedelta(days=a.days)).strftime("%Y%m%d")
    since_iso = (now - timedelta(days=a.days)).strftime("%Y-%m-%d")
    print("direction_metrics at %s, window %d days (since %s)" % (now.strftime("%Y-%m-%dT%H:%MZ"), a.days, since_iso))

    print("\n[1] rating by day (last ladder snapshot of the day)")
    for day, (rank, rating, n, f) in sorted(ladder_days(since).items()):
        print("  %s  rank %d/%d  rating %s  (%s)" % (day, rank, n, "%.0f" % rating if rating else "?", f))

    print("\n[2] ladder series by our server version (all time; the window's versions marked *)")
    vers = json.load(open(p("ops", "our_versions.json"))).get("versions", {})
    res = jl(p("ops", "results.jsonl"))
    by = collections.defaultdict(lambda: [0, 0, 0, 0, 0.0, ""])
    for r in res:
        if r.get("kind") != "ladder":
            continue
        b = by[r.get("our_version")]
        b[0] += 1
        b[1] += 1 if r.get("won") else 0
        b[2] += r.get("score_us") or 0
        b[3] += r.get("score_opp") or 0
        b[4] += r.get("rating_change") or 0
        b[5] = max(b[5], r.get("completed_at") or "")
    for v in sorted(by, key=lambda x: (x is None, x)):
        n, w, su, so, dr, last = by[v]
        mark = "*" if last[:10] >= since_iso else " "
        print("  %s v%-3s %-14s series %3d won %3d  games %4d-%-4d  rating %+6.0f  last %s" % (
            mark, v, (vers.get(str(v)) or {}).get("bot", "?"), n, w, su, so, dr, last[:16]))

    print("\n[3] paired band comparison of each recent version with the one before (ops/challenge.py compare, set band)")
    recent = sorted(int(v) for v in vers if v.isdigit())[-4:]
    for va, vb in zip(recent, recent[1:]):
        try:
            out = subprocess.run([sys.executable, "-I", p("ops", "challenge.py"), "compare", str(va), str(vb), "--set", "band"],
                                 capture_output=True, text=True, timeout=300).stdout
        except Exception as e:  # noqa: BLE001
            out = "error %s" % e
        keep = [x.strip() for x in out.splitlines() if x.startswith("compare:") or "dm mean" in x or x.startswith("verdict")]
        print("  %s -> %s: %s" % (va, vb, " | ".join(keep) if keep else "(no output)"))

    print("\n[4] decisions in the window (docs/decisions.md headings)")
    for line in open(p("docs", "decisions.md")):
        m = re.match(r"## (\d{4}-\d{2}-\d{2})(.*)", line)
        if m and m.group(1) >= since_iso:
            print("  " + line.strip()[3:][:150])

    print("\n[5] work in the window by kind (experiments/ folders by name date; files changed per folder)")
    kinds = collections.Counter()
    for d in sorted(glob.glob(p("experiments", "*"))) + sorted(glob.glob(p("experiments", "scout", "*"))) + \
            sorted(glob.glob(p("experiments", "deep-reads", "*"))):
        b = os.path.basename(d)
        m = re.match(r"(\d{4}-\d{2}-\d{2})-(.*)", b)
        if not m or m.group(1) < since_iso or not os.path.isdir(d):
            continue
        rest = m.group(2)
        k = ("selection-argument" if rest.startswith("selection") else "scout" if "scout" in d or rest.startswith("S")
             else "deep-read" if "deep-reads" in d else "build/local" if rest.endswith("-local") else
             "server/verdict" if rest.endswith("-server") or rest.endswith("-ship") else "other")
        kinds[k] += 1
        print("  %-18s %s" % (k, os.path.relpath(d, ROOT)))
    print("  totals: " + ", ".join("%s %d" % kv for kv in kinds.most_common()))

    print("\n[6] agent tokens in the window (ops/token_log.jsonl, appended by the main session; may be incomplete)")
    tl = [r for r in jl(p("ops", "token_log.jsonl")) if (r.get("t") or "") >= since_iso]
    agg = collections.Counter()
    for r in tl:
        agg[r.get("kind", "?")] += r.get("tokens", 0)
    tot = sum(agg.values())
    for k, v in agg.most_common():
        print("  %-18s %9d  %4.0f%%" % (k, v, 100.0 * v / tot if tot else 0))
    print("  total %d tokens over %d agents" % (tot, len(tl)))

    print("\n[7] open items")
    dq = [r for r in jl(p("ops", "deep_queue.jsonl")) if r.get("status") == "open"]
    gaps = jl(p("ops", "gaps.jsonl"))
    print("  deep queue open %d; gaps rows %d" % (len(dq), len(gaps)))


if __name__ == "__main__":
    main()
