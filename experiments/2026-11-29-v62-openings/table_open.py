#!/usr/bin/env python3
"""Table for run_open.py output: recomputes connected Ti harvesters (graphfeat flow, analyze() of the top-7 study; keys are
ints; a game shorter than the round counts at its last round) from the replays.
  python3 -I table_open.py RES.jsonl REPDIR   (REPDIR holds <tag>.replay26)"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-top7-study"))
from extract import analyze  # noqa: E402

res = [json.loads(l) for l in open(sys.argv[1])]
rep = sys.argv[2]
for r in res:
    conn = {}
    try:
        _, N, sides = analyze(os.path.join(rep, r["tag"] + ".replay26"))
        for t in "AB":
            conn[t] = [(sides[t]["flow"].get(k) or {}).get("conn_ti") for k in (50, 100, 200)]
    except Exception as e:  # noqa: BLE001
        conn = str(e)[:60]
    r["conn"] = conn
    nm = lambda x: x.split("/")[1]  # noqa: E731
    print("%-9s A=%-7s B=%-7s win=%s turns=%s %s Ti %s/%s conn50/100/200 A=%s B=%s err=%s o10=%s tb=%s tled=%s" % (
        r["map"], nm(r["A"]), nm(r["B"]), r["winner"], r["turns"], r["cond"], r["tiA"], r["tiB"], conn.get("A") if isinstance(conn, dict) else conn,
        conn.get("B") if isinstance(conn, dict) else "", r["errors"], r["over10"], r["tracebacks"], r["tled"]))
