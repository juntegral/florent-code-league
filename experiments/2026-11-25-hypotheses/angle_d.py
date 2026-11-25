"""Angle D (구조): counts over our own code (bots/v15, read only) and the switch-diagnosis pairs, plus the CPU record of
our v12 games. Usage: python3 -I experiments/2026-11-25-hypotheses/angle_d.py"""
import collections
import glob
import json
import os
import re
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, our_games, pct, median, header  # noqa: E402

header(sys.argv)
V15 = os.path.join(ROOT, "bots", "v15")

# D1 switches and their decision-log marks
print("== D1 v15 settings by status, and the decision-log call sites")
src = open(os.path.join(V15, "params.py")).read()
st = collections.Counter(m.group(2) for m in re.finditer(r'_p\("([a-z_.0-9]+)",[^\n]*?\b(DEFAULT|SWITCH|UNDECIDED)\)', src))
print("settings (_p) by status:", dict(st))
sw = [m.group(1) for m in re.finditer(r'_p\("([a-z_.0-9]+)",[^\n]*?\bSWITCH\)', src)]
calls = []
for f in sorted(glob.glob(os.path.join(V15, "*.py"))):
    for i, line in enumerate(open(f), 1):
        m = re.search(r'\bdl\([^,]+,\s*[^,]+,\s*"([^"]+)",\s*"?([^",)]+)', line)
        if m and "def dl" not in line:
            calls.append((os.path.basename(f), i, m.group(1), m.group(2)))
print("dl() call sites", len(calls), [(f, i, d) for f, i, d, mth in calls])
print("switches", len(sw), "->", sw)

# D2 determinism: our first divergence in the server pairs; the id sources still in v15
print("\n== D2 server pairs (same opponent submission, same map): our first divergence round")
pr = [json.loads(l) for l in open(os.path.join(ROOT, "experiments", "2026-11-22-switch-diag", "pairs_result.jsonl"))]
print("pairs", len(pr), "our first divergence rounds", sorted(p.get("d_us") for p in pr if p.get("d_us") is not None),
      "opponent first divergence", sorted(p.get("d_opp_first") for p in pr if p.get("d_opp_first") is not None))
for f in ("builder.py", "core_unit.py"):
    for i, line in enumerate(open(os.path.join(V15, f)), 1):
        if "random.Random(" in line or "< ct.get_id()" in line:
            print("id use in v15: %s:%d %s" % (f, i, line.strip()[:100]))

# D3 who reads enemy spike reach (the threat model) in v15
print("\n== D3 modules that compute or read enemy spike reach")
for f in sorted(glob.glob(os.path.join(V15, "*.py"))):
    n = sum(1 for line in open(f) if re.search(r"enemy_spikes|espikes|in_reach\(", line))
    if n:
        print(" ", os.path.basename(f), n)
print("dec_claim.py lines naming chain.avoid:", sum(1 for line in open(os.path.join(V15, "dec_claim.py")) if "chain.avoid" in line or "avoid" in line))

# D4 CPU headroom: timed-out turns of ours in v12 games
print("\n== D4 our timed-out turns (ops/features tle_turns) in v12 games")
G, _ = our_games()
tl = [g["us"].get("tle_turns") or 0 for g in G]
print("games", len(G), "with any timed-out turn:", pct(sum(1 for x in tl if x > 0), len(G)), "max", max(tl) if tl else None)
print("opponents' games with any timed-out turn:", pct(sum(1 for g in G if (g["them"].get("tle_turns") or 0) > 0), len(G)))
