"""Markdown table of the 53 cases from rows.json (classify.py, scratch). python3 -I experiments/2026-11-26-reopen-diag/make_table.py > table.md"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import diag_cases as dc  # noqa: E402
rows = json.load(open(os.path.join(dc.SCR, "diag", "rows.json")))
print("| 상대 | 맵 | r0 | 광석 | 참값 결말 | H 사라짐 | 코어 받음 | 첫 claim | 첫 claim 결과 | 첫 실패 고리 |")
print("|---|---|---|---|---|---|---|---|---|---|")
for r in sorted(rows, key=lambda r: (r["team"], r["map"], r["r0"])):
    ore = r["ore"] if isinstance(r["ore"], (list, tuple)) else eval(r["ore"])
    cl = r.get("claim")
    cl = eval(cl) if isinstance(cl, str) else cl
    print("| %s | %s | %d | %d,%d | %s%s | %s | +%s | %s | %s | %s |" % (
        r["team"], r["map"], r["r0"], ore[0], ore[1], r["fate"], "" if r["fate_r"] in (None, "None") else " +%d" % (int(r["fate_r"]) - r["r0"]),
        "-" if r["dead_r"] in (None, "None") else "+%d" % (int(r["dead_r"]) - r["r0"]), r["rec_lat"],
        "-" if not cl else "+%d (w%d)" % (cl[0] - r["r0"], cl[1]), "-" if not cl else cl[2], r["first_fail"]))
