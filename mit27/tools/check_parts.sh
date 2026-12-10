#!/usr/bin/env bash
# Test the game-independent parts (Rng, BcMeter) on the BC2026 engine. Writes results/raw/<stage>/... (ignored)
# and results/check_parts.jsonl (one summary line per match, committed) plus a verdict on stdout.
#   1. unit tests (gradle test, includes test/m27)
#   2. negative control: m27 vs examplefuncsplayer on every map bundled with the engine, both seats
#      plus the m27 mirror match on every map (both teams metered) -> expect 0 overruns, 0 exceptions for m27
#   3. positive control: fixture m27burn (forced overruns and engine exceptions)
#      -> every forced burn must be reported as exactly one overrun with the same (robot, start round),
#         no other overrun, and every forced exception reported
#   4. determinism: the same match twice -> identical robot output and result
# Usage: tools/check_parts.sh [JOBS]   (JOBS defaults to the number of cores)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SC="$ROOT/scaffold"
JOBS="${1:-$(nproc)}"
RAW="$ROOT/results/raw"
rm -rf "$RAW"; mkdir -p "$RAW"
cd "$ROOT"

tools/setup.sh >/dev/null
tools/snapshot.sh "$ROOT/src/m27" m27burn "$ROOT/fixtures/m27burn" >/dev/null
(cd "$SC" && ./gradlew build --no-daemon -q 2>&1 | grep -v '^Picked up' || true)
python3 -I - "$SC/build/test-results/test" <<'EOF' | tee "$RAW/unit.txt"
import re, sys, pathlib
tot = fail = 0
for f in sorted(pathlib.Path(sys.argv[1]).glob("TEST-*.xml")):
    m = re.search(r'tests="(\d+)" skipped="\d+" failures="(\d+)" errors="(\d+)"', f.read_text())
    t, fl = int(m.group(1)), int(m.group(2)) + int(m.group(3))
    tot += t; fail += fl
    print(f"unit {f.name[5:-4]} tests={t} failed={fl}")
print(f"unit total tests={tot} failed={fail}")
EOF

MAPS=$(unzip -l "$(tr ':' '\n' < "$SC/.runtime-classpath" | grep battlecode26-java)" \
       | sed -n 's|.*battlecode/world/resources/\(.*\)\.map26$|\1|p')
{
  for m in $MAPS; do
    echo "m27 examplefuncsplayer $m $RAW/neg/$m-A"
    echo "examplefuncsplayer m27 $m $RAW/neg/$m-B"
    echo "m27 m27 $m $RAW/neg/$m-M"
  done
  for m in DefaultSmall DefaultMedium DefaultLarge; do
    echo "m27burn examplefuncsplayer $m $RAW/pos/$m"
  done
  echo "m27 examplefuncsplayer DefaultMedium $RAW/det/1"
  echo "m27 examplefuncsplayer DefaultMedium $RAW/det/2"
} > "$RAW/jobs.txt"
xargs -P "$JOBS" -L 1 tools/match.sh < "$RAW/jobs.txt" || true

python3 -I tools/scan_log.py $(awk '{print $4}' "$RAW/jobs.txt") > results/check_parts.jsonl
python3 -I - "$RAW" results/check_parts.jsonl <<'EOF'
import json, sys, pathlib
raw = pathlib.Path(sys.argv[1])
rows = [json.loads(l) for l in open(sys.argv[2])]
def ours(r):
    return [t for t, name in (("A", r["a"]), ("B", r["b"])) if name.startswith("m27")]
ok = True
neg = [r for r in rows if "/neg/" in r["dir"]]
bad = []
for r in neg:
    for t in ours(r):
        x = r["teams"][t]
        if r["exit"] != 0 or x["ovr"] or x["exc"] or x.get("exc_word_lines", 0) or r["winner"] is None:
            bad.append((r["map"], r["a"], r["b"], r["exit"], x["ovr"], x["exc"], x.get("exc_word_lines", 0)))
heads = [r["teams"][t]["min_head"] for r in neg for t in ours(r) if r["teams"][t]["min_head"] is not None]
secs = {}
for r in neg:
    for t in ours(r):
        for k, v in r["teams"][t]["sec_max"].items():
            secs[k] = max(secs.get(k, 0), v)
wins = sum(1 for r in neg for t in ours(r) if r["winner"] == t)
print(f"negative: matches={len(neg)} failing={len(bad)} m27_wins={wins} min_headroom={min(heads) if heads else None} section_max={secs}")
for b in bad[:10]:
    print("  FAIL", b)
ok &= not bad
pos = [r for r in rows if "/pos/" in r["dir"]]
for r in pos:
    x = r["teams"]["A"]
    good = (r["exit"] == 0 and x["burn"] > 0 and x["ovr"] == x["burn"] and x["unmatched_burn"] == 0
            and x["unmatched_ovr"] == 0 and x["expect_exc"] > 0 and x["exc"] == x["expect_exc"])
    ok &= good
    print(f"positive {r['map']}: robots={x['robots']} burns={x['burn']} overruns={x['ovr']} "
          f"unmatched_burn={x['unmatched_burn']} unmatched_ovr={x['unmatched_ovr']} "
          f"forced_exc={x['expect_exc']} caught_exc={x['exc']} -> {'PASS' if good else 'FAIL'}")
def robot_lines(p):
    return [l for l in (p / "log.txt").read_text().splitlines() if l.startswith("[")]
d1, d2 = robot_lines(raw / "det/1"), robot_lines(raw / "det/2")
r1 = [r for r in rows if "/det/" in r["dir"]]
same = d1 == d2 and len({(r["winner"], r["win_round"]) for r in r1}) == 1
ok &= same
print(f"determinism: robot_lines={len(d1)}/{len(d2)} identical={d1 == d2} results={sorted({(r['winner'], r['win_round']) for r in r1})} -> {'PASS' if same else 'FAIL'}")
unit = (raw / "unit.txt").read_text().strip().splitlines()[-1]
ok &= unit.endswith("failed=0")
print("VERDICT", "PASS" if ok else "FAIL")
EOF
